from typing import Protocol, runtime_checkable

@runtime_checkable
class ChannelClient(Protocol):
    """Send text to an external messaging channel."""
    def send_text(self, external_id: str, text: str) -> str:
        """Return provider message id."""
        ...