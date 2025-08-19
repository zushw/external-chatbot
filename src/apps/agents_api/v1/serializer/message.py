from rest_framework import serializers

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
