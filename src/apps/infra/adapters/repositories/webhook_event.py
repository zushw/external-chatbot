from __future__ import annotations
from django.db import transaction
from django.utils import timezone
from typing import Optional, Dict
from apps.infra import models as orm
from core.ports.repositories.webhook_event import WebhookEventRepo

class DjangoWebhookEventRepo(WebhookEventRepo):
    @transaction.atomic
    def try_register_new(self, *, channel_id: int, external_event_id: str, payload: Dict) -> Optional[int]:
        obj, created = orm.WebhookEvent.objects.get_or_create(
            channel_id=channel_id,
            external_event_id=str(external_event_id),
            defaults={"payload": payload, "status": orm.WebhookEvent.Status.NEW},
        )
        return int(obj.pk) if created else None

    def mark_processed(self, event_id: int) -> None:
        orm.WebhookEvent.objects.filter(id=event_id).update(
            status=orm.WebhookEvent.Status.PROCESSED,
            processed_at=timezone.now(),
            error=None,
        )

    def mark_error(self, event_id: int, error: str) -> None:
        orm.WebhookEvent.objects.filter(id=event_id).update(
            status=orm.WebhookEvent.Status.ERROR,
            processed_at=timezone.now(),
            error=str(error)[:500],
        )
