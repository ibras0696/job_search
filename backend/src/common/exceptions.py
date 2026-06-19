"""Typed domain exceptions + FastAPI handlers (CONVENTIONS §3).

Services raise these; routers never raise bare ``HTTPException``. Handlers map
each exception to its HTTP status and the ``ApiResponse`` failure envelope.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.common.schemas import ApiResponse

if TYPE_CHECKING:
    from fastapi import FastAPI, Request


class AppError(Exception):
    """Base class for all domain errors. Carries an HTTP status + stable code."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str | None = None, *, code: str | None = None) -> None:
        self.message = message or self.__class__.__name__
        if code is not None:
            self.code = code
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"


class PaymentRequiredError(AppError):
    status_code = 402
    code = "payment_required"


def _envelope(code: str, message: str) -> ApiResponse[None]:
    return ApiResponse[None].failure(code=code, message=message)


async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=_envelope(exc.code, exc.message).model_dump(),
    )


async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=ApiResponse[None]
        .failure(code="validation_error", message="Request validation failed", meta={"errors": exc.errors()})
        .model_dump(),
    )


async def _unhandled_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=_envelope("internal_error", str(exc) or "Internal server error").model_dump(),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Wire all error handlers onto the FastAPI app."""
    app.add_exception_handler(AppError, _app_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unhandled_handler)
