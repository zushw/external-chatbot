from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Optional

# ===== Canonical inbound text message =====
@dataclass(frozen=True)
class InboundText:
    channel_id: int           # Resolve channel by name in adapter, pass id here
    external_id: str          # Channel-side user/chat identifier
    text: str                 # Already normalized text
    dedup_key: str            # Unique per provider event (e.g., Telegram update_id)
    payload: Optional[Dict] = None  # Raw payload for auditing (optional)
