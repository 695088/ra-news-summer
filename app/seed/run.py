"""Seed curated sample accounts, posts, and generated articles."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.db import async_session_factory, engine
from app.models import Article, SourceAccount
from app.pipeline.crawl_x import SAMPLE_ACCOUNTS
from app.pipeline.rank import rebuild_redis_caches
from app.pipeline.run import run_cycle
from app.redis_client import close_redis

logger = logging.getLogger(__name__)


# Extra archive articles older than the 3-day public window (for login gate demo)
ARCHIVE_STORIES = [
    {
        "slug": "open-weights-wave-last-month",
        "headline": "Open-weights wave: what shipped last month",
        "tldr_line": "A roundup of open model drops from earlier in the cycle.",
        "body": (
            "Several labs published open weights outside the current public window.\n\n"
            "This archive piece exists so the HF login gate can be demoed without waiting "
            "for the pipeline to age content naturally.\n\n"
            "Sign in to browse the full archive of older stories."
        ),
        "days_ago": 10,
        "score": 4.0,
        "entities": [("topic", "open-source"), ("model", "llama"), ("topic", "weights")],
        "excerpts": [
            {
                "text": "Earlier open release notes retained for archive browsing.",
                "handle": "MetaAI",
                "url": "https://x.com/MetaAI/status/archive1",
            }
        ],
    },
    {
        "slug": "enterprise-rag-stack-recap",
        "headline": "Enterprise RAG stack recap from two weeks ago",
        "tldr_line": "Citations and evals dominated enterprise AI chatter.",
        "body": (
            "Vendors pushed retrieval quality and grounded citations.\n\n"
            "Teams compared hosted vs self-hosted vector stacks.\n\n"
            "This story sits behind the archive gate."
        ),
        "days_ago": 14,
        "score": 3.2,
        "entities": [("topic", "rag"), ("topic", "enterprise"), ("company", "cohere")],
        "excerpts": [
            {
                "text": "Enterprise RAG discussion from the previous sprint.",
                "handle": "cohere",
                "url": "https://x.com/cohere/status/archive2",
            }
        ],
    },
]


async def seed_if_empty() -> None:
    async with async_session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(Article))
        if count and count > 0:
            logger.info("Seed skipped — %s articles already present", count)
            await rebuild_redis_caches(session)
            return

        # Ensure accounts exist, then run one pipeline cycle for fresh content
        for spec in SAMPLE_ACCOUNTS:
            exists = await session.scalar(
                select(SourceAccount).where(SourceAccount.handle == spec["handle"])
            )
            if not exists:
                session.add(
                    SourceAccount(
                        handle=spec["handle"],
                        platform="x",
                        tier=spec["tier"],
                        domain_tags=spec["domain_tags"],
                    )
                )
        await session.commit()

    result = await run_cycle()
    logger.info("Seed pipeline cycle: %s", result)

    # Add older archive articles for auth gate
    from app.models import ArticleEntity, ArticleExcerpt

    async with async_session_factory() as session:
        now = datetime.now(timezone.utc)
        for story in ARCHIVE_STORIES:
            existing = await session.scalar(select(Article).where(Article.slug == story["slug"]))
            if existing:
                continue
            article = Article(
                slug=story["slug"],
                headline=story["headline"],
                body=story["body"],
                tldr_line=story["tldr_line"],
                published_at=now - timedelta(days=story["days_ago"]),
                priority_score=story["score"],
            )
            session.add(article)
            await session.flush()
            for etype, name in story["entities"]:
                session.add(ArticleEntity(article_id=article.id, type=etype, name=name))
            for ex in story["excerpts"]:
                session.add(
                    ArticleExcerpt(
                        article_id=article.id,
                        text=ex["text"],
                        source_url=ex["url"],
                        account_handle=ex["handle"],
                        posted_at=now - timedelta(days=story["days_ago"]),
                    )
                )
        await session.commit()
        await rebuild_redis_caches(session)

    logger.info("Seed complete")


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    try:
        await seed_if_empty()
    finally:
        await close_redis()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
