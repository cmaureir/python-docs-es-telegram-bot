from __future__ import annotations

import hashlib
import hmac
import json
import urllib.parse

import requests
from flask import Flask, Response, abort, request

from lib import messages
from lib.config import get_setting

app = Flask(__name__)

TOKEN = get_setting("arigato", "WEBHOOK_BOT_TOKEN")
SECRET = get_setting("shhh", "WEBHOOK_SECRET")
CHAT_ID = get_setting("donde", "WEBHOOK_CHAT_ID")


def share_url(pr: dict) -> str:
    text = (
        "Acabo de contribuir a Python con una traducción al español"
        f" del archivo: {pr['html_url']} #PythonDocsEs ¡Únete a la iniciativa! "
        f"{messages.CONTRIBUTING_URL}"
    )
    return f"https://twitter.com/intent/tweet?text={urllib.parse.quote(text)}"


def opened_pr_msg(pr: dict) -> str:
    return messages.webhook_opened(pr["title"], pr["html_url"], pr["user"]["login"])


def merged_pr_msg(pr: dict) -> str:
    return messages.webhook_merged(
        pr["title"], pr["html_url"], pr["user"]["login"], share_url(pr)
    )


def process_data(data: dict) -> str:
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


def send_message(msg: str) -> bool:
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
def respond() -> Response:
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
