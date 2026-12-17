from uuid import UUID

from app.internal.core.exceptions import NotFoundError
from app.internal.modules.analytics.models import ClickEvent
from app.internal.modules.analytics.repo import ClickRepo
from app.internal.modules.analytics.v1.schemas import (
    ClickEventResponse,
    GetLinkClicksRequest,
    LinkAnalyticsResponse,
)


class AnalyticsService:
    def __init__(self, repo: ClickRepo):
        self._click_repo = repo

    @staticmethod
    def _to_click_response(event: ClickEvent) -> ClickEventResponse:
        return ClickEventResponse(
            click_id=event.id,
            link_id=event.link_id,
            clicked_at=event.clicked_at,
            referrer=event.referrer,
            user_agent=event.user_agent,
        )

    async def record_click(
        self,
        link_id: UUID,
        *,
        referrer: str | None = None,
        user_agent: str | None = None,
    ) -> ClickEventResponse:
        async with self._click_repo._session.begin():
            event = await self._click_repo.create_click(
                link_id=link_id,
                referrer=referrer,
                user_agent=user_agent,
            )
        return self._to_click_response(event)

    async def get_link_analytics(
        self,
        user_id: UUID,
        link_id: UUID,
    ) -> LinkAnalyticsResponse:
        async with self._click_repo._session.begin():
            row = await self._click_repo.get_link_stats(
                user_id=user_id,
                link_id=link_id,
            )

        if row is None:
            raise NotFoundError(data={"reason": "link_not_found"})

        return LinkAnalyticsResponse(
            link_id=row.link_id,
            total_clicks=row.total_clicks,
            first_clicked_at=row.first_clicked_at,
            last_clicked_at=row.last_clicked_at,
        )

    async def get_link_clicks(
        self,
        user_id: UUID,
        link_id: UUID,
        *,
        query_params: GetLinkClicksRequest,
    ) -> list[ClickEventResponse]:
        offset = (query_params.page - 1) * query_params.limit

        async with self._click_repo._session.begin():
            owned = await self._click_repo.link_owned_by_user(
                user_id=user_id,
                link_id=link_id,
            )
            if not owned:
                raise NotFoundError(data={"reason": "link_not_found"})

            clicks = await self._click_repo.get_link_clicks(
                link_id=link_id,
                limit=query_params.limit,
                offset=offset,
            )

        return [self._to_click_response(event) for event in clicks]
