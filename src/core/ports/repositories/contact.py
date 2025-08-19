from dataclasses import dataclass
from typing import Optional, Protocol, runtime_checkable

@dataclass(frozen=True)
class ContactWithChannel:
    id: int
    channel_id: int
    external_id: str

@runtime_checkable
class ContactRepo(Protocol):
    def get_with_channel(self, contact_id: int) -> Optional[ContactWithChannel]:
        """Return contact+channel info or None."""
        ...

    def get_id_by_uuid(self, contact_uuid: str) -> Optional[int]:
        """Resolve internal id from UUID or None."""
        ...
