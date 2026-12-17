from fastapi import APIRouter, Cookie, Response, status

from app.internal.core.exceptions import UnauthorizedError
from app.internal.core.responses import (
    AUTH_ERROR_RESPONSES,
    CONFLICT_RESPONSES,
    FORBIDDEN_RESPONSES,
    MALFORMED_JSON_RESPONSES,
    REFRESH_COOKIE_NAME,
    ResponseModel,
    VALIDATION_ERROR_RESPONSES,
    clear_auth_cookies,
    set_auth_cookies,
)
from app.internal.core.security import generate_csrf_token
from app.internal.modules.auth.deps import AuthServiceDep, CsrfDep
from app.internal.modules.auth.v1.schemas import (
    AuthResponse,
    LoginRequest,
    RefreshResponse,
    RegisterRequest,
    UserResponse,
)
from app.shared.deps import UserDep

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=ResponseModel[AuthResponse],
    responses={
        **MALFORMED_JSON_RESPONSES,
        **CONFLICT_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def register(
    response: Response,
    payload: RegisterRequest,
    auth_service: AuthServiceDep,
) -> ResponseModel[AuthResponse]:
    result, refresh_token = await auth_service.register(
        email=payload.email,
        password=payload.password,
    )

    set_auth_cookies(
        response=response,
        refresh_token=refresh_token,
        csrf_token=generate_csrf_token(),
    )

    return ResponseModel[AuthResponse](
        message="User registered successfully",
        data=result,
    )


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[AuthResponse],
    responses={
        **MALFORMED_JSON_RESPONSES,
        **AUTH_ERROR_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def login(
    response: Response,
    payload: LoginRequest,
    auth_service: AuthServiceDep,
) -> ResponseModel[AuthResponse]:
    result, refresh_token = await auth_service.login(
        email=payload.email,
        password=payload.password,
    )

    set_auth_cookies(
        response=response,
        refresh_token=refresh_token,
        csrf_token=generate_csrf_token(),
    )

    return ResponseModel[AuthResponse](
        message="Login successful",
        data=result,
    )


@router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[RefreshResponse],
    responses={
        **AUTH_ERROR_RESPONSES,
        **CONFLICT_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def refresh(
    response: Response,
    auth_service: AuthServiceDep,
    _csrf: CsrfDep,
    refresh_token: str | None = Cookie(None, alias=REFRESH_COOKIE_NAME),
) -> ResponseModel[RefreshResponse]:
    if refresh_token is None:
        raise UnauthorizedError()

    access_token, new_refresh_token = await auth_service.refresh(
        raw_refresh_token=refresh_token,
    )

    set_auth_cookies(
        response=response,
        refresh_token=new_refresh_token,
        csrf_token=generate_csrf_token(),
    )

    return ResponseModel[RefreshResponse](
        message="Refresh token created successfully",
        data=RefreshResponse(access_token=access_token),
    )


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[UserResponse],
    responses=AUTH_ERROR_RESPONSES,
)
async def me(user: UserDep) -> ResponseModel[UserResponse]:
    return ResponseModel[UserResponse](
        message="User fetched successfully!",
        data=user,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[None],
    responses={
        **FORBIDDEN_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def logout(
    response: Response,
    auth_service: AuthServiceDep,
    _csrf: CsrfDep,
    refresh_token: str | None = Cookie(None, alias=REFRESH_COOKIE_NAME),
) -> ResponseModel[None]:
    if refresh_token:
        await auth_service.logout(refresh_token)

    clear_auth_cookies(response=response)

    return ResponseModel[None](
        message="Logged out successfully",
    )
