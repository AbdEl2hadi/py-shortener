from fastapi import APIRouter, Request, status
from fastapi.responses import RedirectResponse

from app.internal.core.responses import (
    NOT_FOUND_RESPONSES,
    VALIDATION_ERROR_RESPONSES,
)
from app.internal.modules.analytics.deps import AnalyticsServiceDep
from app.internal.modules.links.deps import LinkServiceDep
from app.internal.modules.links.models import Link

router = APIRouter(tags=["public"])


@router.get(
    "/{short_code}",
    status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    response_class=RedirectResponse,
    responses={
        307: {
            "description": "Temporary redirect to the original URL",
            "headers": {
                "Location": {
                    "description": "The original URL to redirect to",
                    "schema": {"type": "string"},
                },
            },
        },
        **NOT_FOUND_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def redirect_short_link(
    short_code : str,
    request :Request,
    link_service : LinkServiceDep,
    analytics_service : AnalyticsServiceDep
) -> RedirectResponse:

    link : Link = await link_service.resolve_link(short_code)

    # must be background Task
    await analytics_service.record_click(
        link.id,
        referrer=request.headers.get("referer"),
        user_agent=request.headers.get("user-agent")
    )

    return RedirectResponse(
        url=link.original_url,
        status_code=status.HTTP_307_TEMPORARY_REDIRECT
    )
