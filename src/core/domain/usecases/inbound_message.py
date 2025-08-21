from __future__ import annotations
from typing import Optional
from ...ports.uow import UnitOfWorkPort
from ...ports.repositories.contact import ContactWithChannel
from ...dto.inbound import InboundText

class IngestInboundError(Exception): pass

def handle(dto: InboundText, uow: UnitOfWorkPort) -> Optional[int]:
    """
    Idempotently ingest a channel inbound text message.
    Returns message_id if a new message was stored; None if duplicate or ignored.
    """
    text = (dto.text or "").strip()
    if not text:
        return None

    with uow:
        # 1) Idempotency on webhook event
        evt_id = uow.webhook_events.try_register_new(
            channel_id=dto.channel_id,
            external_event_id=dto.dedup_key,
            payload=dto.payload or {},
        )
        if evt_id is None:
            # Duplicate: ack without storing another message
            return None

        # 2) Ensure contact exists
        contact: ContactWithChannel = uow.contacts.get_or_create_by_channel_external(
            channel_id=dto.channel_id,
            external_id=dto.external_id,
        )

        # 3) Store inbound message
        mid = uow.messages.save_inbound(contact_id=contact.id, body=text)

        # 4) Mark event processed
        uow.webhook_events.mark_processed(evt_id)
        uow.commit()
        return mid
