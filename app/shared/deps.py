from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from app.internal.core.db import get_db
from app.internal.core.exceptions import (
    ForbiddenError,
    UnauthorizedError,
)
from app.internal.modules.auth.repo import AuthRepo
from app.internal.modules.auth.v1.schemas import UserResponse
from app.shared.token import decode_jwt

"""
TYPE = Annotated[returnTYPE , Depends(func)]
"""


DB = Annotated[AsyncSession , Depends(get_db)]

"""
- tell the return of depends(get_db) -> AsyncSession
- Depends(func) , let func run before the requestfunc
- give return value to db
"""

CredDep = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]

# user id
async def get_current_user_id(
    credentials: CredDep,
    session : DB
) -> UUID:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(
            data={"reason": "missing_or_invalid_token"}
        )

    try:
        payload = decode_jwt(credentials.credentials)
    except InvalidTokenError:
        raise UnauthorizedError(
            data={"reason": "invalid_or_expired_token"}
        )

    subject = payload.get("sub")

    if not subject:
        raise UnauthorizedError(data={"reason": "missing_subject"})

    try:
        user_id = UUID(str(subject))
    except ValueError:
        raise UnauthorizedError(data={"reason": "invalid_subject"})

    auth_repo = AuthRepo(session)

    async with auth_repo._session.begin():
        active = await auth_repo.is_user_active(user_id)
    if active is None:
        raise UnauthorizedError(data={"reason": "user_not_found"})
    if not active:
        raise ForbiddenError(data={"reason": "inactive_account"})
    return user_id

UserIdDep = Annotated[UUID, Depends(get_current_user_id)]

# user


async def get_current_user(
    credentials: CredDep,
    session: DB,
) -> UserResponse:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(data={"reason": "missing_or_invalid_token"})

    try:
        payload = decode_jwt(credentials.credentials)
    except InvalidTokenError:
        raise UnauthorizedError(data={"reason": "invalid_or_expired_token"})


    subject = payload.get("sub")
    if not subject:
        raise UnauthorizedError(data={"reason": "missing_subject"})

    try:
        user_id = UUID(str(subject))
    except ValueError:
        raise UnauthorizedError(data={"reason": "invalid_subject"})

    repo = AuthRepo(session)
    try :
        async with repo._session.begin():
            user = await repo.get_user_by_id(user_id)
    except NoResultFound:
        raise UnauthorizedError(data={"reason": "user_not_found"})

    if not user.is_active:
        raise ForbiddenError(data={"reason": "inactive_account"})

    return UserResponse(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        created_at=user.created_at,
    )

UserDep =Annotated[UserResponse , Depends(get_current_user)]
