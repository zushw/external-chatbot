import os
from apps.infra.adapters.clients.telegram import TelegramClientPTB
from apps.infra.adapters.repositories.webhook_event import DjangoWebhookEventRepo
from core.ports.clients.messaging import ChannelClient
from core.ports.repositories import webhook_event
from core.ports.uow import UnitOfWorkPort
from apps.infra import models as orm
from apps.infra.adapters.repositories.uow_django import DjangoUnitOfWork
from apps.infra.adapters.repositories.contact import DjangoContactRepo
from apps.infra.adapters.repositories.message import DjangoMessageRepo
from apps.infra.adapters.repositories.outbox import DjangoOutboxRepo
from apps.infra.adapters.clients.channel_mock import ChannelClientFake

__all__ = ["uow", "channel_client_provider"]

def uow() -> UnitOfWorkPort:
    return DjangoUnitOfWork(
        contacts=DjangoContactRepo(),
        messages=DjangoMessageRepo(),
        outbox=DjangoOutboxRepo(),
        webhook_events=DjangoWebhookEventRepo(),
    )

def channel_client_provider(channel_id: int) -> ChannelClient:
    use_fake = os.getenv("USE_FAKE_CHANNELS", "1").lower() in ("1","true","yes","on")
    impl = os.getenv("TELEGRAM_CLIENT", "ptb").lower()  # "ptb" | "httpx"
    ch = orm.Channel.objects.only("name", "settings").get(id=channel_id)
    if not ch:
        raise NotImplementedError(f"Non-existent channel: {channel_id}")

    if use_fake:
        return ChannelClientFake()

    if ch.name.lower() == "telegram":
        token = (ch.settings or {}).get("bot_token", "")
        return TelegramClientPTB(token)
    
    return ChannelClientFake()

