from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import RefreshSession, User, UserPreference
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    UserPreferencesSchema,
    UserPreferencesUpdate,
    UserProfileUpdate,
    UserResponse,
)
from app.security.auth import (
    REFRESH_COOKIE_NAME,
    clear_auth_cookies,
    create_access_token,
    create_refresh_session,
    get_current_user,
    hash_password,
    hash_token,
    set_auth_cookies,
    verify_csrf_if_cookie_auth,
    verify_password,
)
from app.security.rate_limit import limit_requests

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_response(user: User) -> UserResponse:
    prefs = user.preferences
    pref_schema = (
        UserPreferencesSchema(
            theme=prefs.theme,
            language=prefs.language,
            save_scan_history=prefs.save_scan_history,
            allow_external_ai=prefs.allow_external_ai,
            retention_days=prefs.retention_days,
        )
        if prefs
        else UserPreferencesSchema()
    )
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        preferences=pref_schema,
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_requests(max_requests=20, window_seconds=60))],
)
async def register(
    payload: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    normalized_email = payload.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=payload.name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    prefs = UserPreference(
        user_id=user.id,
        theme="dark",
        language="en",
        save_scan_history=False,
        allow_external_ai=False,
        retention_days=30,
    )
    db.add(prefs)
    await db.flush()

    raw_refresh, csrf_token = await create_refresh_session(db, user.id)
    await db.commit()
    await db.refresh(user, attribute_names=["preferences"])

    access_token, expires_in = create_access_token(user.id, user.role)
    set_auth_cookies(response, raw_refresh, csrf_token)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=_to_user_response(user),
    )


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(limit_requests(max_requests=30, window_seconds=60))],
)
async def login(
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    normalized_email = payload.email.strip().lower()
    result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.email == normalized_email)
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )

    if not user.preferences:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
        await db.flush()
        await db.refresh(user, attribute_names=["preferences"])

    raw_refresh, csrf_token = await create_refresh_session(db, user.id)
    await db.commit()

    access_token, expires_in = create_access_token(user.id, user.role)
    set_auth_cookies(response, raw_refresh, csrf_token)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=_to_user_response(user),
    )


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(verify_csrf_if_cookie_auth)],
)
async def refresh_session(
    response: Response,
    refresh_cookie: Optional[str] = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    if not refresh_cookie:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing.",
        )

    token_digest = hash_token(refresh_cookie)
    result = await db.execute(
        select(RefreshSession)
        .options(selectinload(RefreshSession.user).selectinload(User.preferences))
        .where(RefreshSession.token_hash == token_digest)
    )
    session_row = result.scalar_one_or_none()
    if not session_row:
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh session.")

    now = datetime.now(timezone.utc)
    if session_row.revoked_at is not None:
        # Possible token reuse attack: revoke all active sessions for this user.
        await db.execute(
            update(RefreshSession)
            .where(RefreshSession.user_id == session_row.user_id, RefreshSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await db.commit()
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked.")

    expires_at = session_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        session_row.revoked_at = now
        await db.commit()
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired.")

    user = session_row.user
    if not user or not user.is_active:
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or missing.")

    # Rotate refresh token
    session_row.revoked_at = now
    new_raw_refresh, new_csrf = await create_refresh_session(db, user.id)
    await db.commit()

    access_token, expires_in = create_access_token(user.id, user.role)
    set_auth_cookies(response, new_raw_refresh, new_csrf)
    return AuthTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=_to_user_response(user),
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    dependencies=[Depends(verify_csrf_if_cookie_auth)],
)
async def logout(
    response: Response,
    refresh_cookie: Optional[str] = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    if refresh_cookie:
        token_digest = hash_token(refresh_cookie)
        await db.execute(
            update(RefreshSession)
            .where(RefreshSession.token_hash == token_digest, RefreshSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await db.commit()
    clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return _to_user_response(current_user)


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    if payload.name is not None:
        current_user.name = payload.name.strip()
    await db.commit()
    await db.refresh(current_user, attribute_names=["preferences"])
    return _to_user_response(current_user)


@router.patch("/preferences", response_model=UserPreferencesSchema)
async def update_preferences(
    payload: UserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserPreferencesSchema:
    prefs = current_user.preferences
    if not prefs:
        prefs = UserPreference(user_id=current_user.id)
        db.add(prefs)
        await db.flush()

    for field in ("theme", "language", "save_scan_history", "allow_external_ai", "retention_days"):
        val = getattr(payload, field)
        if val is not None:
            setattr(prefs, field, val)

    await db.commit()
    await db.refresh(prefs)
    return UserPreferencesSchema(
        theme=prefs.theme,
        language=prefs.language,
        save_scan_history=prefs.save_scan_history,
        allow_external_ai=prefs.allow_external_ai,
        retention_days=prefs.retention_days,
    )


@router.delete("/account", response_model=MessageResponse)
async def delete_account(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await db.delete(current_user)
    await db.commit()
    clear_auth_cookies(response)
    return MessageResponse(message="Account and associated data permanently deleted.")
