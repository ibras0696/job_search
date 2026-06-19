"""Unified API response envelope `ApiResponse[T]` (CONVENTIONS §3).

All HTTP handlers return this shape: ``{ok, data, error, meta}``.
"""

from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ErrorInfo(BaseModel):
    """Machine-readable error detail carried in a failed response."""

    code: str
    message: str


class ApiResponse[T](BaseModel):
    """Standard response envelope returned by every endpoint."""

    ok: bool = True
    data: T | None = None
    error: ErrorInfo | None = None
    meta: dict | None = None

    @classmethod
    def success(cls, data: T | None = None, meta: dict | None = None) -> ApiResponse[T]:
        """Build a successful envelope."""
        return cls(ok=True, data=data, error=None, meta=meta)

    @classmethod
    def failure(cls, code: str, message: str, meta: dict | None = None) -> ApiResponse[T]:
        """Build a failed envelope."""
        return cls(ok=False, data=None, error=ErrorInfo(code=code, message=message), meta=meta)
