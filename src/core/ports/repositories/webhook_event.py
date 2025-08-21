from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Protocol, Dict

@dataclass(frozen=True)
class WebhookEventDTO:
    id: int
    channel_id: int
    external_event_id: str
    payload: Dict
    status: str  # "new" | "processed" | "error"

class WebhookEventRepo(Protocol):
    def try_register_new(self, *, channel_id: int, external_event_id: str, payload: Dict) -> Optional[int]:
        """Insert idempotently. Return event_id if created; None if duplicate."""
        ...

    def mark_processed(self, event_id: int) -> None: ...
    def mark_error(self, event_id: int, error: str) -> None: ...
