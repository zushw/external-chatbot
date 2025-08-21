from __future__ import annotations
from typing import Any, Callable, Dict, Iterable, Mapping, Optional, Sequence, Tuple, Union
from math import ceil

# Filter mapper can be:
# - str -> used as Django lookup (e.g., "created_at__gte")
# - callable(value)-> dict[str, Any] | None (return multiple lookups or None to skip)
FilterMapper = Union[str, Callable[[Any], Optional[Dict[str, Any]]]]

def build_filters(filters: Mapping[str, Any], mapping: Mapping[str, FilterMapper]) -> Dict[str, Any]:
    """Map public filter keys to Django ORM lookups."""
    out: Dict[str, Any] = {}
    for key, mapper in mapping.items():
        if key not in filters:
            continue
        val = filters[key]
        if isinstance(val, str) and not val.strip():
            continue
        if val is None:
            continue
        if isinstance(mapper, str):
            out[mapper] = val
        else:
            extra = mapper(val)
            if extra:
                out.update(extra)
    return out

def build_ordering(sort: Optional[Mapping[str, str]], allowed: Mapping[str, str], default: Sequence[str]) -> Sequence[str]:
    """Map {"field":"asc|desc"} to Django order_by list, whitelisting fields."""
    if not sort:
        return tuple(default)
    order: list[str] = []
    for public, direction in sort.items():
        field = allowed.get(public)
        if not field:
            continue
        desc = str(direction).lower() == "desc"
        order.append(f"-{field}" if desc else field)
    return tuple(order or default)

def paginate(qs, *, page: int, size: int) -> Tuple[Sequence[Any], int, int]:
    """Return (items, total_items, total_pages) from a queryset using page/size (1-based)."""
    page = max(1, int(page or 1))
    size = max(1, min(int(size or 20), 200))
    total = qs.count()
    total_pages = ceil(total / size) if total else 1
    start = (page - 1) * size
    items = qs[start:start + size]
    return items, total, total_pages

def list_query(
    base_qs,
    *,
    filters: Mapping[str, Any],
    sort: Optional[Mapping[str, str]],
    filter_map: Mapping[str, FilterMapper],
    sort_map: Mapping[str, str],
    default_sort: Sequence[str],
    only_fields: Optional[Sequence[str]] = None,
):
    """Apply filters/order/pagination-agnostic projection. Returns a queryset ready to paginate."""
    where = build_filters(filters, filter_map)
    ordering = build_ordering(sort, sort_map, default_sort)

    qs = base_qs.filter(**where) if where else base_qs
    if ordering:
        qs = qs.order_by(*ordering)
    if only_fields:
        qs = qs.only(*only_fields)
    return qs
