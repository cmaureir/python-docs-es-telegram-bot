import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from lib import common, ghub
from lib import web as progress

FIXTURE = Path(__file__).parent / "fixtures" / "progress.html"


def fake_get(payload):
    async def _get(url, params=None, ttl=0):
        return None if payload is None else SimpleNamespace(json=lambda: payload)
    return _get


def test_clean_escapes_reserved_characters():
    assert common.clean("A_b [x]! (1.0)") == r"A\_b \[x\]\! \(1\.0\)"


def test_clean_url_escapes_parenthesis():
    assert common.clean_url("https://x/a_(b)") == r"https://x/a_(b\)"


def test_parse_progress():
    data = progress.parse_progress(FIXTURE.read_text())
    assert list(data) == ["TOTAL", "misc", "c-api", "cpython", "whatsnew", "Completados"]
    assert data["TOTAL"]["percentage"] == "70.15"
    assert data["c-api"]["percentage"] == "63.16"
    assert data["c-api"]["allocation"] == {"entries": "4 / 31", "percentage": "12.0"}
    # Files at the top level are grouped as "misc", with a derived percentage
    assert data["misc"]["bugs"]["entries"] == "27 / 30"
    assert data["misc"]["percentage"] == "82.50"
    # Nested directories belong to their first-level section
    assert "Lib/test/fuzzy" in data["cpython"]
    assert data["whatsnew"]["3.2"]["entries"] == "574 / 576"
    # Only files at 100% count as completed
    assert data["Completados"]["percentage"] == 2


def test_parse_progress_unexpected_layout():
    assert progress.parse_progress("<p>nothing</p>") is None


def test_progress_commands(monkeypatch):
    data = progress.parse_progress(FIXTURE.read_text())

    async def fake_data():
        return data

    monkeypatch.setattr(progress, "get_progress_data", fake_data)
    assert "Archivos completados: 2" in asyncio.run(progress.get_progress())
    assert "allocation" in asyncio.run(progress.get_progress_details("c-api"))
    assert "no encontrada" in asyncio.run(progress.get_progress_details("Completados"))
    assert "no encontrada" in asyncio.run(progress.get_progress_details("nope"))


def test_progress_commands_when_unavailable(monkeypatch):
    async def fake_data():
        return None

    monkeypatch.setattr(progress, "get_progress_data", fake_data)
    assert "No se pudo" in asyncio.run(progress.get_progress())
    assert "No se pudo" in asyncio.run(progress.get_progress_details("x"))


def test_get_prs(monkeypatch):
    prs = [{"number": 7, "title": " Fix_it! ", "html_url": "https://github.com/python/python-docs-es/pull/7"}]
    monkeypatch.setattr(ghub, "http_get", fake_get(prs))
    msg = asyncio.run(ghub.get_prs())
    assert r"[7](https://github.com/python/python-docs-es/pull/7) Fix\_it\!" in msg


def test_get_prs_failure(monkeypatch):
    monkeypatch.setattr(ghub, "http_get", fake_get(None))
    assert "No se pudo" in asyncio.run(ghub.get_prs())
    assert "no encontrado" in asyncio.run(ghub.get_prs_details(1))


def test_get_prs_details(monkeypatch):
    pr = {
        "number": 7, "title": "T", "user": {"login": "a-b"},
        "updated_at": "2020-01-01", "html_url": "https://x/y",
    }
    monkeypatch.setattr(ghub, "http_get", fake_get(pr))
    msg = asyncio.run(ghub.get_prs_details(7))
    assert r"\#7 *T* por [a\-b](https://github.com/a-b)" in msg


def test_truncate_short_message_is_unchanged():
    assert common.truncate_markdown("hola", "nota") == "hola"


def test_truncate_closes_code_fence():
    msg = "```\n" + "".join(f"line {i}\n" for i in range(1000)) + "```"
    out = common.truncate_markdown(msg, "nota", limit=200)
    assert len(out) < 300
    assert out.count("```") % 2 == 0
    assert out.endswith("\n\nnota")


def test_rank_authors():
    items = [{"user": {"login": l}} for l in ["b", "a", "b", "c", "a", "b"]]
    assert ghub.rank_authors(items, size=2) == [("b", 3), ("a", 2)]


def test_get_top(monkeypatch):
    queries = []

    async def _get(url, params=None, ttl=0):
        queries.append(params["q"])
        items = [{"user": {"login": l}} for l in ["ana", "ana", "luis"]]
        return SimpleNamespace(json=lambda: {"items": items})

    monkeypatch.setattr(ghub, "http_get", _get)
    now = datetime(2026, 3, 15, tzinfo=timezone.utc)
    msg = asyncio.run(ghub.get_top(now))
    assert queries == ["repo:python/python-docs-es is:pr is:merged merged:>=2026-03-01"]
    assert "Top de marzo 2026" in msg
    assert msg.index("ana") < msg.index("luis")


def test_get_top_empty_and_failure(monkeypatch):
    async def empty(url, params=None, ttl=0):
        return SimpleNamespace(json=lambda: {"items": []})

    now = datetime(2026, 3, 15, tzinfo=timezone.utc)
    monkeypatch.setattr(ghub, "http_get", empty)
    assert "Aún no hay" in asyncio.run(ghub.get_top(now))
    monkeypatch.setattr(ghub, "http_get", fake_get(None))
    assert "No se pudo" in asyncio.run(ghub.get_top(now))


def test_http_get_caches(monkeypatch):
    calls = []

    class Client:
        def __init__(self, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass
        async def get(self, url, params=None):
            calls.append(url)
            return SimpleNamespace(status_code=200)

    monkeypatch.setattr(common.httpx, "AsyncClient", Client)
    common._cache.clear()
    for _ in range(2):
        assert asyncio.run(common.http_get("https://x", ttl=60)) is not None
    assert len(calls) == 1
