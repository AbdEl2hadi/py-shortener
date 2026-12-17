





from typing import Annotated

from fastapi import Depends

from app.internal.modules.links.repo import LinkRepo
from app.internal.modules.links.service import LinkService
from app.shared.deps import DB


def get_link_repo(session: DB) -> LinkRepo:
    return LinkRepo(session)

def get_link_service(link_repo : Annotated[LinkRepo , Depends(get_link_repo)]) -> LinkService:
    return LinkService(link_repo)

LinkServiceDep = Annotated[LinkService, Depends(get_link_service)]
