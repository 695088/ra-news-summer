"""Ranking stub — favors primary-source density + source_count; rebuild Redis."""

from __future__ import annotations

from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Article
from app.redis_client import set_tldr, set_trending


def score_article(article: dict[str, Any]) -> float:
    cluster = article["cluster"]
    primary = float(cluster.get("primary_count") or 0)
    sources = float(cluster.get("source_count") or len(cluster.get("posts") or []))
    # Primary density weighted + volume bonus
    return primary * 2.0 + sources * 1.0 + primary / max(sources, 1.0)


def rank_articles(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ranked = []
    for a in articles:
        scored = {**a, "priority_score": score_article(a)}
        ranked.append(scored)
    ranked.sort(key=lambda x: x["priority_score"], reverse=True)
    return ranked


async def rebuild_redis_caches(session: AsyncSession) -> None:
    result = await session.execute(
        select(Article)
        .options(selectinload(Article.entities))
        .order_by(Article.priority_score.desc(), Article.published_at.desc())
        .limit(20)
    )
    articles = list(result.scalars().all())

    tldr_items = [
        {"id": a.id, "slug": a.slug, "line": a.tldr_line}
        for a in articles[:6]
    ]
    await set_tldr(tldr_items)

    topic_counts: Counter[str] = Counter()
    model_counts: Counter[str] = Counter()
    for a in articles:
        for ent in a.entities:
            if ent.type == "model":
                model_counts[ent.name] += 1
            else:
                topic_counts[ent.name] += 1

    topics = [n for n, _ in topic_counts.most_common(12)]
    models = [n for n, _ in model_counts.most_common(12)]
    await set_trending(topics, models)
