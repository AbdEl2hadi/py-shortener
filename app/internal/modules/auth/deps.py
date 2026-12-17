from typing import Annotated

from fastapi import Cookie, Depends, Header

from app.internal.core.exceptions import (
    ForbiddenError,
)
from app.internal.core.responses import CSRF_COOKIE_NAME
from app.internal.core.security import csrf_tokens_match
from app.internal.modules.auth.repo import AuthRepo
from app.internal.modules.auth.service import AuthService
from app.shared.deps import DB


def get_auth_repo(session: DB) -> AuthRepo:
    return AuthRepo(session)

def get_auth_service(auth_repo : Annotated[AuthRepo , Depends(get_auth_repo)]) -> AuthService:
    return AuthService(auth_repo)

AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def verify_csrf(
    csrf_cookie: Annotated[str | None, Cookie(alias=CSRF_COOKIE_NAME)] = None,
    csrf_header: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> None:
    if not csrf_tokens_match(
        cookie_token=csrf_cookie,
        header_token=csrf_header,
    ):
        raise ForbiddenError(data={"reason": "csrf_validation_failed"})


CsrfDep = Annotated[None, Depends(verify_csrf)]
