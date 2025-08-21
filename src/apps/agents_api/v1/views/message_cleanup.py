from __future__ import annotations
from typing import Any, cast
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from apps.infra.tasks.message_cleanup import purge_old_messages

class MessageCleanupTriggerView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        raw_days: Any = request.data.get("older_than_days") or 30
        raw_batch: Any = request.data.get("batch_size") or 1000
        try:
            days = int(raw_days)
            batch = int(raw_batch)
        except Exception:
            days, batch = 30, 1000

        # Fire-and-forget async:
        cast(Any, purge_old_messages).delay(older_than_days=days, batch_size=batch)

        return Response({"queued": True, "older_than_days": days, "batch_size": batch},
                        status=status.HTTP_202_ACCEPTED)
