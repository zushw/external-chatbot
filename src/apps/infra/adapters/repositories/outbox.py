from typing import List
from django.utils import timezone
from core.ports.repositories.outbox import OutboxRepo, OutboxEventDTO
from apps.infra import models as orm

class DjangoOutboxRepo(OutboxRepo):
    def enqueue(self, event_type: str, aggregate: str, aggregate_id: int, payload: dict) -> None:
        orm.OutboxEvent.objects.create(
            event_type=event_type,
            aggregate=aggregate,
            aggregate_id=aggregate_id,
            payload=payload,
        )

    def fetch_batch(self, limit: int = 100) -> List[OutboxEventDTO]:
        qs = (
            orm.OutboxEvent.objects
            .filter(processed_at__isnull=True)
            .order_by("occurred_at")[:limit]
            .values("id", "event_type", "aggregate", "aggregate_id", "payload")
        )
        return [
            OutboxEventDTO(
                id=row["id"],
                event_type=row["event_type"],
                aggregate=row["aggregate"],
                aggregate_id=row["aggregate_id"],
                payload=row["payload"],
            )
            for row in qs
        ]

    def mark_done(self, event_id: int) -> None:
        orm.OutboxEvent.objects.filter(id=event_id).update(processed_at=timezone.now())

    def mark_error(self, event_id: int, error: str) -> None:
        # estratégia simples: só incrementa tentativas (você pode logar 'error' em tabela/log)
        ev = orm.OutboxEvent.objects.only("id", "attempts").get(id=event_id)
        ev.attempts += 1
        ev.save(update_fields=["attempts"])
