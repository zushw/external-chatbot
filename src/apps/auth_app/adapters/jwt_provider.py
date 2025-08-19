# apps/auth/adapters/jwt_provider.py
import os, jwt, time

def _ttl_default() -> int:
    return int(os.getenv("AUTH_JWT_TTL_DEFAULT", "3600"))

def encode_token(*, user_id: int, username: str | None = None, ttl_seconds: int | None = None) -> str:
    now = int(time.time())
    ttl = int(ttl_seconds or _ttl_default())
    payload = {
        "sub": str(user_id),
        "username": username,
        "iat": now,
        "exp": now + ttl,
        "iss": os.getenv("AUTH_JWT_ISSUER", "hexapp"),
    }
    return jwt.encode(payload, os.getenv("AUTH_JWT_SECRET", "dev-secret"),
                      algorithm=os.getenv("AUTH_JWT_ALGORITHM", "HS256"))

def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        os.getenv("AUTH_JWT_SECRET", "dev-secret"),
        algorithms=[os.getenv("AUTH_JWT_ALGORITHM", "HS256")],
        options={"require": ["exp"], "verify_exp": True},
    )
