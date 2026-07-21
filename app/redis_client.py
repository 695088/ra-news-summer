from __future__ import annotations

import json
from typing import Any, Optional

import redis.asyncio as redis

from app.config import get_settings

TLDR_KEY = "tldr:latest"
TRENDING_TOPICS_KEY = "trending:topics"
TRENDING_MODELS_KEY = "trending:models"

_client: Optional[redis.Redis] = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(get_settings().redis_url, decode_responses=True)
    return _client


async def close_redis() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


async def set_tldr(items: list[dict[str, Any]]) -> None:
    await get_redis().set(TLDR_KEY, json.dumps(items))


async def get_tldr() -> list[dict[str, Any]]:
    raw = await get_redis().get(TLDR_KEY)
    if not raw:
        return []
    return json.loads(raw)


async def set_trending(topics: list[str], models: list[str]) -> None:
    r = get_redis()
    await r.set(TRENDING_TOPICS_KEY, json.dumps(topics))
    await r.set(TRENDING_MODELS_KEY, json.dumps(models))


async def get_trending() -> dict[str, list[str]]:
    r = get_redis()
    topics_raw = await r.get(TRENDING_TOPICS_KEY)
    models_raw = await r.get(TRENDING_MODELS_KEY)
    return {
        "topics": json.loads(topics_raw) if topics_raw else [],
        "models": json.loads(models_raw) if models_raw else [],
    }
