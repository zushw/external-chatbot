# apps/agents_api/v1/views/message_search_post.py
from typing import Any, Dict, TypedDict, cast
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.infra import models as orm
from apps.infra.adapters.utils.paged import list_query, paginate
from apps.agents_api.v1.serializers.search import SearchRequestSerializer
from apps.agents_api.v1.serializers.message import MessageOutSerializer

class _SearchPayload(TypedDict, total=False):
    page: int
    size: int
    sort: Dict[str, str]
    filters: Dict[str, Any]

class MessageSearchAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = SearchRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        payload = cast(_SearchPayload, ser.validated_data)

        page = int(payload.get("page", 1))
        size = int(payload.get("size", 10))
        sort: Dict[str, str] = payload.get("sort", {}) or {}
        filters: Dict[str, Any] = payload.get("filters", {}) or {}

        filter_map = {
            "contact_id": "contact_id",
            "user_id": "user_id",
            "direction": "direction",
            "status": "status",
            "created_after": "created_at__gte",
            "created_before": "created_at__lte",
            "search": lambda s: {"body__icontains": str(s).strip()} if str(s).strip() else None,
        }
        sort_map = {
            "id": "id",
            "created_at": "created_at",
            "contact_id": "contact_id",
            "user_id": "user_id",
            "status": "status",
            "direction": "direction",
        }
        only_fields = ["id","contact_id","user_id","direction","status","channel_message_id","body","created_at"]

        base_qs = orm.Message.objects.all()
        qs = list_query(
            base_qs,
            filters=filters,
            sort=sort,
            filter_map=filter_map,
            sort_map=sort_map,
            default_sort=["id"],
            only_fields=only_fields,
        )

        items, total, total_pages = paginate(qs, page=page, size=size)
        data = MessageOutSerializer(items, many=True).data

        return Response({
            "data": data,
            "pagination": {
                "page": page,
                "size": size,
                "total_pages": total_pages,
                "total_items": total,
            }
        })
