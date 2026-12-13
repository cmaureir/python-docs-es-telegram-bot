import hashlib
import hmac
import json
import urllib.parse

import requests
from emoji import emojize
from flask import Flask, Response, abort, request
from telegram.helpers import escape_markdown

from lib.config import DOCS_URL, get_setting

app = Flask(__name__)

TOKEN = get_setting("arigato", "WEBHOOK_BOT_TOKEN")
SECRET = get_setting("shhh", "WEBHOOK_SECRET")
CHAT_ID = get_setting("donde", "WEBHOOK_CHAT_ID")


def esc(text):
    return escape_markdown(str(text), version=2)


def esc_url(url):
    return escape_markdown(url, version=2, entity_type="text_link")


def opened_pr_msg(pr):
    mega = emojize(":mega:", language="alias")
    relax = emojize(":relaxed:", language="alias")
    login = pr["user"]["login"]
    msg = (
        f"Nuevo *Pull\\-Request*\\! {mega}\n"
        f"\\-\\> [{esc(pr['title'])}]({esc_url(pr['html_url'])})\n"
        f"Gracias [{esc(login)}]({esc_url('https://github.com/' + login)}) {relax}"
    )
    return msg


def merged_pr_msg(pr):
    docs_url = f"{DOCS_URL}/CONTRIBUTING.html"
    twit_msg = (
        f"Acabo de contribuir a Python con una traducción al español"
        f" del archivo: {pr['html_url']} #PythonDocsEs ¡Únete a la iniciativa! {docs_url}"
    )
    base_url = "https://twitter.com/intent/tweet?text="
    url_twit = f"{base_url}{urllib.parse.quote(twit_msg)}"
    clap = emojize(":clap:", language="alias")
    tada = emojize(":tada:", language="alias")
    login = pr["user"]["login"]
    msg = (
        f"Nuevo *merge*\\! {tada}{tada}{tada}\n"
        f"\\-\\> [{esc(pr['title'])}]({esc_url(pr['html_url'])})\n"
        f"Gracias [{esc(login)}]({esc_url('https://github.com/' + login)}) "
        f"{clap}{clap}{clap} "
        f"puedes [compartirlo en Twitter\\!]({esc_url(url_twit)})"
    )
    return msg


def process_data(data):
    action = data.get("action")
    pr = data.get("pull_request")
    if not pr:
        return ""
    try:
        if action == "opened" and not pr["merged"]:
            return opened_pr_msg(pr)
        elif action == "closed" and pr["merged"]:
            return merged_pr_msg(pr)
    except Exception as e:
        print("Unexpected exception", repr(e))
    return ""


def send_message(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": msg,
        "parse_mode": "MarkdownV2",
        "link_preview_options": json.dumps({"is_disabled": True}),
    }
    try:
        r = requests.post(url, data, timeout=10)
    except requests.RequestException as e:
        print("Telegram request failed:", repr(e))
        return False
    if not r.ok:
        print("Telegram error:", r.status_code, r.text)
    return r.ok


@app.route("/webhook", methods=["POST"])
def respond():
    if not (TOKEN and SECRET and CHAT_ID):
        abort(500, "Webhook is not configured")

    signature = request.headers.get("X-Hub-Signature-256")
    if not signature or not signature.startswith("sha256="):
        abort(400, "X-Hub-Signature-256 required")

    digest = hmac.new(SECRET.encode("utf-8"), request.data, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(signature, f"sha256={digest}"):
        abort(400, "Invalid Signature")

    # Only pull_request events are relevant (ignore e.g. "ping")
    if request.headers.get("X-GitHub-Event") != "pull_request":
        return Response(status=204)

    msg = process_data(request.get_json(force=True, silent=True) or {})
    if msg:
        send_message(msg)

    return Response(status=200)


if __name__ == "__main__":
    if TOKEN and SECRET and CHAT_ID:
        app.run()
    else:
        print("Error: problem with the configuration")
