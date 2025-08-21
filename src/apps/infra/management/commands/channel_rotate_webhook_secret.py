from __future__ import annotations
import secrets
from typing import Any, Dict
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.infra import models as orm

class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--id", type=int, required=False, help="Channel id")
        parser.add_argument("--name", type=str, required=False, help="Channel name (e.g., telegram)")
        parser.add_argument("--keep-prev", action="store_true", help="Keep previous secret in settings['webhook_secret_prev']")

    def handle(self, *args, **opts):
        channel_id = opts.get("id")
        name = opts.get("name")
        if not channel_id and not name:
            raise CommandError("Provide --id or --name")

        if channel_id:
            ch = orm.Channel.objects.only("id", "name", "settings").get(id=channel_id)
        else:
            ch = orm.Channel.objects.only("id", "name", "settings").get(name=name)

        new_secret = secrets.token_urlsafe(32)  # strong, URL-safe
        with transaction.atomic():
            settings: Dict[str, Any] = dict(ch.settings or {})
            if opts.get("keep_prev") and settings.get("webhook_secret"):
                settings["webhook_secret_prev"] = settings["webhook_secret"]
            settings["webhook_secret"] = new_secret
            orm.Channel.objects.filter(id=ch.pk).update(settings=settings)

        self.stdout.write(self.style.SUCCESS(
            f"Channel {ch.name} (id={ch.pk}) webhook_secret rotated.\n"
            f"Use this in your webhook URL path: {new_secret}"
        ))
