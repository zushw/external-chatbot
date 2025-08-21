from __future__ import annotations

from typing import Dict, TypedDict, Any, cast
from rest_framework.test import APITestCase, APIClient
from rest_framework.response import Response as DRFResponse
from rest_framework import status

from apps.auth_app.adapters.token_auth import AgentPrincipal
from apps.infra import models as orm
from core.dto.message import (
    Direction, MsgStatus, SortDir,
    MessagePage,
)

class SearchRequestPayload(TypedDict, total=False):
    page: int
    size: int
    sort: Dict[str, SortDir]
    filters: Dict[str, Any]

class MessageSearchTests(APITestCase):
    def setUp(self) -> None:
        self.agent = orm.User.objects.create(
            username="agent1", name="Agent One", password="hashed", active=True
        )
        self.cli = APIClient()
        self.cli.force_authenticate(
            user=AgentPrincipal(id=self.agent.pk, username=self.agent.username)
        )

        self.channel = orm.Channel.objects.create(name="telegram", settings={"bot_token": "dummy"})
        self.c1 = orm.Contact.objects.create(channel=self.channel, external_id="111", meta={})
        self.c2 = orm.Contact.objects.create(channel=self.channel, external_id="222", meta={})

        def mk_msg(*, contact: orm.Contact, body: str, direction: Direction,
                   status_: MsgStatus, user: orm.User | None = None, created_at=None) -> orm.Message:
            m = orm.Message.objects.create(
                contact=contact, user=user, body=body, direction=direction, status=status_
            )
            if created_at is not None:
                m.created_at = created_at
                m.save(update_fields=["created_at"])
            return m

        from datetime import timedelta
        from django.utils import timezone
        now = timezone.now()

        for i in range(1, 16):
            mk_msg(contact=self.c1, body=f"c1-{i}", direction="inbound",
                   status_="received", created_at=now - timedelta(minutes=60 - i))
        for i in range(1, 11):
            mk_msg(contact=self.c2, body=f"hello world #{i}", direction="outbound",
                   status_="queued", user=self.agent, created_at=now - timedelta(minutes=30 - i))

        self.url = "/v1/message/search"

    def _post(self, payload: SearchRequestPayload) -> MessagePage:
        resp = cast(DRFResponse, self.cli.post(self.url, data=payload, format="json"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.data)
        body = cast(Dict[str, Any], resp.data)
        return MessagePage.from_dict(body)

    def _payload(self, **overrides: Any) -> SearchRequestPayload:
        p: SearchRequestPayload = {"page": 1, "size": 10, "sort": {}, "filters": {}}
        cast(Dict[str, Any], p).update(overrides)
        return p

    def test_pagination_page_2_size_10_sorted_by_id_asc(self):
        res = self._post(self._payload(page=2, size=10, sort={"id": "asc"}))
        rows = res.data
        pg = res.pagination

        self.assertEqual(len(rows), 10)
        ids = [r.id for r in rows]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(pg.page, 2)
        self.assertEqual(pg.size, 10)
        self.assertEqual(pg.total_items, 25)
        self.assertGreaterEqual(pg.total_pages, 3)

    def test_filter_by_contact_id(self):
        res = self._post(self._payload(size=50, sort={"id": "asc"}, filters={"contact_id": self.c2.pk}))
        rows = res.data
        self.assertTrue(rows)
        self.assertTrue(all(r.contact_id == self.c2.pk for r in rows))
        self.assertEqual(len(rows), 10)

    def test_filter_by_direction_and_status(self):
        res = self._post(self._payload(size=100, sort={"id": "asc"}, filters={"direction": "outbound", "status": "queued"}))
        rows = res.data
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(r.direction == "outbound" and r.status == "queued" for r in rows))
        self.assertTrue(all(r.user_id == self.agent.pk for r in rows))

    def test_search_body_icontains(self):
        res = self._post(self._payload(size=100, sort={"id": "asc"}, filters={"search": "world"}))
        rows = res.data
        self.assertEqual(len(rows), 10)
        self.assertTrue(all("world" in r.body.lower() for r in rows))

    def test_created_at_range_filters(self):
        res_all = self._post(self._payload(size=100, sort={"created_at": "asc"}))
        c2_rows = [r for r in res_all.data if r.contact_id == self.c2.pk]
        self.assertGreaterEqual(len(c2_rows), 2)
        target = c2_rows[1]

        from datetime import timedelta
        start_dt = target.created_at - timedelta(seconds=1)
        end_dt = target.created_at + timedelta(seconds=1)
        start = start_dt.isoformat().replace("+00:00", "Z")
        end = end_dt.isoformat().replace("+00:00", "Z")

        res = self._post(self._payload(size=100, sort={"created_at": "asc"}, filters={"created_after": start, "created_before": end}))
        rows = res.data
        self.assertGreaterEqual(len(rows), 1)
        for r in rows:
            self.assertGreaterEqual(r.created_at, start_dt)
            self.assertLessEqual(r.created_at, end_dt)

    def test_default_sort_applies_when_sort_missing(self):
        res = self._post({"page": 1, "size": 5, "filters": {}})
        rows = res.data
        ids = [r.id for r in rows]
        self.assertEqual(ids, sorted(ids))
