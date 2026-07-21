"""Dedup and cluster stub — hash + keyword overlap grouping."""

from __future__ import annotations

import hashlib
import re
from typing import Any


def _normalize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9][a-z0-9\-\.]{1,}", text.lower())
    stop = {
        "the", "and", "for", "with", "from", "this", "that", "are", "via", "new",
        "is", "in", "on", "to", "of", "a", "an", "more", "soon", "today",
    }
    return {t for t in tokens if t not in stop and len(t) > 2}


def _overlap(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


_GENERIC_KW = {"open-source", "llm", "research", "product", "api", "education", "enterprise"}


def _shared_signal(a: set[str], b: set[str]) -> set[str]:
    return (a & b) - _GENERIC_KW


def cluster_posts(posts: list[dict[str, Any]], threshold: float = 0.25) -> list[dict[str, Any]]:
    """Group posts into clusters by curated-keyword overlap (fallback: text tokens)."""
    clusters: list[dict[str, Any]] = []
    for post in posts:
        curated = {k.lower() for k in (post.get("keywords") or [])}
        text_tokens = _normalize(post.get("text", ""))
        # Prefer curated keywords for matching; keep text tokens for titles only
        match_set = curated or text_tokens
        post_hash = hashlib.sha256(post["text"].encode()).hexdigest()[:16]
        post = {**post, "content_hash": post_hash, "token_set": match_set, "curated": curated}

        matched = None
        best = 0.0
        for cluster in clusters:
            shared = _shared_signal(curated, cluster.get("curated") or set())
            if shared:
                score = 1.0
            else:
                score = _overlap(match_set - _GENERIC_KW, cluster["token_set"] - _GENERIC_KW)
            if score > best and score >= threshold:
                best = score
                matched = cluster

        if matched is None:
            title_bits = list(post.get("keywords") or list(match_set)[:3])
            title = " ".join(t.title() for t in title_bits[:4]) or post["text"][:80]
            clusters.append(
                {
                    "canonical_title": title,
                    "posts": [post],
                    "token_set": set(match_set),
                    "curated": set(curated),
                    "keywords": sorted(match_set)[:12],
                }
            )
        else:
            matched["posts"].append(post)
            matched["token_set"] |= match_set
            matched["curated"] |= curated
            matched["keywords"] = sorted(matched["curated"] or matched["token_set"])[:12]

    return clusters
