# src/apps/agents_api/v1/services/auth_service.py
from typing import Optional
from django.contrib.auth.hashers import make_password, check_password
from apps.infra import models as orm
from apps.auth_app.adapters.jwt_provider import encode_token
from apps.agents_api.v1.types.auth import UserOut, TokenOut

def create_user(*, username: str, name: str, password: str) -> orm.User:
    return orm.User.objects.create(
        username=username.strip(),
        name=name.strip(),
        password=make_password(password),
        active=True,
    )

def authenticate_user(*, username: str, password: str) -> Optional[orm.User]:
    try:
        user = orm.User.objects.get(username=username.strip())
    except orm.User.DoesNotExist:
        return None
    if not user.active:
        return None
    if not check_password(password, user.password):
        return None
    return user

def build_token_response(user: orm.User) -> TokenOut:
    token = encode_token(user_id=user.pk, username=user.username)
    user_out: UserOut = {
        "id": int(user.pk),
        "uuid": str(user.uuid),
        "username": user.username,
        "name": user.name,
    }
    return {
        "access_token": token,
        "token_type": "Bearer",
        "user": user_out,
    }
