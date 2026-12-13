import requests

from lib.common import clean, clean_url

API_URL = "https://api.github.com/repos/python/python-docs-es/pulls"
PR_URL = "https://github.com/python/python-docs-es/pull"
TIMEOUT = 10


def _get(url, **params):
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f"WARNING: GitHub request failed: {e}")
        return None
    if r.status_code != 200:
        print(f"WARNING: GitHub returned {r.status_code}")
        return None
    return r.json()


# /prs
def get_prs():
    prs = _get(API_URL, state="open", per_page=100)
    if prs is None:
        return "No se pudo obtener la lista de PRs"
    message = "".join(
        f"\\- [{pr['number']}]({PR_URL}/{pr['number']}) {clean(pr['title'].strip())}\n"
        for pr in prs
    )
    return f"*Open PRs*\n{message}"


# /prs <ID>
def get_prs_details(pr_id):
    pr = _get(f"{API_URL}/{pr_id}")
    if pr is None:
        return f"PR *\\#{pr_id}* not found"
    login = pr["user"]["login"]
    return (
        f"\\#{pr['number']} *{clean(pr['title'])}* by "
        f"[{clean(login)}]({clean_url('https://github.com/' + login)})\n"
        f"Last update: {clean(pr['updated_at'])}\n"
        f"{clean(pr['html_url'])}\n"
    )
