from __future__ import annotations
from typing import cast
from typing import Any, Dict, TypedDict
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from apps.infra import models as orm
from apps.agents_api.v1.serializers.channel import ChannelTokenUpdateSerializer

class _TokenPayload(TypedDict):
    bot_token: str

class ChannelTokenUpdateAPIView(APIView):
    """PATCH channel bot_token stored under Channel.settings['bot_token']."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, channel_id: int):
        ser = ChannelTokenUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        
        data = cast(_TokenPayload, ser.validated_data)
        new_token = data["bot_token"]
        
        with transaction.atomic():
            ch = orm.Channel.objects.select_for_update().only("id", "name", "settings").get(id=channel_id)
            settings: Dict[str, Any] = (ch.settings or {}).copy()
            settings["bot_token"] = new_token
            orm.Channel.objects.filter(id=channel_id).update(settings=settings)

        return Response({"id": channel_id, "name": ch.name, "updated": True}, status=status.HTTP_200_OK)
