from __future__ import annotations
from contextlib import AbstractContextManager
from typing import Optional

from django.db import transaction

from core.ports.uow import UnitOfWorkPort
from core.ports.repositories.contact import ContactRepo
from core.ports.repositories.message import MessageRepo
from core.ports.repositories.outbox import OutboxRepo
from core.ports.repositories.webhook_event import WebhookEventRepo

from .contact import DjangoContactRepo
from .message import DjangoMessageRepo
from .outbox import DjangoOutboxRepo
from .webhook_event import DjangoWebhookEventRepo


class DjangoUnitOfWork(UnitOfWorkPort, AbstractContextManager):
    """
    Django-backed UnitOfWork. Starts a DB transaction on __enter__ and
    exposes repositories. Commit/rollback are handled by context exit.
    """

    def __init__(
        self,
        *,
        contacts: Optional[ContactRepo] = None,
        messages: Optional[MessageRepo] = None,
        outbox: Optional[OutboxRepo] = None,
        webhook_events: Optional[WebhookEventRepo] = None,
    ):
        self._tx = transaction.atomic()
        self.contacts = contacts or DjangoContactRepo()
        self.messages = messages or DjangoMessageRepo()
        self.outbox = outbox or DjangoOutboxRepo()
        self.webhook_events = webhook_events or DjangoWebhookEventRepo()

    def __enter__(self) -> "DjangoUnitOfWork":
        self._ctx = self._tx.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._tx.__exit__(exc_type, exc, tb)

    def commit(self) -> None:
        # transaction.atomic commits on successful exit
        pass

    def rollback(self) -> None:
        # letting exceptions bubble triggers rollback automatically
        pass
