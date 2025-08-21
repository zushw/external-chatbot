from dataclasses import asdict
from typing import TypedDict, cast
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from apps.auth_app.adapters.token_auth import AgentPrincipal
from apps.agents_api.v1.serializers.message import SendMessageSerializer

from core.domain.usecases.send_agent_message import (
    OutboundMessageDTO,
    handle as send_handle,
    SendAgentMessageError,
)

from apps.infra import dependencies
from core.dto.message import SendMessageResponse


class _SendMsgData(TypedDict):
    contact_id: int
    body: str


class SendAgentMessageAPIView(APIView):
    """
    Receive a message from the agent and queue it for sending to the channel.
    Requires Bearer JWT. Returns 202 with { message_id, status="queued" }.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = SendMessageSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = cast(_SendMsgData, ser.validated_data)

        # request.user come from the JWT auth middleware
        principal: AgentPrincipal = request.user

        try:
            message_id = send_handle(
                OutboundMessageDTO(
                    contact_id=data["contact_id"],
                    text=data["body"],
                    user_id=principal.id,
                ),
                uow=dependencies.uow(),
            )
        except SendAgentMessageError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(asdict(SendMessageResponse(message_id=message_id)), status=status.HTTP_202_ACCEPTED)

