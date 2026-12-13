from __future__ import annotations

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

from lib import messages
from lib.common import http_get
from lib.config import DOCS_URL

PROGRESS_URL = f"{DOCS_URL}/progress.html"
CACHE_TTL = 300

logger = logging.getLogger(__name__)


async def get_progress_data() -> Optional[dict]:
    r = await http_get(PROGRESS_URL, ttl=CACHE_TTL)
    if r is None or not r.text:
        return None
    return parse_progress(r.text)


def parse_progress(page: str) -> Optional[dict]:
    data: dict[str, dict] = {}
    soup = BeautifulSoup(page, features="html.parser")
    # Get the first <pre> section
    pres = soup.find_all("pre")
    if len(pres) < 2:
        logger.warning("Unexpected progress page layout")
        return None
    div = pres[0]
    lines = [i for i in div.text.split("\n") if i]

    # Regular expressions
    re_percentage = re.compile(r"(\d+(?:\.\d+)?)%")
    re_title = re.compile(r"# (.*) \(")
    re_filename = re.compile(r"- (.*)\.po")
    re_entries = re.compile(r" (\d+\s{1,}/\s{1,}\d+) \(")

    title = None
    for line in lines:
        percentage = "0"
        if percentage_search := re_percentage.search(line):
            percentage = percentage_search.group(1)

        if line.startswith("#"):
            title = ""
            if title_search := re_title.search(line):
                title = title_search.group(1).strip()
            if not title:
                title = "misc"
            if title not in data:
                data[title] = {"percentage": percentage}

        elif line.startswith("-") and title is not None:
            filename = ""
            entries = ""
            if filename_search := re_filename.search(line):
                filename = filename_search.group(1).strip()
            if entries_search := re_entries.search(line):
                entries = entries_search.group(1).strip()

            if filename not in data[title]:
                data[title][filename] = {"entries": entries,
                                         "percentage": percentage}

    # Completed files
    div = pres[1]
    lines = [i for i in div.text.split("\n") if i]
    data["Completados"] = {"percentage": len(lines) - 1}
    return data


# /progress
async def get_progress() -> str:
    data = await get_progress_data()
    if not data:
        return messages.progress_unavailable()
    length = max(len(i) for i in data.keys()) + 1
    table = "".join(
        f"{key:<{length}}: ({value['percentage']:>5}%)\n"
        for key, value in data.items()
        if key != "Completados"
    )
    return messages.progress_summary(table, data["Completados"]["percentage"])


# /progress <section>
async def get_progress_details(title: str) -> str:
    data = await get_progress_data()
    if data is None:
        return messages.progress_unavailable()
    if title == "Completados" or title not in data:
        return messages.section_not_found(title)

    length = max(len(i) for i in data[title].keys()) + 3  # includes "percentage"
    table = "".join(
        f"{key:<{length}}: {value['entries']:>9} ({value['percentage']:>5}%)\n"
        for key, value in data[title].items()
        if key != "percentage"
    )
    return messages.progress_section(title, data[title]["percentage"], table)
