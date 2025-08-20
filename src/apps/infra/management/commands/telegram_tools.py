from __future__ import annotations
import os, asyncio
from django.core.management.base import BaseCommand, CommandError
from telegram import Bot

async def _set_webhook(bot: Bot, url: str) -> None:
    ok = await bot.set_webhook(url=url)
    if not ok:
        raise CommandError("set_webhook returned ok=False")

async def _delete_webhook(bot: Bot) -> None:
    ok = await bot.delete_webhook(drop_pending_updates=True)
    if not ok:
        raise CommandError("delete_webhook returned ok=False")

async def _get_me(bot: Bot) -> dict:
    me = await bot.get_me()
    return {"id": me.id, "username": me.username, "name": me.full_name}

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

        if opts["action"] == "set-webhook":
            if not (token and secret and base):
                raise CommandError("Missing bot_token/webhook_secret/PUBLIC_BASE_URL")
            bot = Bot(token=token)
            url = f"{base.rstrip('/')}/webhooks/telegram/{secret}"
            asyncio.run(_set_webhook(bot, url))
            self.stdout.write(self.style.SUCCESS(f"Webhook set to {url}"))
        elif opts["action"] == "delete-webhook":
            if not token:
                raise CommandError("Missing bot_token")
            bot = Bot(token=token)
            asyncio.run(bot.delete_webhook(drop_pending_updates=True))
            self.stdout.write(self.style.SUCCESS("Webhook deleted."))
        else:
            if not token:
                raise CommandError("Missing bot_token")
            bot = Bot(token=token)
            me = asyncio.run(bot.get_me())
            self.stdout.write(str({"id": me.id, "username": me.username, "name": me.full_name}))
