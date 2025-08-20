from __future__ import annotations
import json, os
from django.db import IntegrityError, transaction
from django.http import JsonResponse, HttpRequest
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from apps.infra import models as orm
from telegram import Update  # opcional para parse

@method_decorator([csrf_exempt, require_POST], name="dispatch")
class TelegramWebhookView(View):
    """Validates secret, resolves channel by name='telegram', persists inbound message."""

    def post(self, request: HttpRequest, secret: str, *args, **kwargs):
        # 1) resolve channel by name (single Telegram channel)
        ch = orm.Channel.objects.only("id", "name", "settings").get(name__iexact="telegram")
        settings = ch.settings or {}
        # prefer DB secret; fallback to env if DB not set (useful during bootstrap)
        current = settings.get("webhook_secret") or os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
        prev = settings.get("webhook_secret_prev")

        if not current or (secret != current and secret != prev):
            return JsonResponse({"ok": False, "detail": "forbidden"}, status=403)

        # 2) parse JSON and try PTB Update (optional)
        try:
            data = json.loads(request.body.decode("utf-8"))
        except Exception:
            return JsonResponse({"ok": False, "detail": "invalid json"}, status=400)

        try:
            upd: Update = Update.de_json(data, bot=None)
            update_id = upd.update_id
            msg = upd.effective_message
            chat = upd.effective_chat
            text = (getattr(msg, "text", None) or getattr(msg, "caption", None) or "").strip() if msg else ""
            chat_id = chat.id if chat else None
        except Exception:
            update_id = data.get("update_id")
            msg = data.get("message") or data.get("edited_message") or {}
            chat = msg.get("chat") or {}
            text = (msg.get("text") or msg.get("caption") or "").strip()
            chat_id = chat.get("id")

        if update_id is None or chat_id is None or not text:
            print("Invalid update received, missing update_id/chat_id/text.")
            return JsonResponse({"ok": True})  # ignore non-text

        # 3) idempotency + persist inbound
        try:
            with transaction.atomic():
                evt = orm.WebhookEvent.objects.create(
                    channel_id=ch.pk,
                    external_event_id=str(update_id),
                    payload=data,
                    status=orm.WebhookEvent.Status.NEW,
                )
        except IntegrityError:
            print("Webhook event already exists, skipping.")
            return JsonResponse({"ok": True})

        try:
            with transaction.atomic():
                contact, _ = orm.Contact.objects.get_or_create(
                    channel_id=ch.pk,
                    external_id=str(chat_id),
                    defaults={"meta": {}},
                )
                orm.Message.objects.create(
                    contact_id=contact.pk,
                    body=text,
                    user_id=None,
                    direction=orm.Message.Direction.INBOUND,
                )
                orm.WebhookEvent.objects.filter(id=evt.pk).update(
                    status=orm.WebhookEvent.Status.PROCESSED
                )
        except Exception as e:
            orm.WebhookEvent.objects.filter(id=evt.pk).update(
                status=orm.WebhookEvent.Status.ERROR,
                error=str(e),
            )
            return JsonResponse({"ok": False}, status=500)

        print(f"Processed Telegram webhook event {evt.pk} for contact {contact.pk} with text: {text}")
        return JsonResponse({"ok": True})
