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
            raise serializers.ValidationError("Mensagem vazia.")
        return v

class MessageOutSerializer(serializers.ModelSerializer):
    """Public projection of a message."""
    class Meta:
        model = orm.Message
        fields = [
            "id", "contact_id", "user_id", "direction", "status",
            "channel_message_id", "body", "created_at",
        ]

class MessageFilterSerializer(serializers.Serializer):
    """Validates query params for message listing."""
    contact_id = serializers.IntegerField(required=False, min_value=1)
    user_id = serializers.IntegerField(required=False, min_value=1)

    # Choices derived from model enums to stay in sync with DB
    direction = serializers.ChoiceField(
        required=False,
        choices=[c.value for c in orm.Message.Direction],
    )
    status = serializers.ChoiceField(
        required=False,
        choices=[s.value for s in orm.Message.Status],
    )

    created_after = serializers.DateTimeField(required=False)
    created_before = serializers.DateTimeField(required=False)
    search = serializers.CharField(required=False, allow_blank=True, max_length=200)

    ordering = serializers.ChoiceField(
        required=False,
        choices=["-created_at", "created_at", "-id", "id"],
        default="-created_at",
    )
