from __future__ import annotations

from celery import shared_task
from django.core.cache import cache
from apps.infra.adapters.brokers.outbox_dispatcher import process_batch
from apps.infra import dependencies

LOCK_KEY = "tasks:outbox:lock"
LOCK_TTL = 50  # seconds

def _acquire_lock() -> bool:
    return cache.add(LOCK_KEY, "1", LOCK_TTL)

def _release_lock() -> None:
    cache.delete(LOCK_KEY)

@shared_task(
    name="outbox.process_once",
    acks_late=True,
    max_retries=3,
    default_retry_delay=10,
)
def process_outbox_once(*, limit: int = 100) -> dict:
    """
    Process a single batch of outbox events.
    Returns {"processed": N, "locked": bool}
    """
    locked = not _acquire_lock()
    if locked:
        return {"processed": 0, "locked": True}

    try:
        n = process_batch(
            limit=limit,
            uow_factory=dependencies.uow,
            client_provider=dependencies.channel_client_provider,
        )
        return {"processed": int(n), "locked": False}
    finally:
        _release_lock()

@shared_task(
    name="outbox.drain",
    acks_late=True,
)
def drain_outbox(*, limit: int = 100, max_loops: int = 10, stop_on_idle: bool = True) -> dict:
    total = 0
    loops = 0
    while loops < max_loops:
        res = process_outbox_once(limit=limit)
        total += int(res.get("processed", 0))
        loops += 1
        if stop_on_idle and res.get("processed", 0) == 0:
            break
    return {"processed": total, "loops": loops}
