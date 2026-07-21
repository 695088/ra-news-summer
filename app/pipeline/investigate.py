"""Investigation stub — primary vs secondary weight + context notes."""

from __future__ import annotations

from typing import Any

from app.pipeline.crawl_x import SAMPLE_ACCOUNTS

_TIER = {a["handle"]: a["tier"] for a in SAMPLE_ACCOUNTS}


def investigate(clusters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for cluster in clusters:
        primary = 0
        secondary = 0
        handles: list[str] = []
        for post in cluster["posts"]:
            handle = post["handle"]
            handles.append(handle)
            tier = _TIER.get(handle, "secondary")
            post["tier"] = tier
            if tier == "primary":
                primary += 1
            else:
                secondary += 1

        notes = (
            f"Primary sources: {primary}; secondary: {secondary}. "
            f"Handles: {', '.join(sorted(set(handles)))}."
        )
        enriched.append(
            {
                **cluster,
                "primary_count": primary,
                "secondary_count": secondary,
                "source_count": len(cluster["posts"]),
                "context_notes": notes,
            }
        )
    return enriched
