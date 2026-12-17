import secrets
import string
from datetime import UTC, datetime
from uuid import UUID

from pydantic_core import Url
from sqlalchemy import ColumnElement, UnaryExpression

from app.internal.core.config import settings
from app.internal.core.exceptions import ConflictError, NotFoundError
from app.internal.modules.links.models import Link
from app.internal.modules.links.repo import LinkRepo
from app.internal.modules.links.v1.schemas import (
    GetLinksRequest,
    LinkResponse,
    UpdateLinkRequest,
)

ALPHABET = string.ascii_letters + string.digits

class LinkService:
    def __init__(self , repo : LinkRepo):
        self._link_repo = repo

    @staticmethod
    def generate_short_code(length : int = 10) -> str:
        return ''.join(secrets.choice(ALPHABET) for _ in range(length))
    @staticmethod
    def get_short_code(new_url : str)-> str :
        return new_url.rstrip("/").rsplit("/" , 1)[-1]


    async def create_link(self , user_id : UUID , original_url : Url) -> Link:
         async with self._link_repo._session.begin():
            for _ in range(5):
                short_code = self.generate_short_code()
                link = await self._link_repo.create_link(
                    user_id=user_id,
                    short_code=short_code,
                    original_url=str(original_url),
                )
                if link is not None:
                    return link
            raise ConflictError(
                message="Could not generate a unique short code, please retry",
                data={"reason": "short_code_generation_failed"},
            )

    async def get_links(self ,user_id : UUID,*, query_params : GetLinksRequest ) -> list[LinkResponse]:
        offset = (query_params.page - 1) * query_params.limit
        order_col : ColumnElement  = getattr(Link ,query_params.sort_by)
        order_col :UnaryExpression = order_col.asc() if query_params.sort_order.lower() == "asc" else order_col.desc()

        base_url = str(settings.BASE_URL).rstrip("/")
        search = query_params.search
        if search.startswith(f"{base_url}/"):
            search = self.get_short_code(search)

        links : list[Link] = await self._link_repo.get_links(
            user_id,
            search=search,
            order_col=order_col,
            limit=query_params.limit,
            offset=offset,
            is_active=query_params.is_active,
            expired=query_params.expired
        )
        return [self._to_response(link) for link in links]

    @staticmethod
    def _to_response(link: Link) -> LinkResponse:
        return LinkResponse(
            link_id=link.id,
            new_url=f"{str(settings.BASE_URL).rstrip('/')}/{link.short_code}",
            original_url=link.original_url,
            created_at=link.created_at,
            expires_at=link.expires_at,
        )

    async def get_link(self , user_id: UUID , link_id: UUID) -> LinkResponse:
        async with self._link_repo._session.begin():
            link = await self._link_repo.get_link(user_id, link_id)

        if link is None:
            raise NotFoundError(data={"reason": "link_not_found"})
        return self._to_response(link)

    async def update_link(
            self ,
            user_id: UUID ,
            link_id: UUID ,
            payload: UpdateLinkRequest,
    ) -> LinkResponse:
        values = payload.model_dump(exclude_unset=True)
        if "original_url" in values:
            values["original_url"] = str(values["original_url"])

        async with self._link_repo._session.begin():
            link = await self._link_repo.update_link(user_id, link_id, values)

        if link is None:
            raise NotFoundError(data={"reason": "link_not_found"})
        return self._to_response(link)

    async def delete_link(self , user_id: UUID , link_id: UUID) -> None:
        async with self._link_repo._session.begin():
            deleted = await self._link_repo.delete_link(user_id, link_id)

        if not deleted:
            raise NotFoundError(data={"reason": "link_not_found"})


    async def resolve_link(self , short_code : str) -> Link :
        async with self._link_repo._session.begin():
            link = await self._link_repo.get_link_by_short_code(short_code)

        if (
            link is None
            or not link.is_active
            or (link.expires_at is not None and link.expires_at <= datetime.now(UTC))
        ) :
            raise NotFoundError(data={"reason": "link_not_found"})

        return link
