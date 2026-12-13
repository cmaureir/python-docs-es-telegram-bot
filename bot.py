import html
import logging

from emoji import emojize
from telegram import LinkPreviewOptions
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from lib.common import clean
from lib.config import DOCS_URL, get_setting
from lib.ghub import get_prs, get_prs_details
from lib.web import get_progress, get_progress_details


async def control_tutoriales(update, context):
    tv = emojize(":tv:", language="alias")
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=(
            f"Video tutoriales {tv}:"
            "\n ▸ [Fork y primeros pasos](https://www.youtube.com/watch?v=OgJQJXrWuu0)"
            "\n ▸ [Creando un Pull\\-request](https://www.youtube.com/watch?v=hbHNTIrxSzk)"
            "\n ▸ [Revisando Pull\\-request](https://www.youtube.com/watch?v=uIaQMTuwtoU)"
            "\n ▸ [Revisando comentarios en un Pull\\-request](https://www.youtube.com/watch?v=SH8HGBPASYY)"
        ),
        parse_mode=ParseMode.MARKDOWN_V2,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def control_help(update, context):
    msg = (
        "Usage:"
        "\n\t/progress : resumen general"
        "\n\t/progress <section> : resumen de una <section>\n"
        "\n\t/prs : lista de todos los PRs abiertos"
        "\n\t/prs <ID> : detalles de un PR determinado por <ID>"
        "\n\t/tutoriales : lista de video tutoriales"
    )
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=clean(msg),
        parse_mode=ParseMode.MARKDOWN_V2,
    )


async def get_progress_message(update, context):
    try:
        arg = context.args[0]
    except IndexError:
        arg = ""

    if arg == "":
        msg = await get_progress()
    elif arg == "help":
        msg = clean(
            "usage:"
            "\n\t/progress : to get a general summary"
            "\n\t/progress <section> : to get the details of the <section>"
        )
    else:
        msg = await get_progress_details(arg)

    return msg


async def control_progress(update, context):
    msg = await get_progress_message(update, context)
    # In case the message is too long, cut on a line boundary and keep
    # the code fence balanced
    if len(msg) >= 3000:
        lines = []
        size = 0
        for line in msg.split("\n"):
            size += len(line) + 1
            if size > 3000:
                break
            lines.append(line)
        msg = "\n".join(lines)
        if msg.count("```") % 2:
            msg += "\n```"
        msg += "\n\nmensaje cortado debido a ser muy largo"
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=msg,
        parse_mode=ParseMode.MARKDOWN_V2,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def get_prs_message(update, context):
    update_msg = (
        "Usage:"
        "\n\t/prs : to get a list of the open PRs"
        "\n\t/prs <ID> : to get the details of the Pull-request <ID>"
    )
    try:
        arg = context.args[0]
    except IndexError:
        arg = ""

    if arg == "":
        msg = await get_prs()
    elif arg == "help":
        msg = clean(update_msg)
    else:
        try:
            msg = await get_prs_details(int(arg))
        except ValueError:
            msg = f"Invalid Pull\\-request ID: *{clean(arg)}*"

    return msg


async def control_prs(update, context):
    msg = await get_prs_message(update, context)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=msg,
        parse_mode=ParseMode.MARKDOWN_V2,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def welcome(update, context):
    for new_user_obj in update.message.new_chat_members:
        chat_id = update.message.chat.id
        if new_user_obj.username:
            new_user = "@" + new_user_obj.username
        else:
            new_user = html.escape(new_user_obj.full_name)

        party = emojize(":tada:", language="alias")
        confetti = emojize(":confetti_ball:", language="alias")
        urldocs = f"{DOCS_URL}/CONTRIBUTING.html"
        msg = (
            f"Yay! se nos une una nueva persona al grupo {party}\n"
            f"{new_user} recuerda mirar la página para comenzar: {urldocs}\n"
            f"y espera la bienvenida de los miembros actuales! {confetti}"
        )

        await context.bot.send_message(chat_id=chat_id, text=msg, parse_mode=ParseMode.HTML)


if __name__ == "__main__":
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
    )

    # httpx logs every request URL, which includes the bot token
    logging.getLogger("httpx").setLevel(logging.WARNING)

    TOKEN = get_setting("Token", "BOT_TOKEN")
    if not TOKEN:
        raise SystemExit("Missing bot token: set BOT_TOKEN or Token in config.ini")

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("help", control_help))
    application.add_handler(CommandHandler("progress", control_progress))
    application.add_handler(CommandHandler("prs", control_prs))
    application.add_handler(CommandHandler("tutoriales", control_tutoriales))
    application.add_handler(
        MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome)
    )

    application.run_polling()
