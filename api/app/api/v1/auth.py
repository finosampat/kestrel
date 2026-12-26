from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import create_token, get_current_user, verify_password
from app.models.auth import User
from app.schemas.auth import LoginRequest, TokenResponse, UserOut, UserSettingsOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    email = payload.email.strip().lower()
    user = (
        await db.execute(select(User).where(User.email == email, User.is_active.is_(True)))
    ).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return TokenResponse(
        access_token=create_token(str(user.id), user.role, token_type="access"),
        refresh_token=create_token(str(user.id), user.role, token_type="refresh"),
    )


@router.get("/me", response_model=UserOut)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    user = (
        await db.execute(
            select(User).options(selectinload(User.settings)).where(User.id == current_user.id)
        )
    ).scalar_one()
    settings_out = None
    if user.settings is not None:
        settings_out = UserSettingsOut(
            default_timeframe=user.settings.default_timeframe,
            theme=user.settings.theme,
            indicator_preferences=user.settings.indicator_preferences,
            alert_preferences=user.settings.alert_preferences,
        )
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        settings=settings_out,
    )
