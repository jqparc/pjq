import logging
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int,
        details: Any = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        self.headers = headers


def error_response(
    request: Request,
    *,
    code: str,
    message: str,
    status_code: int,
    details: Any = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = get_request_id(request)
    response = JSONResponse(
        status_code=status_code,
        content={
            "code": code,
            "message": message,
            "details": details,
            "requestId": request_id,
        },
        headers=headers,
    )
    response.headers.setdefault("X-Request-ID", request_id)
    return response


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(
        request,
        code=exc.code,
        message=exc.message,
        status_code=exc.status_code,
        details=exc.details,
        headers=exc.headers,
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    if isinstance(exc.detail, dict):
        code = exc.detail.get("code", f"http.{exc.status_code}")
        message = exc.detail.get("message", "Request could not be processed.")
        details = exc.detail.get("details")
    else:
        code = f"http.{exc.status_code}"
        message = str(exc.detail)
        details = None

    return error_response(
        request,
        code=code,
        message=message,
        status_code=exc.status_code,
        details=details,
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    details = [
        {
            "loc": error.get("loc"),
            "msg": error.get("msg"),
            "type": error.get("type"),
        }
        for error in exc.errors()
    ]
    return error_response(
        request,
        code="validation.failed",
        message="Please check the submitted values.",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details=details,
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.error(
        "Unhandled request error: %s %s request_id=%s",
        request.method,
        request.url.path,
        get_request_id(request),
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return error_response(
        request,
        code="internal.server_error",
        message="Request could not be processed.",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def get_request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        return request_id

    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    request.state.request_id = request_id
    return request_id
