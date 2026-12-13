from __future__ import annotations

import logging
import time
from typing import Any, Optional

import httpx
from telegram.helpers import escape_markdown

logger = logging.getLogger(__name__)

TIMEOUT = 10
_cache: dict[tuple, tuple[float, httpx.Response]] = {}


def clean(s: Any) -> str:
    """Escape text for use in a MarkdownV2 message."""
    return escape_markdown(str(s), version=2)


def clean_url(url: str) -> str:
    """Escape a URL for use inside a MarkdownV2 link."""
    return escape_markdown(url, version=2, entity_type="text_link")


async def http_get(
    url: str, params: Optional[dict] = None, ttl: float = 0
) -> Optional[httpx.Response]:
    """GET a URL asynchronously.

    Returns the response, or None on any failure. Successful responses are
    cached for `ttl` seconds.
    """
    key = (url, tuple(sorted((params or {}).items())))
    hit = _cache.get(key)
    if ttl and hit and time.monotonic() - hit[0] < ttl:
        return hit[1]

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
            r = await client.get(url, params=params)
    except httpx.HTTPError as e:
        logger.warning("Request to %s failed: %r", url, e)
        return None
    if r.status_code != 200:
        logger.warning("Request to %s returned %s", url, r.status_code)
        return None

    if ttl:
        _cache[key] = (time.monotonic(), r)
    return r


def truncate_markdown(msg: str, notice: str, limit: int = 3000) -> str:
    """Cut a long message on a line boundary, keeping code fences balanced."""
    if len(msg) < limit:
        return msg
    lines = []
    size = 0
    for line in msg.split("\n"):
        size += len(line) + 1
        if size > limit:
            break
        lines.append(line)
    msg = "\n".join(lines)
    if msg.count("```") % 2:
        msg += "\n```"
    return f"{msg}\n\n{notice}"
