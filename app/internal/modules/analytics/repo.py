from uuid import UUID

from sqlalchemy import Row, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.internal.modules.analytics.models import ClickEvent
from app.internal.modules.links.models import Link


class ClickRepo:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create_click(
        self,
        *,
        link_id: UUID,
        referrer: str | None,
        user_agent: str | None,
    ) -> ClickEvent:
        command = (
            insert(ClickEvent)
            .values(
                link_id=link_id,
                referrer=referrer,
                user_agent=user_agent,
            )
            .returning(ClickEvent)
        )
        return (await self._session.execute(command)).scalar_one()

    async def link_owned_by_user(self, *, user_id: UUID, link_id: UUID) -> bool:
        command = select(Link.id).where(
            Link.id == link_id,
            Link.user_id == user_id,
        )
        return (await self._session.execute(command)).scalar_one_or_none() is not None

    async def get_link_stats(self, *, user_id: UUID, link_id: UUID) -> Row | None:
        command = (
            select(
                Link.id.label("link_id"),
                func.count(ClickEvent.id).label("total_clicks"),
                func.min(ClickEvent.clicked_at).label("first_clicked_at"),
                func.max(ClickEvent.clicked_at).label("last_clicked_at"),
            )
            .select_from(Link)
            .outerjoin(ClickEvent, ClickEvent.link_id == Link.id)
            .where(
                Link.id == link_id,
                Link.user_id == user_id,
            )
            .group_by(Link.id)
        )
        return (await self._session.execute(command)).one_or_none()

    async def get_link_clicks(
        self,
        *,
        link_id: UUID,
        limit: int,
        offset: int,
    ) -> list[ClickEvent]:
        command = (
            select(ClickEvent)
            .where(ClickEvent.link_id == link_id)
            .order_by(ClickEvent.clicked_at.desc(), ClickEvent.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self._session.scalars(command)).all())
