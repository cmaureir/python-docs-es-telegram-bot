import configparser
import logging
from pprint import pprint

from emoji import emojize
from telegram import LinkPreviewOptions
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from lib.common import clean
from lib.ghub import get_prs, get_prs_details
from lib.web import get_progress, get_progress_details


async def control_test(update, context):
    chat_id = str(update.effective_chat.id).replace("-", "\-")
    pprint(update)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=f"It's working [123](https://google.de)\nID:{chat_id}",
        parse_mode=ParseMode.MARKDOWN_V2,
    )


async def control_tutoriales(update, context):
    pprint(update)
    tv = emojize(":tv:", language="alias")
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=(
            f"Video tutoriales {tv}:"
            "\n ▸ [Fork y primeros pasos](https://www.youtube.com/watch?v=OgJQJXrWuu0)"
            "\n ▸ [Creando un Pull\-request](https://www.youtube.com/watch?v=hbHNTIrxSzk)"
            "\n ▸ [Revisando Pull\-request](https://www.youtube.com/watch?v=uIaQMTuwtoU)"
            "\n ▸ [Revisando comentarios en un Pull\-request](https://www.youtube.com/watch?v=SH8HGBPASYY)"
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


def get_progress_message(update, context):
    try:
        arg = context.args[0]
    except IndexError:
        arg = ""

    if arg == "":
        msg = get_progress()
    elif arg == "help":
        msg = (
            "usage:"
            "\n\t/progress : to get a general summary"
            "\n\t/progress <section> : to get the details of the <section>"
        )
    else:
        msg = get_progress_details(arg)

    return msg


async def control_progress(update, context):
    msg = get_progress_message(update, context)
    # In case the message is too long
    if len(msg) >= 3000:
        new_msg = ""
        for i in msg.split("\n"):
            new_msg += i + "\n"
            if len(new_msg) > 3000:
                break
        msg = new_msg[:]
        msg += "\n```\n mensaje cortado debido a ser muy largo"
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=msg,
        parse_mode=ParseMode.MARKDOWN_V2,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


def get_prs_message(update, context):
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
        msg = get_prs()
    elif arg == "help":
        msg = update_msg
    else:
        try:
            msg = get_prs_details(int(arg))
        except:
            msg = f"Invalid Pull\-request ID: *{arg}*"

    return msg


async def control_prs(update, context):
    msg = get_prs_message(update, context)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=msg,
        parse_mode=ParseMode.MARKDOWN_V2,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def welcome(update, context):
    for new_user_obj in update.message.new_chat_members:
        chat_id = update.message.chat.id
        new_user = ""

        try:
            new_user = "@" + new_user_obj["username"]
        except Exception as e:
            new_user = new_user_obj["first_name"]
            print(e)

        party = emojize(":tada:", language="alias")
        confetti = emojize(":confetti_ball:", language="alias")
        urldocs = "https://python-docs-es.readthedocs.io/es/3.10/CONTRIBUTING.html"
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

    config = configparser.ConfigParser()
    config.read("config.ini")

    TOKEN = config["DEFAULT"]["Token"]

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("test", control_test))
    application.add_handler(CommandHandler("help", control_help))
    application.add_handler(CommandHandler("progress", control_progress))
    application.add_handler(CommandHandler("prs", control_prs))
    application.add_handler(CommandHandler("tutoriales", control_tutoriales))
    application.add_handler(
        MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome)
    )

    application.run_polling()
