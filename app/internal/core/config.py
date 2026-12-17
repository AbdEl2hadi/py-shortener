import json
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="APP_",
    )

    PORT: int = Field(default=9000, gt=0, le=65535)
    BASE_URL : HttpUrl
    DATABASE_URL: str
    ENV: Literal["PROD", "DEV"] = "DEV"
    JWT_ALGO: Literal["HS256"] = "HS256"
    JWT_SECRET: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, gt=0, le=60)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, gt=0, le=90)
    REFRESH_GRACE_SECONDS: int = Field(default=10, ge=0, le=300)
    REFRESH_DETECTION_MINUTES: int = Field(default=10, gt=0, le=1440)

    CORS_ORIGINS: Annotated[list[str], NoDecode] = []
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_DOMAIN: str | None = None

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS must be a list")
                return [str(origin) for origin in parsed]
            return [origin.strip() for origin in raw.split(",") if origin.strip()]
        return value

    @field_validator("COOKIE_DOMAIN", mode="before")
    @classmethod
    def empty_cookie_domain_to_none(cls, value: object) -> object:
        if value == "":
            return None
        return value




settings = Settings()
