from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Dict, Any

@dataclass(frozen=True)
class ProcessOutboxResponse:
    """HTTP response DTO for outbox processing endpoints."""
    processed: int

def as_payload(obj: ProcessOutboxResponse) -> Dict[str, Any]:
    # Keep the payload minimal and explicit.
    return asdict(obj)
