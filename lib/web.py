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


# Lines of the `potodo` tree printed in the first <pre> block, e.g.:
#     ├── c-api/  63.16% done
#     │   ├── arg.po       63.0% translated  130/205, 59 fuzzy
RE_DIR = re.compile(r"^(?P<prefix>[│ ]*)[├└]── (?P<name>[^\s/]+)/\s+(?P<pct>\d+(?:\.\d+)?)% done")
RE_FILE = re.compile(
    r"^(?P<prefix>[│ ]*)[├└]── (?P<name>\S+)\.po\s+(?P<pct>\d+(?:\.\d+)?)% translated"
    r"\s+(?P<done>\d+)/(?P<total>\d+)"
)
RE_TOTAL = re.compile(r"(\d+(?:\.\d+)?)% done")
INDENT = 4  # characters per tree level
MISC = "misc"


def parse_progress(page: str) -> Optional[dict]:
    """Parse the progress page into {section: {"percentage": ..., file: {...}}}.

    Sections are the first-level directories of the tree; files at the top
    level go to "misc". "Completados" holds the number of finished files.
    """
    soup = BeautifulSoup(page, features="html.parser")
    pres = soup.find_all("pre")
    if len(pres) < 2:
        logger.warning("Unexpected progress page layout")
        return None

    lines = pres[0].text.split("\n")
    total = next((m for line in lines if (m := RE_TOTAL.search(line))), None)
    if total is None:
        logger.warning("Unexpected progress page layout")
        return None

    data: dict[str, dict] = {"TOTAL": {"percentage": total.group(1)}}
    stack: list[str] = []  # directories above the current line, root excluded
    for line in lines:
        if m := RE_DIR.match(line):
            level = len(m["prefix"]) // INDENT
            if level == 0:
                continue  # the root directory (e.g. "3.14/")
            stack = stack[: level - 1] + [m["name"]]
            if len(stack) == 1:
                data.setdefault(stack[0], {"percentage": m["pct"]})
        elif m := RE_FILE.match(line):
            level = len(m["prefix"]) // INDENT
            parents = stack[: level - 1]
            section = parents[0] if parents else MISC
            name = "/".join(parents[1:] + [m["name"]])
            entries = data.setdefault(section, {"percentage": "0"})
            entries[name] = {
                "entries": f"{m['done']} / {m['total']}",
                "percentage": m["pct"],
            }

    # The misc section has no percentage of its own: derive it from its files
    if MISC in data:
        files = [v for k, v in data[MISC].items() if k != "percentage"]
        done = sum(int(f["entries"].split(" / ")[0]) for f in files)
        count = sum(int(f["entries"].split(" / ")[1]) for f in files)
        data[MISC]["percentage"] = f"{100 * done / count:.2f}" if count else "0"

    # Completed files
    finished = [line for line in pres[1].text.split("\n") if line.endswith(":: 100%")]
    data["Completados"] = {"percentage": len(finished)}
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
