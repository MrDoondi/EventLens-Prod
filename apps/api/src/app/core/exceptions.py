from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class EventLensError(Exception):
    """Base application error with HTTP mapping."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "error",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(EventLensError):
    def __init__(self, message: str = "Not found", **kwargs: Any) -> None:
        super().__init__(message, code="not_found", status_code=404, **kwargs)


class UnauthorizedError(EventLensError):
    def __init__(self, message: str = "Unauthorized", **kwargs: Any) -> None:
        super().__init__(message, code="unauthorized", status_code=401, **kwargs)


class ForbiddenError(EventLensError):
    def __init__(self, message: str = "Forbidden", **kwargs: Any) -> None:
        super().__init__(message, code="forbidden", status_code=403, **kwargs)


class ConflictError(EventLensError):
    def __init__(self, message: str = "Conflict", **kwargs: Any) -> None:
        super().__init__(message, code="conflict", status_code=409, **kwargs)


class RateLimitError(EventLensError):
    def __init__(self, message: str = "Rate limit exceeded", **kwargs: Any) -> None:
        super().__init__(message, code="rate_limited", status_code=429, **kwargs)


class FaceNotDetectedError(EventLensError):
    def __init__(
        self,
        message: str = "No face was detected in the uploaded image.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, code="face_not_detected", status_code=400, **kwargs)


class GuestOtpRequiredError(EventLensError):
    def __init__(
        self,
        message: str = "Verify your phone to open this gallery.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, code="guest_otp_required", status_code=401, **kwargs)


class InvalidOtpError(EventLensError):
    def __init__(
        self,
        message: str = "That code is invalid or expired.",
        **kwargs: Any,
    ) -> None:
        super().__init__(message, code="invalid_otp", status_code=400, **kwargs)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(EventLensError)
    async def handle_eventlens_error(
        _request: Request,
        exc: EventLensError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )
