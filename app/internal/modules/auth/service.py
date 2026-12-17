



from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError, NoResultFound

from app.internal.core.config import settings
from app.internal.core.exceptions import (
    ConflictError,
    ForbiddenError,
    UnauthorizedError,
)
from app.internal.core.security import hash_password, verify_password
from app.internal.modules.auth.models import User
from app.internal.modules.auth.repo import AuthRepo
from app.internal.modules.auth.v1.schemas import AuthResponse, UserResponse
from app.shared.token import generate_jwt, generate_refresh_token, hash_refresh_token


class AuthService:
    def __init__(self , repo : AuthRepo):
        self._auth_repo = repo

    async def register(self, *, email : str , password : str) -> tuple[AuthResponse,str] :
        hashed_password = hash_password(password)
        raw_refresh_token , hashed_refresh_token , expire = generate_refresh_token()
        try :
            async with self._auth_repo._session.begin():
                user = await self._auth_repo.create_user(
                    email=email,
                    password_hash=hashed_password,
                )
                await self._auth_repo.store_refresh_token(user.id , hashed_refresh_token , expire)
                access_token = generate_jwt(subject=str(user.id))

        except IntegrityError:
            raise ConflictError(message="email already registered")



        return AuthResponse(
            user=UserResponse(
                id=user.id,
                email=user.email,
                is_active=user.is_active,
                created_at=user.created_at,
            ),
            access_token=access_token
        ) , raw_refresh_token




    async def login( self, * , email: str , password : str) ->tuple[AuthResponse , str]:
        raw_refresh_token , hashed_refresh_token , expire = generate_refresh_token()
        try :
            async with self._auth_repo._session.begin():
                user = await self._auth_repo.get_user_by_email(email)
                if not (verify_password(password , user.password_hash)):
                    raise UnauthorizedError()
                if not user.is_active :
                    raise ForbiddenError()
                await self._auth_repo.store_refresh_token(user.id , hashed_refresh_token , expire)
                access_token = generate_jwt(subject=str(user.id))
        except NoResultFound:
            raise UnauthorizedError()


        return AuthResponse(
            user=UserResponse(
                id=user.id,
                email=user.email,
                is_active=user.is_active,
                created_at=user.created_at,
            ),
            access_token=access_token
        ) , raw_refresh_token



    async def refresh(self,* , raw_refresh_token:str) -> tuple[str , str]:
        hashed_refresh_token = hash_refresh_token(raw_refresh_token)
        raw_refresh_token_new , new_hashed_refresh_token , expire = generate_refresh_token()

        user_id = None
        user_exists = True
        access_token: str | None = None

        async with self._auth_repo._session.begin():
            user_id = await self._auth_repo.rotate_refresh_token(
                hashed_refresh_token,
                detection_window=timedelta(
                    minutes=settings.REFRESH_DETECTION_MINUTES,
                ),
            )

            if user_id is not None:
                try:
                    user : User = await self._auth_repo.get_user_by_id(user_id)
                except NoResultFound:
                    user_exists = False
                else:
                    if user.is_active:
                        await self._auth_repo.store_refresh_token(
                            user_id, new_hashed_refresh_token, expire
                        )
                        access_token = generate_jwt(subject=str(user_id))
                    else:
                        await self._auth_repo.revoke_all_refresh_tokens(user_id)

        if user_id is None:
            await self._handle_refresh_reuse(hashed_refresh_token)
            raise UnauthorizedError()

        if not user_exists:
            raise UnauthorizedError()

        if access_token is None:
            raise ForbiddenError()

        return access_token , raw_refresh_token_new

    async def _handle_refresh_reuse(self, hashed_refresh_token: str) -> None:
        async with self._auth_repo._session.begin():
            session = await self._auth_repo.get_session_by_hash(hashed_refresh_token)
            if session is None:
                return

            now = datetime.now(UTC)
            if session.expires_at <= now:
                return
            if session.revoked_at is None:
                return
            if now - session.revoked_at <= timedelta(
                seconds=settings.REFRESH_GRACE_SECONDS,
            ):
                raise ConflictError(
                    message="Refresh already in progress, retry",
                    data={"reason": "refresh_retry"},
                )

            await self._auth_repo.revoke_all_refresh_tokens(session.user_id)
        

    async def logout(self ,refresh_token : str) ->None:
        hashed_refresh_token = hash_refresh_token(refresh_token)
        async with self._auth_repo._session.begin():
            await self._auth_repo.revoke_session(hashed_refresh_token)
