# src/apps/agents_api/v1/views/auth_signup.py
from typing import cast
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status

from apps.agents_api.v1.serializers.auth import SignupSerializer, LoginSerializer
from apps.agents_api.v1.types.auth import SignupIn, TokenOut, LoginIn
from apps.agents_api.v1.services.auth import create_user, build_token_response, authenticate_user

class SignupAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = SignupSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = cast(SignupIn, ser.validated_data)

        user = create_user(
            username=data["username"],
            name=data["name"],
            password=data["password"],
        )
        payload: TokenOut = build_token_response(user)
        return Response(payload, status=status.HTTP_201_CREATED)
    
class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = cast(LoginIn, ser.validated_data)

        user = authenticate_user(username=data["username"], password=data["password"])
        if not user:
            return Response({"detail": "Credenciais inválidas."}, status=status.HTTP_400_BAD_REQUEST)

        payload: TokenOut = build_token_response(user)
        return Response(payload, status=status.HTTP_200_OK)
