from __future__ import annotations
import os
import time
import jwt

def encode_token(*, user_id: int, username: str | None = None, ttl_seconds: int | None = None) -> str:
    """Build a signed JWT with iat/exp/iss."""
    now = int(time.time())
    ttl = int(ttl_seconds or int(os.getenv("AUTH_JWT_TTL", "28800")))  # 8h default
    payload = {
        "sub": str(user_id),
        "username": username,
        "iat": now,
        "exp": now + ttl,
        "iss": os.getenv("AUTH_JWT_ISSUER", "hexapp"),
    }
    return jwt.encode(
        payload,
        os.getenv("AUTH_JWT_SECRET", "dev-secret"),
        algorithm=os.getenv("AUTH_JWT_ALGORITHM", "HS256"),
    )

def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        os.getenv("AUTH_JWT_SECRET", "dev-secret"),
        algorithms=[os.getenv("AUTH_JWT_ALGORITHM", "HS256")],
        options={"require": ["exp"], "verify_exp": True},
    )
