"""Standardized JSON error envelope for the Erands API."""

from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

_STATUS_CODE_MAP: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMIT_EXCEEDED",
    501: "NOT_IMPLEMENTED",
    503: "SERVICE_UNAVAILABLE",
}


def build_error_payload(
    *, code: str, message: str, details: Any = None
) -> dict[str, Any]:
    """Construct the canonical `{"error": ...}` response body."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        }
    }


def error_response(
    *, status_code: int, message: str, code: str | None = None, details: Any = None
) -> JSONResponse:
    resolved_code = code or _STATUS_CODE_MAP.get(status_code, "HTTP_ERROR")
    return JSONResponse(
        status_code=status_code,
        content=build_error_payload(
            code=resolved_code, message=message, details=details
        ),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers returning the standard error envelope."""

    @app.exception_handler(HTTPException)
    async def _http_exception_handler(
        _request: Request, exc: HTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and "code" in exc.detail:
            return error_response(
                status_code=exc.status_code,
                code=str(exc.detail["code"]),
                message=str(exc.detail.get("message", "Request failed.")),
                details=exc.detail.get("details"),
            )
        return error_response(
            status_code=exc.status_code,
            message=str(exc.detail),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _starlette_http_exception_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return error_response(
            status_code=exc.status_code,
            message=str(exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        sanitized_errors = [
            {
                "loc": list(err.get("loc", ())),
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            details=sanitized_errors,
        )
