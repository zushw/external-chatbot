# apps/agents_api/v1/serializers/auth.py
from __future__ import annotations
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from apps.infra import models as orm

class SignupSerializer(serializers.Serializer):
    username = serializers.CharField(
        min_length=3, max_length=150,
        validators=[UniqueValidator(queryset=orm.User.objects.all())],
    )
    name = serializers.CharField(min_length=1, max_length=150)
    password = serializers.CharField(min_length=6, max_length=128, write_only=True)

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=150)
    password = serializers.CharField(min_length=1, max_length=128, write_only=True)
