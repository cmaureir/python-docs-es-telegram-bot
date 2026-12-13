import logging
import time

import httpx
from telegram.helpers import escape_markdown

logger = logging.getLogger(__name__)

TIMEOUT = 10
_cache = {}


def clean(s):
    """Escape text for use in a MarkdownV2 message."""
    return escape_markdown(str(s), version=2)


def clean_url(url):
    """Escape a URL for use inside a MarkdownV2 link."""
    return escape_markdown(url, version=2, entity_type="text_link")


async def http_get(url, params=None, ttl=0):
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
