from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.internal.modules.auth.models import Session, User


class AuthRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def is_user_active(self, user_id: UUID) -> bool | None:
        command = select(User.is_active).where(User.id == user_id)
        return (await self._session.execute(command)).scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> User:
        command = select(User).where(User.email == email)
        return (await self._session.execute(command)).scalar_one()

    async def get_user_by_id(self, user_id: UUID) -> User:
        command = select(User).where(User.id == user_id)
        return (await self._session.execute(command)).scalar_one()

    async def get_session_by_hash(self, hashed_refresh_token: str) -> Session | None:
        command = select(Session).where(
            Session.session_hash == hashed_refresh_token,
        )
        return (await self._session.execute(command)).scalar_one_or_none()

    async def rotate_refresh_token(
        self,
        hashed_refresh_token: str,
        *,
        detection_window: timedelta,
    ) -> UUID | None:
        now = datetime.now(UTC)
        command = (
            update(Session)
            .where(
                Session.session_hash == hashed_refresh_token,
                Session.revoked_at.is_(None),
                Session.expires_at > now,
            )
            .values(
                revoked_at=now,
                expires_at=func.least(
                    Session.expires_at,
                    now + detection_window,
                ),
            )
            .returning(Session.user_id)
        )

        return (await self._session.execute(command)).scalar_one_or_none()

    async def revoke_session(self, hashed_refresh_token: str) -> None:
        now = datetime.now(UTC)
        command = (
            update(Session)
            .where(
                Session.session_hash == hashed_refresh_token,
                Session.revoked_at.is_(None),
                Session.expires_at > now,
            )
            .values(revoked_at=now, expires_at=now)
        )

        await self._session.execute(command)

    async def revoke_all_refresh_tokens(self, user_id: UUID) -> None:
        now = datetime.now(UTC)
        command = (
            update(Session)
            .where(
                Session.user_id == user_id,
                Session.expires_at > now,
            )
            .values(
                revoked_at=func.coalesce(Session.revoked_at, now),
                expires_at=now,
            )
        )

        await self._session.execute(command)

    async def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        is_active: bool = True,
    ) -> User:
        command = (
            insert(User)
            .values(
                email=email,
                password_hash=password_hash,
                is_active=is_active,
            )
            .returning(User)
        )

        return (await self._session.execute(command)).scalar_one()

    async def store_refresh_token(
        self,
        user_id: UUID,
        hashed_refresh_token: str,
        expire: datetime,
    ) -> None:
        command = (
            insert(Session)
            .values(
                user_id=user_id,
                session_hash=hashed_refresh_token,
                expires_at=expire,
            )
        )

        await self._session.execute(command)
