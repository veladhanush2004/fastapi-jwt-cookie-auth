from enum import Enum
from http import HTTPStatus
class ErrorCode(Enum):
    USERNAME_ALREADY_EXISTS = ("USR_001", HTTPStatus.CONFLICT, "username already exists")
    EMAIL_ALREADY_EXISTS = ("USR_002", HTTPStatus.CONFLICT, "email already exists")
    INVALID_CREDENTIALS = ("USR_003", HTTPStatus.UNAUTHORIZED, "invalid credentials")
    VALIDATION_ERROR = ("USR_004", HTTPStatus.BAD_REQUEST, "validation error")
    INTERNAL_SERVER_ERROR = ("USR_005", HTTPStatus.INTERNAL_SERVER_ERROR, "internal server error")
    DATABASE_ERROR = ("USR_006", HTTPStatus.INTERNAL_SERVER_ERROR, "database error")
    RATE_LIMIT_EXCEEDED = ("USR_007", HTTPStatus.TOO_MANY_REQUESTS, "too many requests, please try again later")
    USER_INACTIVE = ("AUTH_4001", HTTPStatus.FORBIDDEN, "user account is inactive")
    TOKEN_EXPIRED = ("AUTH_4002", HTTPStatus.UNAUTHORIZED, "token has expired")
    TOKEN_INVALID = ("AUTH_4003", HTTPStatus.UNAUTHORIZED, "invalid token")
    NOT_AUTHENTICATED = ("AUTH_4004", HTTPStatus.UNAUTHORIZED, "not authenticated")

    def __init__(self, code: str, http_status: HTTPStatus, message: str):
        self.code = code
        self.http_status = http_status
        self.message = message