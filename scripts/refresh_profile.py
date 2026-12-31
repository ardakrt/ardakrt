"""Update the two marked blocks in the public profile. No third-party packages."""
import json
import os
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {"Smooth-TR": "Smooth TR", "Authly-Rust": "Authly", "strmly-player": "Strmly"}
SEARCH = "is:pr author:ardakrt is:merged -user:ardakrt is:public"


def api(path):
    req = Request("https://api.github.com/" + path, headers={"Accept": "application/vnd.github+json"})
    if os.getenv("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urlopen(req, timeout=20) as stream:
        return json.load(stream)


UPSTREAM = [
    ("lidge-jun/opencodex", "OpenCodex", 1703, "Fixed classifier routing in Auto Mode."),
    ("openbot-hub/openbot", "OpenBot", 1215, "Fixed executable lookup on Windows."),
    ("fursonek/smooth", "Smooth", 109, "Added playback controls to taskbar previews."),
]


def releases():
    rows = []
    for slug, name in PROJECTS.items():
        item = api(f"repos/ardakrt/{slug}/releases/latest")
        tag = item["tag_name"]
        if item["draft"] or item["prerelease"] or not re.fullmatch(r"[a-zA-Z0-9_.+-]+", tag):
            raise ValueError("Unexpected release for " + slug)
        published = date.fromisoformat(item["published_at"][:10])
        url = f"https://github.com/ardakrt/{slug}/releases/tag/{quote(tag)}"
        rows.append((published, f'<a href="{url}">{name} {tag}</a> · {published:%d %b %Y}'))
    entries = [
        '<table>',
        '<thead><tr><th align="left" width="340">Latest releases</th>'
        '<th align="left" width="510">Merged upstream</th></tr></thead>',
        '<tbody>',
    ]
    for (_, release), (repo, name, number, description) in zip(sorted(rows, reverse=True), UPSTREAM, strict=True):
        pr = f'<a href="https://github.com/{repo}/pull/{number}">{name} #{number}</a>'
        entries.append(f'<tr><td>{release}</td><td>{pr} · {description}</td></tr>')
    return "\n".join(entries + ['</tbody></table>'])


def stats():
    repos, prs = set(), set()
    for page in range(1, 11):
        payload = api("search/issues?" + urlencode(dict(q=SEARCH, per_page=100, page=page)))
        if payload["incomplete_results"]:
            raise RuntimeError("Incomplete search")
        for item in payload["items"]:
            repos.add(item["repository_url"])
            prs.add(item["id"])
        if len(prs) == payload["total_count"]:
            break
    if not prs or len(prs) != payload["total_count"]:
        raise RuntimeError("Partial results, keeping previous README")
    link = "https://github.com/search?" + urlencode(dict(q=SEARCH,type="pullrequests"))
    return (f"I’ve had "
            f"[**{len(prs)} pull requests**]({link}) merged across **{len(repos)} public repositories**, including Turkish translations "
            "for [Millennium](https://github.com/SteamClientHomebrew/Millennium/pull/1012), "
            "[OpenMouse](https://github.com/OpenMouse-Project/openmouse/pull/1065) "
            "and [Pilune](https://github.com/JunnDung/pilune/pull/25).")


def replace(text, key, body):
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    if text.count(start) != 1 or text.count(end) != 1 or text.index(end) < text.index(start):
        raise ValueError("Check markers for " + key)
    return text.split(start)[0] + start + "\n" + body + "\n" + end + text.split(end)[1]


if __name__ == "__main__":
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8-sig")
    updated = replace(replace(original, "releases", releases()), "stats", stats())
    if updated != original:
        path.write_text(updated, encoding="utf-8")
