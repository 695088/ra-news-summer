"""Session helpers and Hugging Face OAuth stub."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urlencode

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.sessions import SessionMiddleware

from app.config import Settings, get_settings
from app.models import User

SESSION_USER_KEY = "user"


def public_cutoff(settings: Settings | None = None) -> datetime:
    settings = settings or get_settings()
    return datetime.now(timezone.utc) - timedelta(days=settings.public_window_days)


def get_session_user(request: Request) -> Optional[dict[str, Any]]:
    return request.session.get(SESSION_USER_KEY)


def is_authenticated(request: Request) -> bool:
    return get_session_user(request) is not None


def set_session_user(request: Request, user: dict[str, Any]) -> None:
    request.session[SESSION_USER_KEY] = user


def clear_session(request: Request) -> None:
    request.session.clear()


def can_access_published_at(request: Request, published_at: datetime) -> bool:
    if is_authenticated(request):
        return True
    pub = published_at if published_at.tzinfo else published_at.replace(tzinfo=timezone.utc)
    return pub >= public_cutoff()


def hf_oauth_configured(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool(settings.hf_client_id and settings.hf_client_secret)


def hf_authorize_url(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    params = {
        "client_id": settings.hf_client_id,
        "redirect_uri": settings.hf_redirect_uri,
        "response_type": "code",
        "scope": "openid profile",
    }
    return f"https://huggingface.co/oauth/authorize?{urlencode(params)}"


async def upsert_hf_user(
    session: AsyncSession,
    *,
    hf_id: str,
    username: str,
    avatar_url: str | None = None,
) -> User:
    result = await session.execute(select(User).where(User.hf_id == hf_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(hf_id=hf_id, username=username, avatar_url=avatar_url)
        session.add(user)
    else:
        user.username = username
        user.avatar_url = avatar_url
    await session.commit()
    await session.refresh(user)
    return user


async def login_mock_user(request: Request, session: AsyncSession) -> User:
    """Dev stub: create a mock HF user session without OAuth credentials."""
    user = await upsert_hf_user(
        session,
        hf_id="mock-hf-001",
        username="demo_reader",
        avatar_url=None,
    )
    set_session_user(
        request,
        {"id": user.id, "hf_id": user.hf_id, "username": user.username, "avatar_url": user.avatar_url},
    )
    return user


def install_session_middleware(app, secret: str) -> None:
    app.add_middleware(SessionMiddleware, secret_key=secret, same_site="lax", https_only=False)
