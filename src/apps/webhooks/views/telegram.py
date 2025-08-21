from __future__ import annotations
import json
from typing import Any, Dict, cast
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views import View

from apps.infra import models as orm
from apps.infra import dependencies
from apps.infra.mappers.telegram import TelegramUpdate, to_inbound_text
from core.domain.usecases.inbound_message import handle as ingest_handle, IngestInboundError

@method_decorator([csrf_exempt, require_POST], name="dispatch")
class TelegramWebhookView(View):
    http_method_names = ["post"]

    def post(self, request: HttpRequest, secret: str, *args, **kwargs) -> HttpResponse:
        # Parse JSON
        try:
            body: Dict[str, Any] = json.loads(request.body.decode("utf-8"))
        except Exception:
            return JsonResponse({"detail": "invalid json"}, status=400)

        # Resolve channel + secret
        ch = orm.Channel.objects.filter(name__iexact="telegram").only("id", "settings").first()
        if not ch:
            return JsonResponse({"detail": "channel not configured"}, status=400)

        stored_secret = (ch.settings or {}).get("webhook_secret")
        if not stored_secret or stored_secret != secret:
            return JsonResponse({"detail": "forbidden"}, status=403)

        # Normalize provider payload to core DTO
        inbound = to_inbound_text(cast(TelegramUpdate, body), channel_id=int(ch.pk))
        if inbound is None:
            # Non-text or malformed; ack and ignore (idempotent behavior)
            return JsonResponse({"ok": True}, status=200)

        # Use case (core)
        try:
            ingest_handle(inbound, uow=dependencies.uow())
        except IngestInboundError as e:
            return JsonResponse({"detail": str(e)}, status=400)

        return JsonResponse({"ok": True}, status=200)
