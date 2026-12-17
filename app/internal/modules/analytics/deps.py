from typing import Annotated

from fastapi import Depends

from app.internal.modules.analytics.repo import ClickRepo
from app.internal.modules.analytics.service import AnalyticsService
from app.shared.deps import DB


def get_click_repo(session: DB) -> ClickRepo:
    return ClickRepo(session)


def get_analytics_service(
    click_repo: Annotated[ClickRepo, Depends(get_click_repo)],
) -> AnalyticsService:
    return AnalyticsService(click_repo)


AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
