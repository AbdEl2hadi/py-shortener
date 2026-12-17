from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LinkAnalyticsResponse(BaseModel):
    link_id: UUID
    total_clicks: int
    first_clicked_at: datetime | None
    last_clicked_at: datetime | None


class ClickEventResponse(BaseModel):
    click_id: int
    link_id: UUID
    clicked_at: datetime
    referrer: str | None
    user_agent: str | None


class GetLinkClicksRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(10, gt=0, le=100)
    page: int = Field(1, ge=1)
