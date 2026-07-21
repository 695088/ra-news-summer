"""Article generation stub — template headline + 2–3 short paragraphs."""

from __future__ import annotations

import re
from typing import Any


def _slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"[\s_-]+", "-", s).strip("-")
    return s[:80] or "story"


def generate_articles(clusters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    articles: list[dict[str, Any]] = []
    for cluster in clusters:
        posts = cluster["posts"]
        keywords = cluster.get("keywords") or []
        title_seed = cluster.get("canonical_title") or (posts[0]["text"][:72] if posts else "Untitled")
        headline = title_seed if len(title_seed) > 20 else f"{title_seed}: what changed"
        if not headline[0].isupper():
            headline = headline[0].upper() + headline[1:]

        lead = posts[0]["text"] if posts else "New developments in AI."
        sources = ", ".join(sorted({p["handle"] for p in posts}))
        para1 = (
            f"{lead} Multiple signals from {sources} point to the same story thread."
        )
        para2 = (
            "Context from primary and secondary accounts suggests builders should watch "
            f"keywords around {', '.join(keywords[:5]) or 'this release'} over the next cycle."
        )
        para3 = (
            cluster.get("context_notes")
            or "Investigation notes are provisional stubs pending richer fact-checking."
        )
        body = "\n\n".join([para1, para2, para3])
        tldr = lead if len(lead) <= 160 else lead[:157] + "…"

        entities: list[dict[str, str]] = []
        for kw in keywords[:8]:
            etype = "model" if any(x in kw.lower() for x in ("gpt", "llama", "claude", "gemini", "mistral", "grok", "diffusion")) else "topic"
            entities.append({"type": etype, "name": kw})

        excerpts = []
        for p in posts[:4]:
            excerpts.append(
                {
                    "text": p["text"],
                    "source_url": p.get("url"),
                    "account_handle": p.get("handle"),
                    "posted_at": p.get("posted_at"),
                }
            )

        articles.append(
            {
                "slug": _slugify(headline),
                "headline": headline,
                "body": body,
                "tldr_line": tldr,
                "entities": entities,
                "excerpts": excerpts,
                "cluster": cluster,
                "published_at": max(p["posted_at"] for p in posts) if posts else None,
            }
        )
    return articles
