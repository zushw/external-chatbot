from core.ports.clients.messaging import ChannelClient
from apps.infra.dependencies import uow as uow_factory, channel_client_provider

def process_batch(limit: int = 100) -> int:
    uow = uow_factory()
    events = uow.outbox.fetch_batch(limit=limit)
    for ev in events:
        try:
            if ev.event_type == "OutboundMessageQueued":
                p = ev.payload
                client: ChannelClient = channel_client_provider(p["channel_id"])
                provider_msg_id = client.send_text(p["external_id"], p["text"])
                uow.messages.set_sent(p["message_id"], provider_msg_id)
            uow.outbox.mark_done(ev.id)
        except Exception as e:
            uow.outbox.mark_error(ev.id, str(e))
    return len(events)
