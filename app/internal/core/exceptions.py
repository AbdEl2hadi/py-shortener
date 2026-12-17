from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.logger import logger
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as _StarletteHTTPException

from app.internal.core.responses import error_response


# base exception :
class AppError(Exception):
    def __init__(
        self ,
        message  = "Something went wrong",
        *,
        status_code = status.HTTP_400_BAD_REQUEST,
        data=None
    ):
        self.message = message
        self.status_code = status_code
        self.data = data
        super().__init__(message)

# the exceptions :
class BadRequestError(AppError):
    def __init__(self,* , data = None) -> None:
        super().__init__(message="Bad request", status_code=status.HTTP_400_BAD_REQUEST, data=data)

class UnauthorizedError(AppError):
    def __init__(self, *, data = None) -> None:
        super().__init__(message="Unauthorized", status_code=status.HTTP_401_UNAUTHORIZED, data=data)


class ForbiddenError(AppError):
    def __init__(self, *, data = None) -> None:
        super().__init__(message="Forbidden", status_code=status.HTTP_403_FORBIDDEN, data=data)


class NotFoundError(AppError):
    def __init__(self, *, data = None) -> None:
        super().__init__(message="Resource not found", status_code=status.HTTP_404_NOT_FOUND, data=data)


class ConflictError(AppError):
    def __init__(self, *, message="Resource conflict" ,data = None) -> None:
        super().__init__(message=message, status_code=status.HTTP_409_CONFLICT, data=data)

#class ServerError(AppError):
#   def __init__(self, *, data = None) -> None:
#           super().__init__(message="Resource conflict", status_code=status.HTTP_409_CONFLICT, data=data)


# add the exception to app exception handler (so when do raise it automaticly call one of these functions)

def register_exception_handlers(app: FastAPI) -> None:


    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return error_response(
            status_code=exc.status_code,
            message=exc.message,
            data=exc.data,
        )


    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        raw_errors = exc.errors()
        errors = [
            {
                "field": ".".join(str(part) for part in err["loc"]),
                "reason": err["msg"],
            }
            for err in raw_errors
        ]
        is_malformed = any(err.get("type") == "json_invalid" for err in raw_errors)
        return error_response(
            status_code=status.HTTP_400_BAD_REQUEST if is_malformed else status.HTTP_422_UNPROCESSABLE_ENTITY,
            message="Validation failed",
            data=errors,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None) or "-"
        logger.exception(
            "request_id=%s unhandled error: %s",
            request_id,
            exc,
        )
        return error_response(
            status_code=500,
            message="Internal server error",
            data=None,
        )

    @app.exception_handler(_StarletteHTTPException)
    async def http_exception_handler(
        _request: Request, exc: _StarletteHTTPException
    ) -> JSONResponse:
        return error_response(
            status_code=exc.status_code,
            message=str(exc.detail),
        )
