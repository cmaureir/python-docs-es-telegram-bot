# Python Docs Es Bot

Telegram Bot for the [python-docs-es](https://github.com/python/python-docs-es)
group, which is behind the effort of translating the official Python
documentation to Spanish.

## Usage

* `/progress` to get a general summary of the Translation progress.
* `/progress <section>` to get details of the specific 'section'.
  (e.g.: `/progress c-api`)

* `/top` to see who has contributed the most merged Pull-requests this month.

* `/prs` to get a list of all the open Pull-requests
* `/prs <ID>` get details of the specific Pull-request 'ID'
  (e.g.: `/prs 292`)

## Data source

* The `/progress` command query the website: https://python-docs-es.readthedocs.io/es/3.14/progress.html
* The `/prs` and `/top` commands query the PRs from the repository: https://github.com/python/python-docs-es/pulls

## Setup

Requires Python 3.8 or later.

```
pip install -r requirements.txt
```

Settings are read from environment variables, falling back to `config.ini`
(or the file given in `BOT_CONFIG`):

| `config.ini` key | Environment variable | Used by |
|------------------|----------------------|---------|
| `Token`          | `BOT_TOKEN`          | `bot.py` |
| `arigato`        | `WEBHOOK_BOT_TOKEN`  | `web.py` (bot token) |
| `shhh`           | `WEBHOOK_SECRET`     | `web.py` (GitHub webhook secret) |
| `donde`          | `WEBHOOK_CHAT_ID`    | `web.py` (destination chat) |

Run the bot with `python bot.py`. The GitHub webhook receiver (`web.py`,
endpoint `/webhook`) verifies the `X-Hub-Signature-256` header; run it behind
a production WSGI server such as gunicorn (`run-web.sh` uses the Flask
development server).

## Tests

```
pip install -r requirements-dev.txt
pytest
```
