from dataclasses import dataclass
from typing import Protocol, Optional, List, Dict


@dataclass(frozen=True)
class ChannelDTO:
    id: int
    name: str
    settings: Dict  # provider-specific settings (e.g., {"bot_token": "..."})


class ChannelRepo(Protocol):
    """Port for channel persistence. No Django or ORM types here."""

    def create(self, *, name: str, settings: Dict) -> int:
        """Insert a new channel and return its integer id."""
        ...

    def get_by_id(self, channel_id: int) -> Optional[ChannelDTO]:
        """Return a channel by id or None if not found."""
        ...

    def get_by_name(self, name: str) -> Optional[ChannelDTO]:
        """Return a channel by unique name or None if not found."""
        ...

    def update_settings(self, channel_id: int, settings: Dict) -> None:
        """Replace settings for the given channel."""
        ...

    def list_all(self, *, limit: int = 100, offset: int = 0) -> List[ChannelDTO]:
        """Return a paginated list of channels."""
        ...
