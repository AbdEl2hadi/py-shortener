from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.internal.core.responses import (
    AUTH_ERROR_RESPONSES,
    NOT_FOUND_RESPONSES,
    VALIDATION_ERROR_RESPONSES,
    ResponseModel,
)
from app.internal.modules.analytics.deps import AnalyticsServiceDep
from app.internal.modules.analytics.v1.schemas import (
    ClickEventResponse,
    GetLinkClicksRequest,
    LinkAnalyticsResponse,
)
from app.shared.deps import UserIdDep

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/{link_id}",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[LinkAnalyticsResponse],
    responses={
        **AUTH_ERROR_RESPONSES,
        **NOT_FOUND_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def get_link_analytics(
    link_id: UUID,
    analytics_service: AnalyticsServiceDep,
    user_id: UserIdDep,
) -> ResponseModel[LinkAnalyticsResponse]:
    stats = await analytics_service.get_link_analytics(user_id, link_id)

    return ResponseModel[LinkAnalyticsResponse](
        message="link analytics retrieved successfully",
        data=stats,
    )


@router.get(
    "/{link_id}/clicks",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[list[ClickEventResponse]],
    responses={
        **AUTH_ERROR_RESPONSES,
        **NOT_FOUND_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def get_link_clicks(
    link_id: UUID,
    query_params: Annotated[GetLinkClicksRequest, Query()],
    analytics_service: AnalyticsServiceDep,
    user_id: UserIdDep,
) -> ResponseModel[list[ClickEventResponse]]:
    clicks = await analytics_service.get_link_clicks(
        user_id,
        link_id,
        query_params=query_params,
    )

    return ResponseModel[list[ClickEventResponse]](
        message="link clicks retrieved successfully",
        data=clicks,
    )
