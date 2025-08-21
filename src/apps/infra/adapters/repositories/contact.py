from __future__ import annotations
from typing import Optional
from django.db import transaction
from apps.infra import models as orm
from core.ports.repositories.contact import ContactRepo, ContactWithChannel

class DjangoContactRepo(ContactRepo):
    def get_with_channel(self, contact_id: int) -> Optional[ContactWithChannel]:
        qs = orm.Contact.objects.filter(id=contact_id).values("id", "channel_id", "external_id")
        row = qs.first()
        if not row:
            return None
        return ContactWithChannel(id=int(row["id"]), channel_id=int(row["channel_id"]), external_id=str(row["external_id"]))

    def get_id_by_uuid(self, contact_uuid: str) -> Optional[int]:
        row = orm.Contact.objects.filter(uuid=contact_uuid).values_list("id", flat=True).first()
        return int(row) if row is not None else None

    @transaction.atomic
    def get_or_create_by_channel_external(self, *, channel_id: int, external_id: str) -> ContactWithChannel:
        obj, _created = orm.Contact.objects.get_or_create(
            channel_id=channel_id,
            external_id=str(external_id),
            defaults={"meta": {}},
        )
        return ContactWithChannel(id=int(obj.pk), channel_id=int(getattr(obj, "contact_id", 0)), external_id=str(obj.external_id))
