from __future__ import annotations
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.infra import models as orm
from apps.infra.services.cleanup import purge_old_messages_impl

@override_settings(CELERY_TASK_ALWAYS_EAGER=True)
class MessageCleanupTests(TestCase):
    def setUp(self) -> None:
        ch = orm.Channel.objects.create(name="telegram", settings={})
        c  = orm.Contact.objects.create(channel=ch, external_id="u1", meta={})

        # 5 very old messages (31 days)
        old_ts = timezone.now() - timedelta(days=31)
        self.old_ids = []
        for i in range(5):
            m = orm.Message.objects.create(
                contact=c, user=None, body=f"old-{i}",
                direction=orm.Message.Direction.INBOUND,
                status=orm.Message.Status.RECEIVED,
            )
            # override created_at for test determinism
            m.created_at = old_ts
            m.save(update_fields=["created_at"])
            self.old_ids.append(m.pk)

        # 3 recent messages (10 days)
        recent_ts = timezone.now() - timedelta(days=10)
        for i in range(3):
            m = orm.Message.objects.create(
                contact=c, user=None, body=f"new-{i}",
                direction=orm.Message.Direction.INBOUND,
                status=orm.Message.Status.RECEIVED,
            )
            m.created_at = recent_ts
            m.save(update_fields=["created_at"])

    def test_purge_deletes_only_older_than_threshold(self):
        # Call the task function directly to avoid treating its .delay attribute as non-callable
        res = purge_old_messages_impl(older_than_days=30, batch_size=2)
        # All 5 old messages must be removed, recent ones stay
        remaining_old = orm.Message.objects.filter(id__in=self.old_ids).count()
        self.assertEqual(remaining_old, 0)
        self.assertEqual(orm.Message.objects.count(), 3)
        self.assertGreaterEqual(res["deleted"], 5)
