# apps/infra/mappers/auth.py
from __future__ import annotations
from typing import TypedDict, Literal

class SignupIn(TypedDict):
    username: str
    name: str
    password: str

class LoginIn(TypedDict):
    username: str
    password: str

class TokenOut(TypedDict):
    access_token: str
    token_type: Literal["bearer"]
    expires_in: int
