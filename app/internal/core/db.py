
from collections.abc import AsyncGenerator

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.internal.core.config import settings

db_url = settings.DATABASE_URL


engine = create_async_engine( # will be created once
    db_url,
    echo=settings.ENV == "DEV",
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# BASE CLASS FOR MODELS

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s", # for index
    "uq": "uq_%(table_name)s_%(column_0_name)s", # for unique
    "ck": "ck_%(table_name)s_%(constraint_name)s", # for check
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s", # for foreign key
    "pk": "pk_%(table_name)s", # for primary key
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)



async def get_db() -> AsyncGenerator[AsyncSession]: # will create connection every request
    async with AsyncSessionLocal() as session:
        yield session
