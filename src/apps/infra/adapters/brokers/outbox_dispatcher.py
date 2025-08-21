from __future__ import annotations

from typing import Callable
from core.ports.clients.messaging import ChannelClient
from core.ports.uow import UnitOfWorkPort
from core.ports.repositories.outbox import OutboxEventDTO

# Factories/providers
UowFactory = Callable[[], UnitOfWorkPort]
ClientProvider = Callable[[int], ChannelClient]

# Contract for the event this dispatcher knows how to process
EVENT_TYPE = "OutboundMessageQueued"


def _process_one(
    evt: OutboxEventDTO,
    *,
    uow: UnitOfWorkPort,
    client_provider: ClientProvider,
) -> bool:
    """
    Process a single OutboundMessageQueued event.
    Returns True when the message is sent and the event is marked as done.
    Returns False when the message failed and the event is marked as error.
    Unknown events are marked done to avoid blocking.
    """
    if evt.event_type != EVENT_TYPE:
        # Unknown event: do not block the queue
        uow.outbox.mark_done(evt.id)
        uow.commit()
        return False

    payload = evt.payload or {}
    message_id = int(payload["message_id"])
    channel_id = int(payload["channel_id"])
    external_id = str(payload["external_id"])
    text = str(payload["text"])

    client = client_provider(channel_id)
    try:
        channel_message_id = client.send_text(external_id, text)
        uow.messages.set_sent(message_id, str(channel_message_id))
        uow.outbox.mark_done(evt.id)
        uow.commit()
        return True
    except Exception as e:
        # Keep the error concise; details/logging should happen in infra
        uow.messages.set_failed(message_id, str(e))
        uow.outbox.mark_error(evt.id, str(e))
        uow.commit()
        return False


def process_batch(
    *,
    limit: int,
    uow_factory: UowFactory,
    client_provider: ClientProvider,
) -> int:
    """
    Fetch up to `limit` events and process them.
    Returns the count of successfully processed messages.
    """
    with uow_factory() as uow:
        events = uow.outbox.fetch_batch(limit=limit)

    if not events:
        return 0

    processed = 0
    for evt in events:
        # Each event in its own transaction boundary
        with uow_factory() as uow:
            ok = _process_one(evt, uow=uow, client_provider=client_provider)
            if ok:
                processed += 1
    return processed
