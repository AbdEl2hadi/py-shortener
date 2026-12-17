from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.internal.core.config import settings
from app.internal.core.responses import (
    AUTH_ERROR_RESPONSES,
    CONFLICT_RESPONSES,
    MALFORMED_JSON_RESPONSES,
    NOT_FOUND_RESPONSES,
    VALIDATION_ERROR_RESPONSES,
    ResponseModel,
)
from app.internal.modules.links.deps import LinkServiceDep
from app.internal.modules.links.v1.schemas import (
    CreateLinkRequest,
    GetLinksRequest,
    LinkResponse,
    UpdateLinkRequest,
)
from app.shared.deps import UserIdDep

router = APIRouter(prefix="/links", tags=["links"])






@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ResponseModel[LinkResponse],
    responses={
        **MALFORMED_JSON_RESPONSES,
        **AUTH_ERROR_RESPONSES,
        **CONFLICT_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def create_link(
    payload : CreateLinkRequest,
    link_service : LinkServiceDep,
    user_id: UserIdDep
) -> ResponseModel[LinkResponse]:

    link = await link_service.create_link(user_id , payload.original_url)
    new_url = f"{str(settings.BASE_URL).rstrip('/')}/{link.short_code}"

    return ResponseModel[LinkResponse](
        message="link created successfully",
        data=LinkResponse(
            link_id=link.id,
            new_url=new_url,
            original_url=link.original_url,
            created_at=link.created_at,
            expires_at=link.expires_at
        )
    )

@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[list[LinkResponse]],
    responses={
        **AUTH_ERROR_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def get_links(
    query_params: Annotated[GetLinksRequest , Query()],
    link_service : LinkServiceDep,
    user_id: UserIdDep
) :

    links :list[LinkResponse] = await link_service.get_links(user_id ,query_params=query_params)

    return ResponseModel[list[LinkResponse]](
        message="links retrieved successfully",
        data=links
    )


@router.get(
    "/{link_id}",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[LinkResponse],
    responses={
        **AUTH_ERROR_RESPONSES,
        **NOT_FOUND_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def get_link(
    link_id: UUID,
    link_service : LinkServiceDep,
    user_id: UserIdDep
) -> ResponseModel[LinkResponse]:
    link = await link_service.get_link(user_id, link_id)

    return ResponseModel[LinkResponse](
        message="link retrieved successfully",
        data=link,
    )


@router.patch(
    "/{link_id}",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[LinkResponse],
    responses={
        **MALFORMED_JSON_RESPONSES,
        **AUTH_ERROR_RESPONSES,
        **NOT_FOUND_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def update_link(
    link_id: UUID,
    payload: UpdateLinkRequest,
    link_service : LinkServiceDep,
    user_id: UserIdDep
) -> ResponseModel[LinkResponse]:
    link = await link_service.update_link(user_id, link_id, payload)

    return ResponseModel[LinkResponse](
        message="link updated successfully",
        data=link,
    )


@router.delete(
    "/{link_id}",
    status_code=status.HTTP_200_OK,
    response_model=ResponseModel[None],
    responses={
        **AUTH_ERROR_RESPONSES,
        **NOT_FOUND_RESPONSES,
        **VALIDATION_ERROR_RESPONSES,
    },
)
async def delete_link(
    link_id: UUID,
    link_service : LinkServiceDep,
    user_id: UserIdDep
) -> ResponseModel[None]:
    await link_service.delete_link(user_id, link_id)

    return ResponseModel[None](
        message="link deleted successfully",
        data=None,
    )


