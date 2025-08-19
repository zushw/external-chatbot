from typing import Optional
from core.ports.repositories.contact import ContactRepo, ContactWithChannel
from apps.infra import models as orm

class DjangoContactRepo(ContactRepo):
    def get_with_channel(self, contact_id: int) -> Optional[ContactWithChannel]:
        row = (
            orm.Contact.objects
            .select_related("channel")
            .filter(id=contact_id)
            .values("id", "channel_id", "external_id")
            .first()
        )
        if not row:
            return None
        return ContactWithChannel(
            id=row["id"], channel_id=row["channel_id"], external_id=row["external_id"]
        )

    def get_id_by_uuid(self, contact_uuid: str) -> Optional[int]:
        row = (
            orm.Contact.objects
            .filter(uuid=contact_uuid)
            .values_list("id", flat=True)
            .first()
        )
        return int(row) if row else None
