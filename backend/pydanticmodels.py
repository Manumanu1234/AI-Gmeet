from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginDetails(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RegisterDetails(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    username: str = Field(min_length=2, max_length=255)


class AuthConfigResponse(BaseModel):
    google_login_enabled: bool


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    google_id: str
    email: EmailStr
    name: str
    profile_picture: str | None = None


class ProfileResponse(BaseModel):
    profile: Literal["success"]
    user: UserProfile


class LogoutResponse(BaseModel):
    status: Literal["success"]