from dataclasses import dataclass
from typing import Optional, Tuple
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework import exceptions
from .jwt_provider import decode_token

@dataclass
class AgentPrincipal:
    id: int
    username: str | None = None

    @property
    def is_authenticated(self) -> bool:
        # DRF IsAuthenticated checks this
        return True

class BearerJWTAuthentication(BaseAuthentication):
    keyword = b"bearer"

    def authenticate(self, request) -> Optional[Tuple[AgentPrincipal, None]]:
        auth = get_authorization_header(request).split()
        if not auth or auth[0].lower() != self.keyword:
            return None  # If no auth header, return None to let DRF handle it
        if len(auth) == 1:
            raise exceptions.AuthenticationFailed("Missing Token.")
        token = auth[1].decode("utf-8")

        try:
            claims = decode_token(token)
        except Exception as e:
            raise exceptions.AuthenticationFailed("Invalid Token.")

        user_id = claims.get("sub") or claims.get("user_id")
        if not user_id:
            raise exceptions.AuthenticationFailed("Token without 'sub' or 'user_id' claim.")
        username = claims.get("username")
        return AgentPrincipal(id=int(user_id), username=username), None
