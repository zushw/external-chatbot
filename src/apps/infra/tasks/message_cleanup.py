from __future__ import annotations
from typing import TypedDict
from celery import shared_task
from apps.infra.services.cleanup import purge_old_messages_impl, PurgeResult

@shared_task(name="maintenance.purge_old_messages", acks_late=True,)
def purge_old_messages(*, older_than_days: int = 30, batch_size: int = 1000) -> PurgeResult:
    return purge_old_messages_impl(older_than_days=older_than_days, batch_size=batch_size)
