from rest_framework import serializers
from apps.infra import models as orm

class SendMessageSerializer(serializers.Serializer):
    contact_id = serializers.IntegerField(min_value=1)
    body = serializers.CharField(
        allow_blank=False,
        trim_whitespace=True,
        max_length=4000,
    )

    def validate_body(self, value: str) -> str:
        v = value.strip()
        if not v:
            raise serializers.ValidationError("Empty message.")
        return v

class SignupSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=150)
    name = serializers.CharField(min_length=1, max_length=150)
    password = serializers.CharField(write_only=True, min_length=6, max_length=128, trim_whitespace=False)

    def validate_username(self, v: str) -> str:
        v = v.strip()
        if orm.User.objects.filter(username=v).exists():
            raise serializers.ValidationError("Username já em uso.")
        return v

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
