import hashlib
import hmac
import json

import pytest

import web

PR = {
    "title": "Traducir foo_bar (WIP)!",
    "html_url": "https://github.com/a/b/pull/1",
    "user": {"login": "a-b"},
    "merged": False,
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(web, "TOKEN", "t")
    monkeypatch.setattr(web, "SECRET", "s")
    monkeypatch.setattr(web, "CHAT_ID", "1")
    sent = []
    monkeypatch.setattr(web, "send_message", lambda msg: sent.append(msg) or True)
    client = web.app.test_client()
    client.sent = sent
    return client


def post(client, payload, event="pull_request", secret=b"s"):
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
    return client.post(
        "/webhook",
        data=body,
        headers={"X-Hub-Signature-256": sig, "X-GitHub-Event": event},
    )


def test_opened_pr_is_announced(client):
    assert post(client, {"action": "opened", "pull_request": PR}).status_code == 200
    assert len(client.sent) == 1
    assert r"foo\_bar \(WIP\)\!" in client.sent[0]


def test_merged_pr_is_announced(client):
    pr = dict(PR, merged=True)
    post(client, {"action": "closed", "pull_request": pr})
    assert "Nuevo *merge*" in client.sent[0]


def test_ping_is_ignored(client):
    assert post(client, {"zen": "x"}, event="ping").status_code == 204
    assert client.sent == []


def test_closed_without_merge_is_ignored(client):
    post(client, {"action": "closed", "pull_request": PR})
    assert client.sent == []


def test_bad_signature_is_rejected(client):
    assert post(client, {"action": "opened", "pull_request": PR}, secret=b"x").status_code == 400
    assert client.sent == []
