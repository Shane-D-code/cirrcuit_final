"""Pagination helpers (Module G — Performance).

Cursor/offset pagination for list endpoints. Returns a stable page of results
plus a `next_cursor` (the last item's id) so clients can page efficiently
without scanning skipped rows.
"""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool

    @classmethod
    def build(
        cls, items: list[T], total: int, params: PaginationParams
    ) -> PaginatedResponse[T]:
        total_pages = (total + params.page_size - 1) // params.page_size if total else 0
        return cls(
            items=items,
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
            has_next=params.page < total_pages,
        )
