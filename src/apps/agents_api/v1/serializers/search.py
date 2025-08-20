from rest_framework import serializers

class SearchRequestSerializer(serializers.Serializer):
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    size = serializers.IntegerField(required=False, min_value=1, max_value=100, default=10)
    sort = serializers.DictField(
        required=False,
        child=serializers.ChoiceField(choices=["asc", "desc"]),
    )

    filters = serializers.DictField(required=False)

