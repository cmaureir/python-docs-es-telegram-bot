from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Optional

from lib import messages
from lib.common import http_get

REPO = "python/python-docs-es"
API_URL = f"https://api.github.com/repos/{REPO}/pulls"
SEARCH_URL = "https://api.github.com/search/issues"
CACHE_TTL = 60
TOP_CACHE_TTL = 300
TOP_SIZE = 10
MAX_SEARCH_PAGES = 5  # 100 results each


async def _get_json(url: str, ttl: float = CACHE_TTL, **params: Any) -> Optional[Any]:
    r = await http_get(url, params=params, ttl=ttl)
    return r.json() if r else None


# /prs
async def get_prs() -> str:
    prs = await _get_json(API_URL, state="open", per_page=100)
    if prs is None:
        return messages.prs_unavailable()
    return messages.prs_list(
        [(pr["number"], pr["title"], pr["html_url"]) for pr in prs]
    )


# /prs <ID>
async def get_prs_details(pr_id: int) -> str:
    pr = await _get_json(f"{API_URL}/{pr_id}")
    if pr is None:
        return messages.pr_not_found(pr_id)
    return messages.pr_details(
        pr["number"], pr["title"], pr["user"]["login"], pr["updated_at"], pr["html_url"]
    )


def rank_authors(items: list[dict], size: int = TOP_SIZE) -> list[tuple[str, int]]:
    """Count PRs per author; ties are broken alphabetically."""
    counts = Counter(item["user"]["login"] for item in items)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:size]


# /top
async def get_top(now: Optional[datetime] = None) -> str:
    now = now or datetime.now(timezone.utc)
    query = f"repo:{REPO} is:pr is:merged merged:>={now:%Y-%m}-01"

    items: list[dict] = []
    for page in range(1, MAX_SEARCH_PAGES + 1):
        result = await _get_json(
            SEARCH_URL, ttl=TOP_CACHE_TTL, q=query, per_page=100, page=page
        )
        if result is None:
            if page == 1:
                return messages.top_unavailable()
            break
        items.extend(result["items"])
        if len(result["items"]) < 100:
            break

    if not items:
        return messages.top_empty(now.month)
    return messages.top(rank_authors(items), now.month, now.year)
