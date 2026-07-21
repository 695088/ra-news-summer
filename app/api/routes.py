from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.session import can_access_published_at, is_authenticated, public_cutoff
from app.db import get_db
from app.models import Article
from app.pipeline.run import run_cycle
from app.redis_client import get_tldr, get_trending
from app.schemas import (
    ArticleDetail,
    ArticleListItem,
    TldrItem,
    TldrResponse,
    TrendingResponse,
)

router = APIRouter(prefix="/api")


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


@router.get("/tldr", response_model=TldrResponse)
async def api_tldr() -> TldrResponse:
    items = await get_tldr()
    return TldrResponse(items=[TldrItem(**i) for i in items])


@router.get("/articles", response_model=list[ArticleListItem])
async def api_articles(
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[ArticleListItem]:
    stmt = (
        select(Article)
        .options(selectinload(Article.entities))
        .order_by(Article.priority_score.desc(), Article.published_at.desc())
        .offset(offset)
        .limit(limit)
    )
    if not is_authenticated(request):
        stmt = stmt.where(Article.published_at >= public_cutoff())

    result = await db.execute(stmt)
    articles = result.scalars().all()
    return [ArticleListItem.model_validate(a) for a in articles]


@router.get("/articles/{slug}", response_model=ArticleDetail)
async def api_article(
    slug: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ArticleDetail:
    result = await db.execute(
        select(Article)
        .options(selectinload(Article.entities), selectinload(Article.excerpts))
        .where(Article.slug == slug)
    )
    article = result.scalar_one_or_none()
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")
    if not can_access_published_at(request, _aware(article.published_at)):
        raise HTTPException(status_code=401, detail="Login required for archive content")
    return ArticleDetail.model_validate(article)


@router.get("/trending", response_model=TrendingResponse)
async def api_trending() -> TrendingResponse:
    data = await get_trending()
    return TrendingResponse(topics=data["topics"], models=data["models"])


@router.post("/admin/run-pipeline")
async def admin_run_pipeline() -> dict:
    result = await run_cycle()
    return {"ok": True, **result}
