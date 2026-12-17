import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.internal.core.config import settings


def generate_jwt(
    *,
    subject : str,
    expires_delta : timedelta | None = None ,
    extra_claims : dict[str , Any] | None = None
) -> str :
    expire = datetime.now(UTC) + (
        expires_delta if expires_delta is not None else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    payload  = {
        "sub" : subject,
        "exp" : expire,
    }

    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload=payload , key=settings.JWT_SECRET , algorithm=settings.JWT_ALGO)


def decode_jwt(token : str) -> dict[str , Any]:
    return jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGO],
        options={"require": ["exp", "sub"]},
    )



# refresh token
def generate_refresh_token() -> tuple[str , str , datetime]:
    raw_token = secrets.token_urlsafe(32)
    hashed_token = hash_refresh_token(raw_token)

    expire = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    return raw_token , hashed_token , expire

def hash_refresh_token(raw_token : str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()
