from __future__ import annotations

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserSettingsOut(BaseModel):
    default_timeframe: str
    theme: str
    indicator_preferences: dict
    alert_preferences: dict


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    settings: UserSettingsOut | None = None
