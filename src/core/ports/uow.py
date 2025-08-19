# core/ports/uow.py
from typing import ContextManager, Protocol, runtime_checkable
from .repositories.contact import ContactRepo
from .repositories.message import MessageRepo
from .repositories.outbox import OutboxRepo

@runtime_checkable
class UnitOfWorkPort(Protocol):
    # Repositories available inside the unit of work
    contacts: ContactRepo
    messages: MessageRepo
    outbox: OutboxRepo

    def __enter__(self) -> "UnitOfWorkPort":
        """Begin transaction and return self."""
        ...

    def __exit__(self, exc_type, exc, tb) -> None:
        """End transaction (commit or rollback on error)."""
        ...

    def commit(self) -> None:
        """Commit current transaction (no-op for some implementations)."""
        ...

    def rollback(self) -> None:
        """Mark current transaction for rollback."""
        ...
