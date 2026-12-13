import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from telegram.constants import ParseMode

import bot


def make_context(*args):
    return SimpleNamespace(args=list(args), bot=SimpleNamespace(send_message=AsyncMock()))


def make_update(chat_id=42):
    return SimpleNamespace(effective_chat=SimpleNamespace(id=chat_id))


def run(handler, *args):
    update, context = make_update(), make_context(*args)
    asyncio.run(handler(update, context))
    kwargs = context.bot.send_message.call_args.kwargs
    return context.bot.send_message, kwargs


def patch_async(monkeypatch, name, result):
    mock = AsyncMock(return_value=result)
    monkeypatch.setattr(bot, name, mock)
    return mock


def test_help_is_sent_as_markdown():
    send, kwargs = run(bot.control_help)
    assert kwargs["chat_id"] == 42
    assert kwargs["parse_mode"] == ParseMode.MARKDOWN_V2
    assert kwargs["link_preview_options"].is_disabled
    assert "/top" in kwargs["text"]


def test_tutoriales_lists_links():
    _, kwargs = run(bot.control_tutoriales)
    assert kwargs["text"].count("youtube.com") == 4


def test_progress_without_args(monkeypatch):
    mock = patch_async(monkeypatch, "get_progress", "resumen")
    _, kwargs = run(bot.control_progress)
    mock.assert_awaited_once()
    assert kwargs["text"] == "resumen"


def test_progress_with_section(monkeypatch):
    mock = patch_async(monkeypatch, "get_progress_details", "detalle")
    _, kwargs = run(bot.control_progress, "c-api")
    mock.assert_awaited_once_with("c-api")
    assert kwargs["text"] == "detalle"


def test_progress_help_does_not_fetch(monkeypatch):
    mock = patch_async(monkeypatch, "get_progress", "x")
    _, kwargs = run(bot.control_progress, "help")
    mock.assert_not_awaited()
    assert "Uso" in kwargs["text"]


def test_long_progress_is_truncated(monkeypatch):
    long_msg = "```\n" + "x" * 50 + "\n" * 1 + ("fila de la tabla\n" * 400) + "```"
    patch_async(monkeypatch, "get_progress", long_msg)
    _, kwargs = run(bot.control_progress)
    assert len(kwargs["text"]) < 3200
    assert kwargs["text"].count("```") % 2 == 0
    assert "mensaje cortado" in kwargs["text"]


def test_prs_list_and_details(monkeypatch):
    patch_async(monkeypatch, "get_prs", "lista")
    details = patch_async(monkeypatch, "get_prs_details", "detalle")
    assert run(bot.control_prs)[1]["text"] == "lista"
    assert run(bot.control_prs, "12")[1]["text"] == "detalle"
    details.assert_awaited_once_with(12)


def test_prs_invalid_id_is_escaped(monkeypatch):
    mock = patch_async(monkeypatch, "get_prs_details", "x")
    _, kwargs = run(bot.control_prs, "1.5")
    mock.assert_not_awaited()
    assert "inválido" in kwargs["text"]
    assert r"1\.5" in kwargs["text"]


def test_prs_help_does_not_fetch(monkeypatch):
    mock = patch_async(monkeypatch, "get_prs", "x")
    _, kwargs = run(bot.control_prs, "help")
    mock.assert_not_awaited()
    assert "Uso" in kwargs["text"]


def test_top(monkeypatch):
    patch_async(monkeypatch, "get_top", "ranking")
    assert run(bot.control_top)[1]["text"] == "ranking"


def test_welcome_greets_every_new_member():
    members = [
        SimpleNamespace(username="ana", full_name="Ana"),
        SimpleNamespace(username=None, full_name="<b>Luis"),
    ]
    update = SimpleNamespace(
        message=SimpleNamespace(new_chat_members=members, chat=SimpleNamespace(id=7))
    )
    context = make_context()
    asyncio.run(bot.welcome(update, context))
    calls = context.bot.send_message.call_args_list
    assert len(calls) == 2
    assert "@ana" in calls[0].kwargs["text"]
    assert "&lt;b&gt;Luis" in calls[1].kwargs["text"]
    assert calls[0].kwargs["parse_mode"] == ParseMode.HTML


def test_application_registers_commands():
    application = bot.build_application("1:token")
    commands = {
        c for h in application.handlers[0] if hasattr(h, "commands") for c in h.commands
    }
    assert commands == {"help", "progress", "prs", "top", "tutoriales"}
