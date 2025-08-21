from __future__ import annotations

from typing import Any, Dict, cast, TypedDict
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.response import Response as DRFResponse
from django.contrib.auth.hashers import check_password

from apps.infra import models as orm
from apps.auth_app.adapters.jwt_provider import decode_token
from apps.infra.mappers.auth import SignupIn, LoginIn, TokenOut

def body(resp: DRFResponse) -> Dict[str, Any]:
    """Extract JSON dict from DRF Response."""
    return cast(Dict[str, Any], resp.data)

@override_settings(ROOT_URLCONF="config.urls")
class AuthFlowTests(TestCase):
    """Covers /v1/auth/signup and /v1/auth/login."""

    def setUp(self) -> None:
        self.client = APIClient()
        self.username_ok = "user001"
        self.password_ok = "secret123"
        self.name_ok = "User One"

    def test_signup_creates_user_and_hashes_password(self):
        payload: SignupIn = {
            "username": self.username_ok,
            "name": self.name_ok,
            "password": self.password_ok,
        }
        resp = cast(DRFResponse, self.client.post("/v1/auth/signup", payload, format="json"))
        self.assertIn(resp.status_code, (200, 201), resp.data)

        user = orm.User.objects.get(username=self.username_ok)
        self.assertNotEqual(user.password, self.password_ok)
        self.assertTrue(check_password(self.password_ok, user.password))
        self.assertTrue(user.active)

        # Response should include token payload
        tok = cast(TokenOut, body(resp))
        self.assertIn("access_token", tok)
        self.assertEqual(tok["token_type"], "bearer")
        self.assertTrue(tok["expires_in"] > 0)

    def test_signup_duplicate_username_fails(self):
        orm.User.objects.create(username=self.username_ok, name="X", password="hash")
        payload: SignupIn = {"username": self.username_ok, "name": self.name_ok, "password": self.password_ok}

        resp = cast(DRFResponse, self.client.post("/v1/auth/signup", payload, format="json"))
        self.assertIn(resp.status_code, (400, 409))

    def test_login_success_returns_jwt_and_decodes(self):
        # create first
        self.client.post("/v1/auth/signup",
                         {"username": self.username_ok, "name": self.name_ok, "password": self.password_ok},
                         format="json")
        user = orm.User.objects.get(username=self.username_ok)

        payload: LoginIn = {"username": self.username_ok, "password": self.password_ok}
        resp = cast(DRFResponse, self.client.post("/v1/auth/login", payload, format="json"))
        self.assertEqual(resp.status_code, 200)
        tok = cast(TokenOut, body(resp))
        token = tok["access_token"]
        claims = decode_token(token)
        self.assertEqual(claims.get("sub"), str(user.pk))
        self.assertIn("exp", claims)

    def test_login_wrong_password_fails(self):
        self.client.post("/v1/auth/signup",
                         {"username": self.username_ok, "name": self.name_ok, "password": self.password_ok},
                         format="json")
        bad: LoginIn = {"username": self.username_ok, "password": "WRONG"}
        resp = cast(DRFResponse, self.client.post("/v1/auth/login", bad, format="json"))
        self.assertIn(resp.status_code, (400, 401))
