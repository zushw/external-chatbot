from __future__ import annotations

import json
from typing import cast
from django.http import HttpResponse
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.infra import models as orm
from apps.infra.mappers.telegram import TelegramUpdate


class TelegramWebhookTests(APITestCase):
    """Typed tests for Telegram webhook ingestion (Django JsonResponse)."""

    def setUp(self) -> None:
        self.channel = orm.Channel.objects.create(
            name="telegram",
            settings={"bot_token": "dummy", "webhook_secret": "s3cr3t"},
        )
        self.cli = APIClient()
        self.url = reverse("wh_telegram", kwargs={"secret": "s3cr3t"})

    # ---------- helpers ----------
    def _payload(self, *, update_id: int = 100, chat_id: int = 12345, text: str = "hello") -> TelegramUpdate:
        return {
            "update_id": update_id,
            "message": {
                "message_id": 1,
                "date": 1,
                "chat": {"id": chat_id, "type": "private"},
                "text": text,
            },
        }

    def _post(self, body: TelegramUpdate) -> HttpResponse:
        return cast(HttpResponse, self.cli.post(self.url, data=body, format="json"))

    @staticmethod
    def _json(resp: HttpResponse) -> dict:
        """Parse JSON from Django JsonResponse or raw HttpResponse."""
        try:
            return resp.json()  # available in Django test responses
        except Exception:
            return json.loads(resp.content.decode("utf-8"))

    # ---------- tests ----------
    def test_happy_path_creates_contact_message_and_marks_event_processed(self):
        body = self._payload(update_id=100, chat_id=12345, text="hello")

        resp = self._post(body)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self._json(resp), {"ok": True})

        # Contact created (external_id == chat_id as string)
        contact = orm.Contact.objects.get(channel_id=self.channel.pk, external_id="12345")

        # Message stored as inbound
        msg = orm.Message.objects.get(contact_id=contact.pk)
        self.assertEqual(msg.direction, orm.Message.Direction.INBOUND)
        self.assertEqual(msg.body, "hello")
        self.assertIsNone(getattr(msg, "user_id", None))

        # WebhookEvent marked as processed
        evt = orm.WebhookEvent.objects.get(
            channel_id=self.channel.pk, external_event_id=str(100)
        )
        self.assertEqual(evt.status, orm.WebhookEvent.Status.PROCESSED)

    def test_wrong_secret_returns_403(self):
        bad_url = reverse("wh_telegram", kwargs={"secret": "wrong"})
        resp = cast(HttpResponse, self.cli.post(bad_url, data=self._payload(), format="json"))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(orm.WebhookEvent.objects.count(), 0)
        self.assertEqual(orm.Message.objects.count(), 0)

    def test_idempotency_duplicate_update_does_not_duplicate_message(self):
        body = self._payload(update_id=200, chat_id=999, text="ping")

        r1 = self._post(body)
        self.assertEqual(r1.status_code, status.HTTP_200_OK)

        r2 = self._post(body) 
        self.assertEqual(r2.status_code, status.HTTP_200_OK)

        # Only one event and one message exist
        self.assertEqual(
            orm.WebhookEvent.objects.filter(
                channel_id=self.channel.pk, external_event_id=str(200)
            ).count(),
            1,
        )
        self.assertEqual(orm.Message.objects.filter(contact__external_id="999").count(), 1)

    def test_non_text_update_is_ignored_but_returns_ok(self):
        body: TelegramUpdate = {
            "update_id": 300,
            "message": {
                "message_id": 10,
                "date": 1,
                "chat": {"id": 777, "type": "private"},
            },
        }
        resp = self._post(body)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self._json(resp), {"ok": True})
        self.assertEqual(orm.Message.objects.count(), 0)
        self.assertEqual(orm.WebhookEvent.objects.count(), 0)

    def test_invalid_json_returns_400(self):
        # Use raw Django client to send broken JSON (APIClient serializes valid JSON)
        from django.test import Client as DjangoClient
        cli_raw = DjangoClient()
        resp = cli_raw.post(self.url, data="{not-json", content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        self.assertIn(b"invalid json", resp.content)
        self.assertEqual(orm.WebhookEvent.objects.count(), 0)
        self.assertEqual(orm.Message.objects.count(), 0)
