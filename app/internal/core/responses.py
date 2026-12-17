from typing import Any

from fastapi import Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.internal.core.config import settings

REFRESH_COOKIE_NAME = "refresh_token"
CSRF_COOKIE_NAME = "csrf_token"

_REFRESH_MAX_AGE = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


class ResponseModel[T](BaseModel):
    success: bool = True
    message: str
    data: T | None = None

class ValidationErrorItem(BaseModel):
    field: str
    reason: str


class ErrorResponse(ResponseModel[Any]):
    success: bool = False


class ValidationErrorResponse(ResponseModel[list[ValidationErrorItem]]):
    success: bool = False


UNAUTHORIZED_RESPONSES: dict[int, dict[str, Any]] = {
    401: {
        "model": ErrorResponse,
        "description": "Authentication required or credentials are invalid",
    },
}

FORBIDDEN_RESPONSES: dict[int, dict[str, Any]] = {
    403: {
        "model": ErrorResponse,
        "description": "Forbidden",
    },
}

AUTH_ERROR_RESPONSES: dict[int, dict[str, Any]] = {
    **UNAUTHORIZED_RESPONSES,
    **FORBIDDEN_RESPONSES,
}

NOT_FOUND_RESPONSES: dict[int, dict[str, Any]] = {
    404: {
        "model": ErrorResponse,
        "description": "Resource not found",
    },
}

CONFLICT_RESPONSES: dict[int, dict[str, Any]] = {
    409: {
        "model": ErrorResponse,
        "description": "Resource conflict",
    },
}

VALIDATION_ERROR_RESPONSES: dict[int, dict[str, Any]] = {
    422: {
        "model": ValidationErrorResponse,
        "description": "Request validation failed",
    },
}

MALFORMED_JSON_RESPONSES: dict[int, dict[str, Any]] = {
    400: {
        "model": ValidationErrorResponse,
        "description": "Malformed JSON request body",
    },
}


def error_response(
    *,
    status_code: int,
    message: str,
    data: Any = None,
) -> JSONResponse:
    payload = ResponseModel[Any](
        success=False,
        message=message,
        data=data,
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(mode="json"),
    )


def _secure_cookies() -> bool:
    return settings.ENV == "PROD" or settings.COOKIE_SAMESITE == "none"


def set_cookie(
    *,
    response: Response,
    token_name: str,
    token: str,
    httponly: bool = True,
) -> None:
    response.set_cookie(
        key=token_name,
        value=token,
        httponly=httponly,
        secure=_secure_cookies(),
        max_age=_REFRESH_MAX_AGE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        path="/",
    )


def delete_cookie(
    *,
    response: Response,
    token_name: str,
    httponly: bool = True,
) -> None:
    response.delete_cookie(
        key=token_name,
        httponly=httponly,
        secure=_secure_cookies(),
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        path="/",
    )


def set_auth_cookies(
    *,
    response: Response,
    refresh_token: str,
    csrf_token: str,
) -> None:
    set_cookie(
        response=response,
        token_name=REFRESH_COOKIE_NAME,
        token=refresh_token,
    )
    set_cookie(
        response=response,
        token_name=CSRF_COOKIE_NAME,
        token=csrf_token,
        httponly=False,
    )


def clear_auth_cookies(*, response: Response) -> None:
    delete_cookie(
        response=response,
        token_name=REFRESH_COOKIE_NAME,
    )
    delete_cookie(
        response=response,
        token_name=CSRF_COOKIE_NAME,
        httponly=False,
    )
