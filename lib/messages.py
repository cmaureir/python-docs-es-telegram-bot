"""User-facing texts (in Spanish).

Functions returning MarkdownV2 text escape every dynamic value, so callers
can send the result as is with ``ParseMode.MARKDOWN_V2``. The welcome message
is the exception: it is HTML.
"""
from __future__ import annotations

import html

from emoji import emojize

from lib.common import clean, clean_url
from lib.config import DOCS_URL

CONTRIBUTING_URL = f"{DOCS_URL}/CONTRIBUTING.html"

MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)

TUTORIALS = (
    ("Fork y primeros pasos", "https://www.youtube.com/watch?v=OgJQJXrWuu0"),
    ("Creando un Pull-request", "https://www.youtube.com/watch?v=hbHNTIrxSzk"),
    ("Revisando Pull-request", "https://www.youtube.com/watch?v=uIaQMTuwtoU"),
    (
        "Revisando comentarios en un Pull-request",
        "https://www.youtube.com/watch?v=SH8HGBPASYY",
    ),
)


def _e(name: str) -> str:
    return emojize(f":{name}:", language="alias")


# Generic -------------------------------------------------------------------

def truncated() -> str:
    return clean("mensaje cortado debido a ser muy largo")


def help_text() -> str:
    return clean(
        "Uso:"
        "\n\t/progress : resumen general"
        "\n\t/progress <sección> : resumen de una <sección>"
        "\n\t/prs : lista de todos los PRs abiertos"
        "\n\t/prs <ID> : detalles de un PR determinado por <ID>"
        "\n\t/top : quienes más han contribuido este mes"
        "\n\t/tutoriales : lista de video tutoriales"
    )


def tutorials() -> str:
    links = "".join(
        f"\n ▸ [{clean(title)}]({clean_url(url)})" for title, url in TUTORIALS
    )
    return f"Video tutoriales {_e('tv')}:{links}"


# /progress -----------------------------------------------------------------

def progress_usage() -> str:
    return clean(
        "Uso:"
        "\n\t/progress : resumen general"
        "\n\t/progress <sección> : detalles de la <sección>"
    )


def progress_unavailable() -> str:
    return clean("No se pudo obtener el progreso")


def progress_summary(table: str, completed: int) -> str:
    return (
        f"*Progreso*\n```\n{clean(table)}\n```"
        f"\nArchivos completados: {completed}"
    )


def progress_section(title: str, percentage: str, table: str) -> str:
    return f"Sección *{clean(title)}* {clean(percentage)}%\n```\n{clean(table)}\n```"


def section_not_found(title: str) -> str:
    return f"Sección *{clean(title)}* no encontrada"


# /prs ----------------------------------------------------------------------

def prs_usage() -> str:
    return clean(
        "Uso:"
        "\n\t/prs : lista de los PRs abiertos"
        "\n\t/prs <ID> : detalles del Pull-request <ID>"
    )


def prs_unavailable() -> str:
    return clean("No se pudo obtener la lista de PRs")


def prs_list(prs: list[tuple[int, str, str]]) -> str:
    """`prs` holds (number, title, url) tuples."""
    lines = "".join(
        f"\n\\- [{number}]({clean_url(url)}) {clean(title.strip())}"
        for number, title, url in prs
    )
    return f"*PRs abiertos*{lines}\n"


def pr_details(number: int, title: str, login: str, updated_at: str, url: str) -> str:
    profile = clean_url(f"https://github.com/{login}")
    return (
        f"\\#{number} *{clean(title)}* por [{clean(login)}]({profile})\n"
        f"Última actualización: {clean(updated_at)}\n"
        f"{clean(url)}\n"
    )


def pr_not_found(pr_id: int | str) -> str:
    return f"PR *\\#{pr_id}* no encontrado"


def invalid_pr_id(arg: str) -> str:
    return f"ID de Pull\\-request inválido: *{clean(arg)}*"


# /top ----------------------------------------------------------------------

def top_unavailable() -> str:
    return clean("No se pudo obtener la lista de contribuciones")


def top_empty(month: int) -> str:
    return clean(f"Aún no hay PRs integrados en {MONTHS[month - 1]}")


def top(ranking: list[tuple[str, int]], month: int, year: int) -> str:
    medals = {1: _e("1st_place_medal"), 2: _e("2nd_place_medal"), 3: _e("3rd_place_medal")}
    lines = "".join(
        f"\n{medals.get(pos, clean(str(pos) + '.'))} "
        f"[{clean(login)}]({clean_url('https://github.com/' + login)}) "
        f"\\- {count}"
        for pos, (login, count) in enumerate(ranking, start=1)
    )
    title = clean(f"Top de {MONTHS[month - 1]} {year}")
    return f"*{title}* {_e('trophy')}\n{clean('PRs integrados')}:{lines}"


# Welcome (HTML) --------------------------------------------------------------

def welcome(username: str | None, full_name: str) -> str:
    user = f"@{username}" if username else html.escape(full_name)
    return (
        f"Yay! se nos une una nueva persona al grupo {_e('tada')}\n"
        f"{user} recuerda mirar la página para comenzar: {CONTRIBUTING_URL}\n"
        f"y espera la bienvenida de los miembros actuales! {_e('confetti_ball')}"
    )


# Webhook ---------------------------------------------------------------------

def webhook_opened(title: str, url: str, login: str) -> str:
    return (
        f"Nuevo *Pull\\-Request*\\! {_e('mega')}\n"
        f"\\-\\> [{clean(title)}]({clean_url(url)})\n"
        f"Gracias [{clean(login)}]({clean_url('https://github.com/' + login)}) "
        f"{_e('relaxed')}"
    )


def webhook_merged(title: str, url: str, login: str, share_url: str) -> str:
    tada, clap = _e("tada"), _e("clap")
    return (
        f"Nuevo *merge*\\! {tada}{tada}{tada}\n"
        f"\\-\\> [{clean(title)}]({clean_url(url)})\n"
        f"Gracias [{clean(login)}]({clean_url('https://github.com/' + login)}) "
        f"{clap}{clap}{clap} "
        f"puedes [compartirlo en Twitter\\!]({clean_url(share_url)})"
    )
