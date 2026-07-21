"""Sample X crawl stub — returns curated fake posts; real API gated by X_BEARER_TOKEN."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import get_settings

# Curated ~20 account handles with tiers and domains
SAMPLE_ACCOUNTS: list[dict[str, Any]] = [
    {"handle": "sama", "tier": "primary", "domain_tags": ["openai", "labs"]},
    {"handle": "karpathy", "tier": "primary", "domain_tags": ["research", "llm"]},
    {"handle": "ylecun", "tier": "primary", "domain_tags": ["research", "meta"]},
    {"handle": "andrewyng", "tier": "secondary", "domain_tags": ["education", "ml"]},
    {"handle": "gdb", "tier": "primary", "domain_tags": ["openai", "labs"]},
    {"handle": "AnthropicAI", "tier": "primary", "domain_tags": ["anthropic", "safety"]},
    {"handle": "GoogleDeepMind", "tier": "primary", "domain_tags": ["google", "research"]},
    {"handle": "MetaAI", "tier": "primary", "domain_tags": ["meta", "open-source"]},
    {"handle": "huggingface", "tier": "primary", "domain_tags": ["hf", "open-source"]},
    {"handle": "MistralAI", "tier": "primary", "domain_tags": ["mistral", "open-source"]},
    {"handle": "ClementDelangue", "tier": "secondary", "domain_tags": ["hf", "product"]},
    {"handle": "jeremyphoward", "tier": "secondary", "domain_tags": ["fastai", "education"]},
    {"handle": "rasbt", "tier": "secondary", "domain_tags": ["research", "books"]},
    {"handle": "swyx", "tier": "secondary", "domain_tags": ["devtools", "community"]},
    {"handle": "DrJimFan", "tier": "secondary", "domain_tags": ["nvidia", "agents"]},
    {"handle": "adc_john", "tier": "secondary", "domain_tags": ["product", "devtools"]},
    {"handle": "stabilityai", "tier": "secondary", "domain_tags": ["image", "genai"]},
    {"handle": "OpenAI", "tier": "primary", "domain_tags": ["openai", "product"]},
    {"handle": "xai", "tier": "secondary", "domain_tags": ["xai", "llm"]},
    {"handle": "cohere", "tier": "secondary", "domain_tags": ["cohere", "enterprise"]},
]

SAMPLE_POSTS: list[dict[str, Any]] = [
    {
        "handle": "OpenAI",
        "external_id": "x1001",
        "text": "Introducing GPT-5 mini: faster responses, stronger tool use, same safety stack.",
        "hours_ago": 6,
        "keywords": ["gpt-5", "openai", "tool use"],
    },
    {
        "handle": "sama",
        "external_id": "x1002",
        "text": "GPT-5 mini is rolling out today. Excited for what builders ship with it.",
        "hours_ago": 5,
        "keywords": ["gpt-5", "openai"],
    },
    {
        "handle": "gdb",
        "external_id": "x1003",
        "text": "More on GPT-5 mini evals: reasoning up, latency down. Blog post soon.",
        "hours_ago": 4,
        "keywords": ["gpt-5", "evals", "openai"],
    },
    {
        "handle": "AnthropicAI",
        "external_id": "x2001",
        "text": "Claude 4 Opus available via API with improved long-context recall.",
        "hours_ago": 18,
        "keywords": ["claude", "anthropic", "long-context"],
    },
    {
        "handle": "AnthropicAI",
        "external_id": "x2002",
        "text": "New constitutional classifiers for Claude production deployments.",
        "hours_ago": 16,
        "keywords": ["claude", "safety", "anthropic"],
    },
    {
        "handle": "MetaAI",
        "external_id": "x3001",
        "text": "Llama 4 Scout open weights are live on Hugging Face.",
        "hours_ago": 30,
        "keywords": ["llama", "meta", "open-source"],
    },
    {
        "handle": "huggingface",
        "external_id": "x3002",
        "text": "Llama 4 Scout is now the most downloaded model of the week.",
        "hours_ago": 28,
        "keywords": ["llama", "huggingface", "open-source"],
    },
    {
        "handle": "ClementDelangue",
        "external_id": "x3003",
        "text": "Congrats to Meta on Llama 4 — another big day for open AI.",
        "hours_ago": 27,
        "keywords": ["llama", "open-source"],
    },
    {
        "handle": "GoogleDeepMind",
        "external_id": "x4001",
        "text": "Gemini 2.5 Flash gets multimodal streaming in AI Studio.",
        "hours_ago": 40,
        "keywords": ["gemini", "google", "multimodal"],
    },
    {
        "handle": "MistralAI",
        "external_id": "x5001",
        "text": "Mistral Small 3.2: stronger coding, cheaper tokens, EU-hosted.",
        "hours_ago": 50,
        "keywords": ["mistral", "coding", "open-source"],
    },
    {
        "handle": "karpathy",
        "external_id": "x6001",
        "text": "Wrote up notes on distillation for tiny on-device LLMs.",
        "hours_ago": 12,
        "keywords": ["distillation", "on-device", "llm"],
    },
    {
        "handle": "ylecun",
        "external_id": "x6002",
        "text": "World models + JEPA still look like the path beyond pure next-token prediction.",
        "hours_ago": 20,
        "keywords": ["world-models", "jepa", "research"],
    },
    {
        "handle": "DrJimFan",
        "external_id": "x7001",
        "text": "Agentic robotics demos this week — planning stacks are finally usable.",
        "hours_ago": 8,
        "keywords": ["agents", "robotics", "nvidia"],
    },
    {
        "handle": "swyx",
        "external_id": "x7002",
        "text": "Roundup: agent frameworks converge on tool protocols and traces.",
        "hours_ago": 10,
        "keywords": ["agents", "devtools", "traces"],
    },
    {
        "handle": "stabilityai",
        "external_id": "x8001",
        "text": "Stable Diffusion 4 preview with cleaner typography in images.",
        "hours_ago": 60,
        "keywords": ["stable-diffusion", "image", "genai"],
    },
    {
        "handle": "cohere",
        "external_id": "x9001",
        "text": "Command R+ refresh for enterprise RAG with better citations.",
        "hours_ago": 72,
        "keywords": ["cohere", "rag", "enterprise"],
    },
    {
        "handle": "andrewyng",
        "external_id": "x9101",
        "text": "New short course: building eval harnesses for production LLM apps.",
        "hours_ago": 22,
        "keywords": ["evals", "education", "llm"],
    },
    {
        "handle": "rasbt",
        "external_id": "x9201",
        "text": "Annotated walkthrough of GRPO vs DPO for preference tuning.",
        "hours_ago": 14,
        "keywords": ["grpo", "dpo", "research"],
    },
    {
        "handle": "jeremyphoward",
        "external_id": "x9301",
        "text": "fastai tools update for fine-tuning small open models on a laptop.",
        "hours_ago": 36,
        "keywords": ["fastai", "fine-tuning", "open-source"],
    },
    {
        "handle": "xai",
        "external_id": "x9401",
        "text": "Grok gets realtime search grounding in the API beta.",
        "hours_ago": 9,
        "keywords": ["grok", "xai", "search"],
    },
]


async def fetch_x_client_posts() -> list[dict[str, Any]]:
    """Placeholder for real X API; currently returns the same sample stream."""
    settings = get_settings()
    if settings.x_bearer_token:
        # Token present: still stub-backed for this milestone (no live rate-limit handling).
        pass
    return await crawl_sample_posts()


async def crawl_sample_posts() -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    posts: list[dict[str, Any]] = []
    for p in SAMPLE_POSTS:
        posted_at = now - timedelta(hours=p["hours_ago"])
        posts.append(
            {
                "external_id": p["external_id"],
                "handle": p["handle"],
                "text": p["text"],
                "url": f"https://x.com/{p['handle']}/status/{p['external_id']}",
                "posted_at": posted_at,
                "raw_json": {"keywords": p["keywords"], "source": "stub"},
                "keywords": p["keywords"],
            }
        )
    return posts


async def crawl_x() -> list[dict[str, Any]]:
    return await fetch_x_client_posts()
