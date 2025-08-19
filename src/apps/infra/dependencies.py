# src/apps/infra/dependencies.py
import os
from apps.infra.adapters.clients.telegram import TelegramClient
from core.ports.clients.messaging import ChannelClient
from core.ports.uow import UnitOfWorkPort
from apps.infra import models as orm
from apps.infra.adapters.repositories.uow_django import DjangoUnitOfWork
from apps.infra.adapters.repositories.contact import DjangoContactRepo
from apps.infra.adapters.repositories.message import DjangoMessageRepo
from apps.infra.adapters.repositories.outbox import DjangoOutboxRepo
from apps.infra.adapters.clients.telegram import TelegramClient
from apps.infra.adapters.clients.channel_mock import ChannelClientFake

__all__ = ["uow", "channel_client_provider"]

def uow() -> UnitOfWorkPort:
    return DjangoUnitOfWork(
        contacts=DjangoContactRepo(),
        messages=DjangoMessageRepo(),
        outbox=DjangoOutboxRepo(),
    )

def channel_client_provider(channel_id: int) -> ChannelClient:
    use_fake = os.getenv("USE_FAKE_CHANNELS", "1").lower() in ("1","true","yes","on")
    ch = orm.Channel.objects.only("name", "settings").get(id=channel_id)
    if ch.name == "telegram":
        return ChannelClientFake() if use_fake else TelegramClient(ch.settings["bot_token"])
    raise NotImplementedError(f"Channel not supported: {ch.name}")
