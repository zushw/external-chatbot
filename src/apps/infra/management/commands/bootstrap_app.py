from __future__ import annotations

import os
import secrets
from typing import Any, Optional, List

from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.infra import models as orm
from apps.infra.services.telegram_webhook_ptb import (
    set_webhook_sync,
    TelegramWebhookError,
)


class Command(BaseCommand):
    help = "Seed minimal data: channel 'telegram' with webhook secret and initial admin user."

    # ---- CLI args ----
    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--quiet",
            action="store_true",
            help="Suppress success/info logs (warnings still appear).",
        )
        parser.add_argument(
            "--reset-telegram-secret",
            action="store_true",
            help="Force regenerating the telegram webhook_secret.",
        )

    # ---- helpers ----
    def _log(self, quiet: bool, msg: str) -> None:
        if not quiet:
            self.stdout.write(self.style.SUCCESS(msg))

    @transaction.atomic
    def _ensure_telegram_channel(self, *, quiet: bool, reset_secret: bool) -> None:
        """
        Ensure there's a 'telegram' channel with:
          - settings.bot_token (from TELEGRAM_BOT_TOKEN if missing)
          - settings.webhook_secret (generated if missing or reset requested)
        Also, optionally calls setWebhook if PUBLIC_BASE_URL and bot_token are available.
        """
        ch, created = orm.Channel.objects.select_for_update().get_or_create(
            name="telegram",
            defaults={"settings": {}},
        )

        settings: dict[str, Any] = dict(ch.settings or {})

        # Inject bot token from env if missing in DB
        token_env = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if token_env and not settings.get("bot_token"):
            settings["bot_token"] = token_env

        # Generate or rotate webhook secret
        need_secret = reset_secret or not bool(settings.get("webhook_secret"))
        if need_secret:
            settings["webhook_secret"] = secrets.token_urlsafe(32)

        # Persist settings changes
        if need_secret or (token_env and not (ch.settings or {}).get("bot_token")):
            ch.settings = settings
            ch.save(update_fields=["settings"])

        if created:
            self._log(quiet, "Created channel 'telegram'.")
        else:
            self._log(quiet, "Ensured channel 'telegram' up-to-date.")

        # Optionally configure Telegram webhook
        base = os.getenv("PUBLIC_BASE_URL")  # e.g. https://your.domain
        auto_set = os.getenv("TELEGRAM_SET_WEBHOOK", "1").lower() in ("1", "true", "yes", "on")
        bot_token = settings.get("bot_token") or ""
        secret = settings.get("webhook_secret") or ""

        if auto_set:
            if not base:
                self.stdout.write(self.style.WARNING("PUBLIC_BASE_URL not set; cannot call setWebhook."))
            elif not bot_token:
                self.stdout.write(self.style.WARNING("TELEGRAM_BOT_TOKEN missing; cannot call setWebhook."))
            elif not secret:
                self.stdout.write(self.style.WARNING("webhook_secret missing; cannot call setWebhook."))
            else:
                url = f"{base.rstrip('/')}/webhooks/telegram/{secret}"
                drop_pending = os.getenv("TELEGRAM_DROP_PENDING_UPDATES", "0").lower() in ("1", "true", "yes", "on")
                try:
                    max_conns = int(os.getenv("TELEGRAM_WEBHOOK_MAX_CONNS", "40") or "40")
                except ValueError:
                    max_conns = 40

                allowed_env = os.getenv("TELEGRAM_ALLOWED_UPDATES")  # e.g. "message,edited_message"
                allowed_updates: Optional[List[str]] = (
                    [s.strip() for s in allowed_env.split(",")] if allowed_env else None
                )

                try:
                    set_webhook_sync(
                        token=bot_token,
                        url=url,
                        allowed_updates=allowed_updates,
                        max_connections=max_conns,
                        drop_pending_updates=drop_pending,
                    )
                    self._log(quiet, f"Telegram setWebhook OK -> {url}")
                except TelegramWebhookError as e:
                    self.stdout.write(self.style.WARNING(f"Telegram setWebhook failed: {e}"))
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"Telegram setWebhook unexpected error: {e}"))

        # Print convenience URL when base provided
        if base and secret:
            self._log(quiet, f"Webhook URL: {base.rstrip('/')}/webhooks/telegram/{secret}")

    @transaction.atomic
    def _ensure_admin_user(self, *, quiet: bool) -> None:
        """
        Ensure an initial application user exists (infra.User, not Django auth User).
        Env:
          ADMIN_USERNAME (default: admin)
          ADMIN_PASSWORD (default: admin123) -> CHANGE IN PROD
          ADMIN_NAME     (default: Admin)
        """
        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "admin123")
        name = os.getenv("ADMIN_NAME", "Admin")

        existed = orm.User.objects.filter(username=username).exists()
        if existed:
            self._log(quiet, f"User '{username}' already exists.")
            return

        orm.User.objects.create(
            username=username,
            name=name,
            password=make_password(password),
            active=True,
        )
        self._log(quiet, f"Created initial user '{username}'.")

    # ---- entry ----
    def handle(self, *args, **opts) -> None:
        quiet: bool = bool(opts.get("quiet"))
        reset_secret: bool = bool(opts.get("reset_telegram_secret"))

        self._ensure_telegram_channel(quiet=quiet, reset_secret=reset_secret)
        self._ensure_admin_user(quiet=quiet)

        if not quiet:
            self.stdout.write(self.style.SUCCESS("Bootstrap complete."))
