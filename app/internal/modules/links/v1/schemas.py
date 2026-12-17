


from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)


class CreateLinkRequest(BaseModel):
    original_url : HttpUrl

class LinkResponse(BaseModel):
    link_id : UUID
    new_url : HttpUrl
    original_url : HttpUrl
    created_at : datetime
    expires_at : datetime | None


LinkSortBy = Literal["short_code" , "original_url" , "created_at"]
SortOrder = Literal["asc" , "desc"]
class GetLinksRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search : str = ""
    sort_by : LinkSortBy = "created_at"
    sort_order : SortOrder = "asc"
    limit : int = Field(10, gt=0, le=100)
    page : int = Field(1, ge=1)
    is_active : bool = True
    expired : bool | None = None



class UpdateLinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_url : HttpUrl | None = None
    is_active : bool | None = None
    expires_at : AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if "original_url" in self.model_fields_set and self.original_url is None:
            raise ValueError("original_url cannot be null")
        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError("is_active cannot be null")
        return self
