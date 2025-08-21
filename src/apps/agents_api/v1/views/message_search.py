from __future__ import annotations
from typing import Any, Dict, cast
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.infra import models as orm
from apps.infra.adapters.utils.paged import list_query, paginate
from apps.agents_api.v1.serializers.search import SearchRequestSerializer
from apps.infra.mappers.message import make_message_page

from core.dto.message import (
    MessageSearchQuery,
    as_payload,
)

class MessageSearchAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # 1) Validate and build typed query
        ser = SearchRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        req = MessageSearchQuery.from_validated(cast(Dict[str, Any], ser.validated_data))

        # 2) Filter/sort maps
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

        # 3) Build dicts from typed DTO (no magic strings scattered)
        filters_dict: Dict[str, Any] = {
            k: v for k, v in {
                "contact_id": req.filters.contact_id,
                "user_id": req.filters.user_id,
                "direction": req.filters.direction,
                "status": req.filters.status,
                "created_after": req.filters.created_after,
                "created_before": req.filters.created_before,
                "search": req.filters.search,
            }.items() if v is not None and v != ""
        }
        sort_dict: Dict[str, str] = {
            k: v for k, v in {
                "id": req.sort.id,
                "created_at": req.sort.created_at,
                "contact_id": req.sort.contact_id,
                "user_id": req.sort.user_id,
                "status": req.sort.status,
                "direction": req.sort.direction,
            }.items() if v is not None
        }

        # 4) Query + paginate
        base_qs = orm.Message.objects.all()
        qs = list_query(
            base_qs,
            filters=filters_dict,
            sort=sort_dict,
            filter_map=filter_map,
            sort_map=sort_map,
            default_sort=["id"],
            only_fields=only_fields,
        )
        items, total, total_pages = paginate(qs, page=req.page, size=req.size)

        # 5) Map ORM -> DTOs (infra mapper) e retornar payload
        page_dto = make_message_page(items, page=req.page, size=req.size, total=total, total_pages=total_pages)
        return Response(as_payload(page_dto))
