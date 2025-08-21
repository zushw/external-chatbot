from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Protocol

@dataclass(frozen=True)
class ContactWithChannel:
    id: int
    channel_id: int
    external_id: str

class ContactRepo(Protocol):
    def get_with_channel(self, contact_id: int) -> Optional[ContactWithChannel]: ...
    def get_id_by_uuid(self, contact_uuid: str) -> Optional[int]: ...
    def get_or_create_by_channel_external(self, *, channel_id: int, external_id: str) -> ContactWithChannel: ...
