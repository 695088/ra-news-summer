from datetime import timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.session import (
    can_access_published_at,
    clear_session,
    get_session_user,
    hf_authorize_url,
    hf_oauth_configured,
    is_authenticated,
    login_mock_user,
    public_cutoff,
    set_session_user,
    upsert_hf_user,
)
from app.config import get_settings
from app.db import get_db
from app.models import Article
from app.redis_client import get_tldr, get_trending

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def _base_ctx(request: Request) -> dict:
    return {
        "request": request,
        "user": get_session_user(request),
        "authenticated": is_authenticated(request),
        "public_window_days": get_settings().public_window_days,
    }


def _preview(body: str, words: int = 36) -> str:
    parts = body.split()
    if len(parts) <= words:
        return body
    return " ".join(parts[:words]) + "…"


@router.get("/", response_class=HTMLResponse)
async def home(request: Request, db: AsyncSession = Depends(get_db)):
    tldr = await get_tldr()
    stmt = (
        select(Article)
        .options(selectinload(Article.entities), selectinload(Article.excerpts))
        .order_by(Article.priority_score.desc(), Article.published_at.desc())
        .limit(20)
    )
    if not is_authenticated(request):
        stmt = stmt.where(Article.published_at >= public_cutoff())
    result = await db.execute(stmt)
    articles = result.scalars().all()
    ctx = _base_ctx(request)
    ctx.update(
        {
            "tldr": tldr,
            "articles": articles,
            "preview": _preview,
        }
    )
    return templates.TemplateResponse(request, "home.html", ctx)


@router.get("/article/{slug}", response_class=HTMLResponse)
async def article_page(slug: str, request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Article)
        .options(selectinload(Article.entities), selectinload(Article.excerpts))
        .where(Article.slug == slug)
    )
    article = result.scalar_one_or_none()
    if article is None:
        return templates.TemplateResponse(
            request,
            "login.html",
            {**_base_ctx(request), "error": "Article not found.", "oauth_ready": hf_oauth_configured()},
            status_code=404,
        )

    pub = article.published_at
    if pub.tzinfo is None:
        pub = pub.replace(tzinfo=timezone.utc)
    if not can_access_published_at(request, pub):
        return RedirectResponse(url=f"/login?next=/article/{slug}", status_code=302)

    ctx = _base_ctx(request)
    ctx["article"] = article
    return templates.TemplateResponse(request, "article.html", ctx)


@router.get("/trending", response_class=HTMLResponse)
async def trending_page(request: Request):
    data = await get_trending()
    ctx = _base_ctx(request)
    ctx.update({"topics": data["topics"], "models": data["models"]})
    return templates.TemplateResponse(request, "trending.html", ctx)


@router.get("/archive", response_class=HTMLResponse)
async def archive_page(request: Request, db: AsyncSession = Depends(get_db)):
    if not is_authenticated(request):
        return RedirectResponse(url="/login?next=/archive", status_code=302)

    result = await db.execute(
        select(Article)
        .options(selectinload(Article.entities))
        .where(Article.published_at < public_cutoff())
        .order_by(Article.published_at.desc())
        .limit(50)
    )
    articles = result.scalars().all()
    ctx = _base_ctx(request)
    ctx.update({"articles": articles, "preview": _preview})
    return templates.TemplateResponse(request, "archive.html", ctx)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, next: Optional[str] = Query(None)):
    if is_authenticated(request):
        return RedirectResponse(url=next or "/", status_code=302)
    ctx = _base_ctx(request)
    ctx.update(
        {
            "oauth_ready": hf_oauth_configured(),
            "next": next or "/",
            "error": None,
        }
    )
    return templates.TemplateResponse(request, "login.html", ctx)


@router.post("/login/mock")
async def login_mock(
    request: Request,
    next: str = Form("/"),
    db: AsyncSession = Depends(get_db),
):
    if hf_oauth_configured():
        return RedirectResponse(url="/login", status_code=302)
    await login_mock_user(request, db)
    return RedirectResponse(url=next or "/", status_code=302)


@router.get("/auth/hf")
async def auth_hf_start(request: Request, next: Optional[str] = Query(None)):
    if not hf_oauth_configured():
        return RedirectResponse(url="/login", status_code=302)
    if next:
        request.session["oauth_next"] = next
    return RedirectResponse(url=hf_authorize_url(), status_code=302)


@router.get("/auth/callback")
async def auth_callback(
    request: Request,
    code: Optional[str] = None,
    error: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    next_url = request.session.pop("oauth_next", "/")
    if error or not code:
        return RedirectResponse(url="/login", status_code=302)
    if not hf_oauth_configured():
        return RedirectResponse(url="/login", status_code=302)

    async with httpx.AsyncClient(timeout=20) as client:
        token_resp = await client.post(
            "https://huggingface.co/oauth/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.hf_redirect_uri,
                "client_id": settings.hf_client_id,
                "client_secret": settings.hf_client_secret,
            },
        )
        if token_resp.status_code >= 400:
            return RedirectResponse(url="/login", status_code=302)
        token = token_resp.json().get("access_token")
        user_resp = await client.get(
            "https://huggingface.co/oauth/userinfo",
            headers={"Authorization": f"Bearer {token}"},
        )
        if user_resp.status_code >= 400:
            return RedirectResponse(url="/login", status_code=302)
        info = user_resp.json()

    hf_id = str(info.get("sub") or info.get("id") or "")
    username = str(info.get("preferred_username") or info.get("name") or "hf_user")
    avatar = info.get("picture")
    user = await upsert_hf_user(db, hf_id=hf_id, username=username, avatar_url=avatar)
    set_session_user(
        request,
        {"id": user.id, "hf_id": user.hf_id, "username": user.username, "avatar_url": user.avatar_url},
    )
    return RedirectResponse(url=next_url or "/", status_code=302)


@router.post("/logout")
async def logout(request: Request):
    clear_session(request)
    return RedirectResponse(url="/", status_code=302)
