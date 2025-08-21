from __future__ import annotations
from datetime import datetime, timezone
from typing import Optional

from django.contrib.auth.hashers import make_password, check_password
from django.db import IntegrityError

from apps.infra import models as orm
from apps.auth_app.adapters.jwt_provider import encode_token
from apps.infra.mappers.auth import TokenOut

ACCESS_TOKEN_TTL_SECONDS = 60 * 60 * 8  # 8h

def create_user(*, username: str, name: str, password: str) -> orm.User:
    """
    Create user with hashed password. Raises IntegrityError on duplicate username.
    """
    try:
        return orm.User.objects.create(
            username=username,
            name=name,
            password=make_password(password),
            active=True,
        )
    except IntegrityError:
        raise

def authenticate_user(*, username: str, password: str) -> Optional[orm.User]:
    """
    Return user if username/password are valid and user is active; else None.
    """
    try:
        user = orm.User.objects.get(username=username)
    except orm.User.DoesNotExist:
        return None
    if not user.active:
        return None
    if not check_password(password, user.password):
        return None
    return user

def build_token_response(user: orm.User) -> TokenOut:
    token = encode_token(
        user_id=int(user.pk),
        username=user.username,
        ttl_seconds=ACCESS_TOKEN_TTL_SECONDS,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_TTL_SECONDS,
    }
