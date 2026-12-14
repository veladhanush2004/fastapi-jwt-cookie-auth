import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from src.utils.custom_exception import AppException
from src.utils.error_codes import ErrorCode

logger = logging.getLogger(__name__)


def _error_response(
    error_code: ErrorCode,
    message: str | None = None,
    details=None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = {
        "success": False,
        "error_code": error_code.code,
        "message": message or error_code.message,
    }
    if details:
        body["details"] = details
    return JSONResponse(
        status_code=error_code.http_status.value,
        content=body,
        headers=headers,
    )


def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    logger.warning("%s | %s %s", exc.error_code.code, request.method, request.url.path)
    return _error_response(exc.error_code, exc.message, exc.details)


def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        {"field": ".".join(str(part) for part in err["loc"] if part != "body"), "issue": err["msg"]}
        for err in exc.errors()
    ]
    return _error_response(ErrorCode.VALIDATION_ERROR, details=details)


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    logger.warning("rate limit hit | %s %s", request.method, request.url.path)

    headers = None
    try:
        # Length of the limit window in seconds (an upper bound for Retry-After)
        headers = {"Retry-After": str(int(exc.limit.limit.get_expiry()))}
    except Exception:
        pass

    return _error_response(ErrorCode.RATE_LIMIT_EXCEEDED, headers=headers)


def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # Covers DB failures outside the router body, e.g. inside get_db.
    logger.exception("database error on %s %s", request.method, request.url.path)
    return _error_response(ErrorCode.DATABASE_ERROR)


def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return _error_response(ErrorCode.INTERNAL_SERVER_ERROR)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)