from typing import Protocol, runtime_checkable

@runtime_checkable
class MessageRepo(Protocol):
    def save_outbound(self, *, contact_id: int, body: str, user_id: int) -> int:
        """Create outbound message in 'queued' state and return its id."""
        ...

    def set_sent(self, message_id: int, channel_message_id: str) -> None:
        """Mark message as 'sent' and store provider message id."""
        ...

    def set_failed(self, message_id: int, error: str) -> None:
        """Mark message as 'failed'."""
        ...
