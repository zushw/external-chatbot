from rest_framework import serializers

class ChannelTokenUpdateSerializer(serializers.Serializer):
    bot_token = serializers.CharField(allow_blank=False, trim_whitespace=True, max_length=200)
