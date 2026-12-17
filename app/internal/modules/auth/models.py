from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.internal.core.db import Base


class User(Base):
    __tablename__ = "users"

    id : Mapped[UUID] = mapped_column(Uuid , primary_key=True , default=uuid7)

    email : Mapped[str] = mapped_column(String(255) , unique=True , nullable=False)

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    is_active : Mapped[bool] = mapped_column(Boolean , nullable=False , default=True)

    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True) , server_default=func.now() , nullable=False)


class Session(Base):
    __tablename__ = "sessions"

    id : Mapped[UUID] = mapped_column(Uuid , primary_key=True , default=uuid7)

    user_id : Mapped[UUID] = mapped_column(ForeignKey("users.id" , ondelete="CASCADE") , nullable=False)

    session_hash : Mapped[str] = mapped_column(String(255) ,unique=True ,  nullable=False)

    expires_at : Mapped[datetime] =mapped_column(DateTime(timezone=True) , nullable=False)

    revoked_at : Mapped[datetime | None] =mapped_column(DateTime(timezone=True) )

    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True) , server_default=func.now() , nullable=False)
