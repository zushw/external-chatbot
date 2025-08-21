from __future__ import annotations

from typing import cast
from rest_framework.test import APITestCase, APIClient
from rest_framework.response import Response as DRFResponse
from rest_framework import status
from django.urls import reverse

from apps.auth_app.adapters.token_auth import AgentPrincipal
from apps.infra import models as orm
from apps.infra.mappers.message import SendMessageRequestPayload
from core.dto.message import SendMessageResponse


class SendAgentMessageTests(APITestCase):
    """Unit tests for POST /v1/message/send (agent enqueues an outbound message)."""

    def setUp(self) -> None:
        # Agent (principal)
        self.agent = orm.User.objects.create(
            username="agent1", name="Agent One", password="hashed", active=True
        )

        # Channel + Contact
        self.channel = orm.Channel.objects.create(
            name="telegram", settings={"bot_token": "dummy-token"}
        )
        self.contact = orm.Contact.objects.create(
            channel=self.channel, external_id="12345", meta={}
        )

        # Authenticated client
        self.cli = APIClient()
        self.cli.force_authenticate(
            user=AgentPrincipal(id=self.agent.pk, username=self.agent.username)
        )

        self.url = reverse("send_message")

    # ---------- helpers ----------
    def _post(self, payload: SendMessageRequestPayload) -> DRFResponse:
        return cast(DRFResponse, self.cli.post(self.url, data=payload, format="json"))

    # ---------- tests ----------
    def test_send_message_happy_path_returns_202_and_enqueues_outbox(self):
        payload: SendMessageRequestPayload = {
            "contact_id": self.contact.pk,
            "body": "Hello from agent",
        }

        resp = self._post(payload)
        self.assertEqual(resp.status_code, status.HTTP_202_ACCEPTED, resp.data)

        dto = SendMessageResponse.from_dict(cast(dict, resp.data))
        self.assertEqual(dto.status, "queued")
        self.assertIsInstance(dto.message_id, int)

        # ORM assertions
        mid = dto.message_id
        msg = orm.Message.objects.get(id=mid)
        self.assertEqual(getattr(msg, "contact_id", None), self.contact.pk)
        self.assertEqual(getattr(msg, "user_id", None), self.agent.pk)
        self.assertEqual(msg.direction, orm.Message.Direction.OUTBOUND)
        self.assertEqual(msg.status, orm.Message.Status.QUEUED)
        self.assertEqual(msg.body, "Hello from agent")

        evt = orm.OutboxEvent.objects.get(
            aggregate="message",
            aggregate_id=mid,
            event_type="OutboundMessageQueued",
        )
        self.assertEqual(evt.payload.get("message_id"), mid)
        self.assertEqual(evt.payload.get("contact_id"), self.contact.pk)
        self.assertEqual(evt.payload.get("channel_id"), self.channel.pk)
        self.assertEqual(evt.payload.get("external_id"), "12345")
        self.assertEqual(evt.payload.get("text"), "Hello from agent")

    def test_empty_body_is_400_serializer_validation(self):
        payload: SendMessageRequestPayload = {"contact_id": self.contact.pk, "body": "   "}
        resp = self._post(payload)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("body", cast(dict, resp.data))

    def test_contact_not_found_is_400_domain_error(self):
        payload: SendMessageRequestPayload = {"contact_id": 999999, "body": "Hi"}
        resp = self._post(payload)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(cast(dict, resp.data).get("detail"), "Unexisting contact.")

    def test_unauthenticated_is_403_or_401(self):
        anon = APIClient()  # no force_authenticate
        payload: SendMessageRequestPayload = {"contact_id": self.contact.pk, "body": "Hello"}
        r = cast(DRFResponse, anon.post(self.url, data=payload, format="json"))
        self.assertIn(r.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))
