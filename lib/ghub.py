from lib.common import clean, clean_url, http_get

API_URL = "https://api.github.com/repos/python/python-docs-es/pulls"
PR_URL = "https://github.com/python/python-docs-es/pull"
CACHE_TTL = 60


async def _get_json(url, **params):
    r = await http_get(url, params=params, ttl=CACHE_TTL)
    return r.json() if r else None


# /prs
async def get_prs():
    prs = await _get_json(API_URL, state="open", per_page=100)
    if prs is None:
        return "No se pudo obtener la lista de PRs"
    message = "".join(
        f"\\- [{pr['number']}]({PR_URL}/{pr['number']}) {clean(pr['title'].strip())}\n"
        for pr in prs
    )
    return f"*Open PRs*\n{message}"


# /prs <ID>
async def get_prs_details(pr_id):
    pr = await _get_json(f"{API_URL}/{pr_id}")
    if pr is None:
        return f"PR *\\#{pr_id}* not found"
    login = pr["user"]["login"]
    return (
        f"\\#{pr['number']} *{clean(pr['title'])}* by "
        f"[{clean(login)}]({clean_url('https://github.com/' + login)})\n"
        f"Last update: {clean(pr['updated_at'])}\n"
        f"{clean(pr['html_url'])}\n"
    )
