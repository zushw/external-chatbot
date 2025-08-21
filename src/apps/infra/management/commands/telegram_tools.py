from __future__ import annotations
import os
from django.core.management.base import BaseCommand, CommandError
from apps.infra.services.telegram_webhook_ptb import (
    set_webhook_sync, delete_webhook_sync, get_me_sync
)

class Command(BaseCommand):
    help = "Telegram helpers: set-webhook|delete-webhook|get-me"

    def add_arguments(self, parser):
        parser.add_argument("action", choices=["set-webhook", "delete-webhook", "get-me"])

    def handle(self, *args, **opts):
        from apps.infra import models as orm
        ch = orm.Channel.objects.get(name__iexact="telegram")
        token = (ch.settings or {}).get("bot_token")
        secret = (ch.settings or {}).get("webhook_secret") or os.getenv("TELEGRAM_WEBHOOK_SECRET")
        base = os.getenv("PUBLIC_BASE_URL")

        action = opts["action"]
        if action == "set-webhook":
            if not (token and secret and base):
                raise CommandError("Missing bot_token/webhook_secret/PUBLIC_BASE_URL")
            url = f"{base.rstrip('/')}/webhooks/telegram/{secret}"
            set_webhook_sync(token=token, url=url)
            self.stdout.write(self.style.SUCCESS(f"Webhook set to {url}"))

        elif action == "delete-webhook":
            if not token:
                raise CommandError("Missing bot_token")
            delete_webhook_sync(token=token, drop_pending_updates=True)
            self.stdout.write(self.style.SUCCESS("Webhook deleted."))

        else:  # get-me
            if not token:
                raise CommandError("Missing bot_token")
            me = get_me_sync(token=token)
            self.stdout.write(str(me))
