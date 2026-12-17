



from uuid import UUID

from sqlalchemy import UnaryExpression, and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.internal.modules.links.models import Link


class LinkRepo:
    def __init__(self , session : AsyncSession):
        self._session = session

    async def create_link(self , user_id: UUID , short_code : str , original_url : str) -> Link | None:
        command = (
            insert(Link)
            .values(
                user_id=user_id,
                short_code=short_code,
                original_url=original_url
            )
            .on_conflict_do_nothing(index_elements=["short_code"])
            .returning(Link)
        )
        return (await self._session.execute(command)).scalar_one_or_none()

    async def get_link(self , user_id: UUID , link_id: UUID) -> Link | None:
        command = select(Link).where(
            Link.id == link_id,
            Link.user_id == user_id,
        )
        return (await self._session.scalars(command)).one_or_none()

    async def update_link(
            self ,
            user_id: UUID ,
            link_id: UUID ,
            values: dict[str , object],
    ) -> Link | None:
        command = (
            update(Link)
            .where(
                Link.id == link_id,
                Link.user_id == user_id,
            )
            .values(**values)
            .returning(Link)
        )
        return (await self._session.execute(command)).scalar_one_or_none()

    async def delete_link(self , user_id: UUID , link_id: UUID) -> bool:
        command = (
            delete(Link)
            .where(
                Link.id == link_id,
                Link.user_id == user_id,
            )
            .returning(Link.id)
        )
        return (await self._session.execute(command)).scalar_one_or_none() is not None

    async def get_links(
            self , user_id ,
            *,
            search: str,
            order_col : UnaryExpression,
            limit : int,
            offset : int,
            is_active : bool,
            expired : bool | None
    ) -> list[Link] :
        filters = [
            Link.user_id == user_id,
            Link.is_active == is_active,
            or_(
                Link.short_code.ilike(f"%{search}%"),
                Link.original_url.ilike(f"%{search}%"),
            ),
        ]
        if expired is not None:
            if expired:
                filters.append(and_(
                    Link.expires_at.is_not(None),
                    Link.expires_at <= func.now(),
                ))
            else:
                filters.append(or_(
                    Link.expires_at.is_(None),
                    Link.expires_at > func.now(),
                ))

        command = (
            select(Link)
            .where(*filters)
            .order_by(order_col)
            .limit(limit)
            .offset(offset)
        )

        return (await self._session.scalars(command)).all()

    async def get_link_by_short_code(self , short_code: str) -> Link | None:
        command = select(Link).where(Link.short_code == short_code)
        return (await self._session.scalars(command)).one_or_none()
