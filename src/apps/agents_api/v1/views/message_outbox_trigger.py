from __future__ import annotations
from typing import Any

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from apps.infra import dependencies
from apps.infra.adapters.brokers.outbox_dispatcher import process_batch
from core.dto.outbox import ProcessOutboxResponse, as_payload


class MessageOutboxTriggerView(APIView):
    permission_classes = [IsAuthenticated]

    def _run(self, request) -> Response:
        raw: Any = request.query_params.get("limit") or request.data.get("limit") or 100
        try:
            limit = int(raw)
        except Exception:
            limit = 100

        n = process_batch(
            limit=limit,
            uow_factory=dependencies.uow,
            client_provider=dependencies.channel_client_provider,
        )
        return Response(as_payload(ProcessOutboxResponse(processed=n)), status=status.HTTP_200_OK)

    # Allow both POST and PATCH for convenience
    def post(self, request):
        return self._run(request)

    def patch(self, request):
        return self._run(request)
