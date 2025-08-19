from apps.infra.adapters.repositories.contact import DjangoContactRepo
from apps.infra.adapters.repositories.message import DjangoMessageRepo
from apps.infra.adapters.repositories.outbox import DjangoOutboxRepo
from apps.infra.adapters.repositories.uow_django import DjangoUnitOfWork

def uow():
    return DjangoUnitOfWork(
        contacts=DjangoContactRepo(),
        messages=DjangoMessageRepo(),
        outbox=DjangoOutboxRepo(),
    )
