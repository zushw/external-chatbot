from core.ports.repositories.message import MessageRepo
from apps.infra import models as orm

class DjangoMessageRepo(MessageRepo):
    def save_outbound(self, *, contact_id: int, body: str, user_id: int) -> int:
        m = orm.Message.objects.create(
            contact_id=contact_id,
            body=body,
            user_id=user_id,
            direction=orm.Message.Direction.OUTBOUND,
            status=orm.Message.Status.QUEUED,
        )
        return int(m.pk)

    def set_sent(self, message_id: int, channel_message_id: str) -> None:
        orm.Message.objects.filter(id=message_id).update(
            status=orm.Message.Status.SENT,
            channel_message_id=channel_message_id,
        )

    def set_failed(self, message_id: int, error: str) -> None:
        orm.Message.objects.filter(id=message_id).update(
            status=orm.Message.Status.FAILED,
        )
