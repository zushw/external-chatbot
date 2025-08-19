from dataclasses import dataclass
from typing import Any, Dict, List, Protocol, runtime_checkable

@dataclass(frozen=True)
class OutboxEventDTO:
    """Projection used by the worker to process pending events."""
    id: int
    event_type: str
    aggregate: str
    aggregate_id: int
    payload: Dict[str, Any]

@runtime_checkable
class OutboxRepo(Protocol):
    def enqueue(self, event_type: str, aggregate: str, aggregate_id: int, payload: Dict[str, Any]) -> None:
        """Append a new event inside the same transaction as domain writes."""
        ...

    def fetch_batch(self, limit: int = 100) -> List[OutboxEventDTO]:
        """Return up to `limit` unprocessed events (FIFO)."""
        ...

    def mark_done(self, event_id: int) -> None:
        """Mark event as processed."""
        ...

    def mark_error(self, event_id: int, error: str) -> None:
        """Record a failure and increment attempts."""
        ...
