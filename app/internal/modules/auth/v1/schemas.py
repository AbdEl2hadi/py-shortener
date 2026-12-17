from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class RegisterRequest(BaseModel):
    email : EmailStr
    password : str = Field(min_length=8 , max_length=80)
    password_confirm : str = Field(min_length=8 , max_length=80)

    @field_validator("email")
    @classmethod
    def normalize_email(cls , value :str) -> str :
        return value.strip().lower()

    @model_validator(mode="after")
    def password_match(self) -> RegisterRequest:
        if self.password != self.password_confirm:
            raise ValueError("password do not match")
        return self


class LoginRequest(BaseModel):
    email : EmailStr
    password : str = Field(min_length=8 , max_length=80)

    @field_validator("email")
    @classmethod
    def normalize_email(cls , value :str) -> str :
        return value.strip().lower()

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id : UUID
    email : str
    is_active : bool
    created_at : datetime



class AuthResponse(BaseModel):
    user: UserResponse
    access_token : str

class RefreshResponse(BaseModel):
    access_token : str


