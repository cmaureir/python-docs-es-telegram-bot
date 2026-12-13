from __future__ import annotations

import logging

from telegram import LinkPreviewOptions, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from lib import messages
from lib.common import truncate_markdown
from lib.config import get_setting
from lib.ghub import get_prs, get_prs_details, get_top
from lib.web import get_progress, get_progress_details

Context = ContextTypes.DEFAULT_TYPE


def first_arg(context: Context) -> str:
    """Return the first argument of a command, or an empty string."""
    return context.args[0] if context.args else ""


async def reply(update: Update, context: Context, text: str) -> None:
    """Send a MarkdownV2 message to the chat, cutting it if it is too long."""
    if update.effective_chat is None:
        return
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=truncate_markdown(text, messages.truncated()),
        parse_mode=ParseMode.MARKDOWN_V2,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def control_help(update: Update, context: Context) -> None:
    await reply(update, context, messages.help_text())


async def control_tutoriales(update: Update, context: Context) -> None:
    await reply(update, context, messages.tutorials())


async def control_progress(update: Update, context: Context) -> None:
    arg = first_arg(context)
    if arg == "":
        msg = await get_progress()
    elif arg == "help":
        msg = messages.progress_usage()
    else:
        msg = await get_progress_details(arg)
    await reply(update, context, msg)


async def control_prs(update: Update, context: Context) -> None:
    arg = first_arg(context)
    if arg == "":
        msg = await get_prs()
    elif arg == "help":
        msg = messages.prs_usage()
    else:
        try:
            msg = await get_prs_details(int(arg))
        except ValueError:
            msg = messages.invalid_pr_id(arg)
    await reply(update, context, msg)


async def control_top(update: Update, context: Context) -> None:
    await reply(update, context, await get_top())


async def welcome(update: Update, context: Context) -> None:
    message = update.message
    if message is None:
        return
    for member in message.new_chat_members:
        await context.bot.send_message(
            chat_id=message.chat.id,
            text=messages.welcome(member.username, member.full_name),
            parse_mode=ParseMode.HTML,
        )


def build_application(token: str) -> Application:
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("help", control_help))
    application.add_handler(CommandHandler("progress", control_progress))
    application.add_handler(CommandHandler("prs", control_prs))
    application.add_handler(CommandHandler("top", control_top))
    application.add_handler(CommandHandler("tutoriales", control_tutoriales))
    application.add_handler(
        MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome)
    )
    return application


if __name__ == "__main__":
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
    )
    # httpx logs every request URL, which includes the bot token
    logging.getLogger("httpx").setLevel(logging.WARNING)

    TOKEN = get_setting("Token", "BOT_TOKEN")
    if not TOKEN:
        raise SystemExit("Missing bot token: set BOT_TOKEN or Token in config.ini")

    build_application(TOKEN).run_polling()
