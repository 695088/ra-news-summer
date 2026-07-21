"""Web scrape stub — returns 1–2 hardcoded release-note style items."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


async def scrape_web() -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    return [
        {
            "external_id": "web-openai-blog-1",
            "handle": "OpenAI",
            "text": "Release notes: GPT-5 mini API adds structured outputs and cheaper batch tier.",
            "url": "https://example.com/openai/gpt-5-mini-notes",
            "posted_at": now - timedelta(hours=3),
            "raw_json": {"source": "web_stub", "keywords": ["gpt-5", "api", "openai"]},
            "keywords": ["gpt-5", "api", "openai"],
        },
        {
            "external_id": "web-hf-changelog-1",
            "handle": "huggingface",
            "text": "Hugging Face Hub changelog: faster model cards and new inference endpoints region.",
            "url": "https://example.com/hf/hub-changelog",
            "posted_at": now - timedelta(hours=26),
            "raw_json": {"source": "web_stub", "keywords": ["huggingface", "hub", "inference"]},
            "keywords": ["huggingface", "hub", "inference"],
        },
    ]
