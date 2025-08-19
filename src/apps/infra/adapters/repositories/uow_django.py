from django.db import transaction
from core.ports.uow import UnitOfWorkPort
from core.ports.repositories.contact import ContactRepo
from core.ports.repositories.message import MessageRepo
from core.ports.repositories.outbox import OutboxRepo

class DjangoUnitOfWork(UnitOfWorkPort):
    contacts: ContactRepo
    messages: MessageRepo
    outbox: OutboxRepo

    def __init__(self, contacts: ContactRepo, messages: MessageRepo, outbox: OutboxRepo):
        self.contacts = contacts
        self.messages = messages
        self.outbox = outbox
        self._tx = None

    def __enter__(self):
        self._tx = transaction.atomic()
        self._tx.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._tx is not None:
            self._tx.__exit__(exc_type, exc, tb)

    def commit(self) -> None:
        # atomic() comita ao sair se não houve rollback; manter método por contrato
        return

    def rollback(self) -> None:
        transaction.set_rollback(True)
