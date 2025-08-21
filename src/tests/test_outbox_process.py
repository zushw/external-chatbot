from __future__ import annotations

from typing import cast
from unittest.mock import patch

from rest_framework.test import APITestCase, APIClient
from rest_framework.response import Response as DRFResponse

from apps.auth_app.adapters.token_auth import AgentPrincipal
from apps.infra import models as orm
from core.ports.clients.messaging import ChannelClient


class OutboxProcessingTests(APITestCase):
    def setUp(self) -> None:
        # Agent + auth
        self.agent = orm.User.objects.create(
            username="a1", name="Agent", password="x", active=True
        )
        self.cli = APIClient()
        self.cli.force_authenticate(
            user=AgentPrincipal(id=self.agent.pk, username=self.agent.username)
        )

        # Channel + contact
        self.channel = orm.Channel.objects.create(
            name="telegram", settings={"bot_token": "dummy"}
        )
        self.contact = orm.Contact.objects.create(
            channel=self.channel, external_id="12345", meta={}
        )

        # Seed one queued outbound message via the public API
        resp = cast(
            DRFResponse,
            self.cli.post(
                "/v1/message/send",
                data={"contact_id": self.contact.pk, "body": "ping"},
                format="json",
            ),
        )
        assert resp.status_code == 202, resp.data
        self.message_id = int(cast(dict, resp.data)["message_id"])

    def test_process_outbox_happy_path_marks_sent_and_sets_channel_message_id(self):
        # Fake provider that always succeeds
        class _ClientFake(ChannelClient):
            def send_text(self, external_id: str, text: str) -> str:
                return "tg-999"

        with patch("apps.infra.dependencies.channel_client_provider", return_value=_ClientFake()):
            r = cast(DRFResponse, self.cli.patch("/v1/message/process", data={}, format="json"))
            self.assertIn(r.status_code, (200, 202))

        msg = orm.Message.objects.get(id=self.message_id)
        self.assertEqual(msg.status, orm.Message.Status.SENT)
        self.assertEqual(msg.channel_message_id, "tg-999")

        # Either processed_at is set or the event was removed
        exists_processed = orm.OutboxEvent.objects.filter(
            aggregate="message",
            aggregate_id=self.message_id,
            processed_at__isnull=False,
        ).exists()
        exists_any = orm.OutboxEvent.objects.filter(
            aggregate="message", aggregate_id=self.message_id
        ).exists()
        self.assertTrue(exists_processed or not exists_any)

    def test_process_outbox_error_marks_failed(self):
        # Fake provider that always fails
        class _ClientFail(ChannelClient):
            def send_text(self, external_id: str, text: str) -> str:
                raise RuntimeError("provider down")

        # Enqueue a second message
        resp = cast(
            DRFResponse,
            self.cli.post(
                "/v1/message/send",
                data={"contact_id": self.contact.pk, "body": "boom"},
                format="json",
            ),
        )
        self.assertEqual(resp.status_code, 202)
        mid2 = int(cast(dict, resp.data)["message_id"])

        with patch("apps.infra.dependencies.channel_client_provider", return_value=_ClientFail()):
            r = cast(DRFResponse, self.cli.patch("/v1/message/process", data={}, format="json"))
            self.assertIn(r.status_code, (200, 202))

        m2 = orm.Message.objects.get(id=mid2)
        self.assertEqual(m2.status, orm.Message.Status.FAILED)

        ev = (
            orm.OutboxEvent.objects.filter(
                aggregate="message", aggregate_id=mid2
            )
            .order_by("-id")
            .first()
        )
        if ev:
            self.assertGreaterEqual(ev.attempts, 1)
