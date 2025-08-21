from __future__ import annotations
from datetime import timedelta
from typing import TypedDict
from django.db import transaction
from django.utils import timezone
from apps.infra import models as orm

class PurgeResult(TypedDict):
    deleted: int
    cutoff: str 

def purge_old_messages_impl(*, older_than_days: int = 30, batch_size: int = 1000) -> PurgeResult:
    cutoff_dt = timezone.now() - timedelta(days=int(older_than_days))
    total_deleted = 0

    base_qs = orm.Message.objects.filter(created_at__lt=cutoff_dt)
    while True:
        ids = list(base_qs.order_by("id").values_list("id", flat=True)[: int(batch_size)])
        if not ids:
            break
        with transaction.atomic():
            deleted_count, _ = orm.Message.objects.filter(id__in=ids).delete()
            total_deleted += int(deleted_count)

    return {"deleted": total_deleted, "cutoff": cutoff_dt.isoformat()}
