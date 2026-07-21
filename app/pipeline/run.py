"""Pipeline orchestration entrypoint."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import async_session_factory
from app.models import (
    Article,
    ArticleEntity,
    ArticleExcerpt,
    ClusterPost,
    RawPost,
    SourceAccount,
    StoryCluster,
)
from app.pipeline.cluster import cluster_posts
from app.pipeline.crawl_x import SAMPLE_ACCOUNTS, crawl_x
from app.pipeline.generate import generate_articles
from app.pipeline.investigate import investigate
from app.pipeline.rank import rank_articles, rebuild_redis_caches
from app.pipeline.scrape_web import scrape_web

logger = logging.getLogger(__name__)


async def ensure_accounts(session: AsyncSession) -> dict[str, SourceAccount]:
    result = await session.execute(select(SourceAccount))
    existing = {a.handle: a for a in result.scalars().all()}
    for spec in SAMPLE_ACCOUNTS:
        if spec["handle"] not in existing:
            acc = SourceAccount(
                handle=spec["handle"],
                platform="x",
                tier=spec["tier"],
                domain_tags=spec["domain_tags"],
            )
            session.add(acc)
            existing[spec["handle"]] = acc
    await session.flush()
    return existing


async def upsert_posts(
    session: AsyncSession,
    accounts: dict[str, SourceAccount],
    raw_posts: list[dict],
) -> list[dict]:
    persisted: list[dict] = []
    for item in raw_posts:
        handle = item["handle"]
        account = accounts.get(handle)
        if account is None:
            account = SourceAccount(handle=handle, platform="x", tier="secondary", domain_tags=[])
            session.add(account)
            await session.flush()
            accounts[handle] = account

        result = await session.execute(
            select(RawPost).where(
                RawPost.external_id == item["external_id"],
                RawPost.account_id == account.id,
            )
        )
        post = result.scalar_one_or_none()
        if post is None:
            post = RawPost(
                external_id=item["external_id"],
                account_id=account.id,
                text=item["text"],
                url=item.get("url"),
                posted_at=item["posted_at"],
                raw_json=item.get("raw_json") or {},
            )
            session.add(post)
            await session.flush()

        persisted.append({**item, "db_post": post, "account": account})
    return persisted


async def persist_clustered_articles(session: AsyncSession, ranked: list[dict]) -> int:
    created = 0
    for item in ranked:
        cluster_data = item["cluster"]
        cluster = StoryCluster(
            canonical_title=cluster_data["canonical_title"],
            status="processed",
            first_seen_at=datetime.now(timezone.utc),
            source_count=cluster_data.get("source_count") or len(cluster_data["posts"]),
            context_notes=cluster_data.get("context_notes"),
            keywords=cluster_data.get("keywords") or [],
        )
        session.add(cluster)
        await session.flush()

        seen_post_ids: set[int] = set()
        for p in cluster_data["posts"]:
            db_post = p.get("db_post")
            if db_post is None or db_post.id in seen_post_ids:
                continue
            session.add(ClusterPost(cluster_id=cluster.id, post_id=db_post.id))
            seen_post_ids.add(db_post.id)

        slug = item["slug"]
        # Avoid slug collisions across cycles
        existing = await session.execute(select(Article).where(Article.slug == slug))
        if existing.scalar_one_or_none() is not None:
            slug = f"{slug}-{cluster.id}"

        published_at = item.get("published_at") or datetime.now(timezone.utc)
        article = Article(
            slug=slug,
            headline=item["headline"],
            body=item["body"],
            tldr_line=item["tldr_line"],
            published_at=published_at,
            priority_score=item["priority_score"],
            cluster_id=cluster.id,
        )
        session.add(article)
        await session.flush()

        for ent in item.get("entities") or []:
            session.add(ArticleEntity(article_id=article.id, type=ent["type"], name=ent["name"]))
        for ex in item.get("excerpts") or []:
            session.add(
                ArticleExcerpt(
                    article_id=article.id,
                    text=ex["text"],
                    source_url=ex.get("source_url"),
                    account_handle=ex.get("account_handle"),
                    posted_at=ex.get("posted_at"),
                )
            )
        created += 1
    return created


async def run_cycle(session: AsyncSession | None = None) -> dict:
    owns_session = session is None
    if owns_session:
        session = async_session_factory()

    assert session is not None
    try:
        accounts = await ensure_accounts(session)
        x_posts = await crawl_x()
        web_posts = await scrape_web()
        all_raw = x_posts + web_posts
        posts = await upsert_posts(session, accounts, all_raw)

        clusters = cluster_posts(posts)
        investigated = investigate(clusters)
        generated = generate_articles(investigated)
        ranked = rank_articles(generated)
        created = await persist_clustered_articles(session, ranked)
        await session.commit()
        await rebuild_redis_caches(session)
        result = {"posts": len(posts), "clusters": len(clusters), "articles": created}
        logger.info("pipeline cycle complete: %s", result)
        return result
    except Exception:
        await session.rollback()
        raise
    finally:
        if owns_session:
            await session.close()
