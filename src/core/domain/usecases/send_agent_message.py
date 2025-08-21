from dataclasses import dataclass
from ...ports.uow import UnitOfWorkPort

@dataclass(frozen=True)
class OutboundMessageDTO:
    contact_id: int
    text: str
    user_id: int

class SendAgentMessageError(Exception): pass

def handle(dto: OutboundMessageDTO, uow: UnitOfWorkPort) -> int:
    text = (dto.text or "").strip()
    if not text:
        raise SendAgentMessageError("Required non-empty text.")

    contact = uow.contacts.get_with_channel(dto.contact_id)
    if not contact:
        raise SendAgentMessageError("Unexisting contact.")

    with uow:
        message_id = uow.messages.save_outbound(
            contact_id=contact.id, body=text, user_id=dto.user_id
        )
        uow.outbox.enqueue(
            event_type="OutboundMessageQueued",
            aggregate="message",
            aggregate_id=message_id,
            payload={
                "message_id": message_id,
                "contact_id": contact.id,
                "channel_id": contact.channel_id,
                "external_id": contact.external_id,
                "text": text,
            },
        )
        uow.commit()
        return message_id
