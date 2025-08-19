from typing import TypedDict

class SignupIn(TypedDict):
    username: str
    name: str
    password: str

class LoginIn(TypedDict):
    username: str
    password: str

class UserOut(TypedDict):
    id: int
    uuid: str
    username: str
    name: str

class TokenOut(TypedDict):
    access_token: str
    token_type: str
    user: UserOut
