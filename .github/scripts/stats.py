"""Gera assets/stats.svg e assets/top-langs.svg com a API do GitHub (só stdlib).

Uso: GITHUB_TOKEN=... GH_USER=pedrogontijo13 python3 .github/scripts/stats.py
"""
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "pedrogontijo13")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = Path(__file__).resolve().parents[2] / "assets"

BG, TITLE, TEXT, ICON = "#273849", "#41b883", "#fffefe", "#41b883"
COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "C#": "#178600", "HTML": "#e34c26",
    "CSS": "#663399", "SCSS": "#c6538c", "Python": "#3572A5", "Java": "#b07219",
    "PHP": "#4F5D95", "Shell": "#89e051", "Dart": "#00B4AB", "Vue": "#41b883",
    "Kotlin": "#A97BFF", "Go": "#00ADD8", "C++": "#f34b7d", "C": "#555555",
}
IGNORE = {"Dockerfile", "Makefile", "Procfile", "Batchfile", "PowerShell"}


def req(url, data=None):
    r = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.load(resp)


def repos():
    page, out = 1, []
    while True:
        batch = req(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def count(q):
    return req(f"https://api.github.com/search/issues?q={q}&per_page=1")["total_count"]


def contributions():
    q = json.dumps({"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}",
                    "variables": {"u": USER}}).encode()
    d = req("https://api.github.com/graphql", q)
    return d["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def commits():
    r = urllib.request.Request(f"https://api.github.com/search/commits?q=author:{USER}&per_page=1", headers={
        "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.load(resp)["total_count"]


def br(n):
    return f"{n:,}".replace(",", ".")


def card(width, height, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">
<style>text{{font-family:'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif}}.t{{font-size:18px;font-weight:600;fill:{TITLE}}}.l{{font-size:14px;fill:{TEXT}}}.v{{font-size:14px;font-weight:700;fill:{TEXT}}}.s{{font-size:12px;fill:{TEXT}}}</style>
<rect width="{width}" height="{height}" rx="6" fill="{BG}"/>
<text x="25" y="35" class="t">{escape(title)}</text>
{body}
</svg>
'''


def main():
    OUT.mkdir(exist_ok=True)
    rs = [r for r in repos() if not r["fork"] and not r["private"]]
    stars = sum(r["stargazers_count"] for r in rs)

    langs = {}
    for r in rs:
        for k, v in req(r["languages_url"]).items():
            if k not in IGNORE:
                langs[k] = langs.get(k, 0) + v
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:8]

    rows = [
        ("⭐", "Estrelas recebidas", stars),
        ("📦", "Repositórios públicos", len(rs)),
        ("📝", "Commits públicos", commits()),
        ("🔀", "Pull requests", count(f"author:{USER}+type:pr")),
        ("🔥", "Contribuições (12 meses)", contributions()),
    ]
    body = "".join(
        f'<text x="25" y="{70 + i * 28}" class="l">{ic}  {escape(lbl)}</text>'
        f'<text x="400" y="{70 + i * 28}" class="v" text-anchor="end">{br(val)}</text>'
        for i, (ic, lbl, val) in enumerate(rows))
    (OUT / "stats.svg").write_text(card(425, 70 + len(rows) * 28, "GitHub Stats", body), encoding="utf-8")

    bar, x = [], 25.0
    for k, v in top:
        w = 375 * v / total
        bar.append(f'<rect x="{x:.2f}" y="52" width="{w:.2f}" height="8" fill="{COLORS.get(k, "#8b949e")}"/>')
        x += w
    items = []
    for i, (k, v) in enumerate(top):
        cx, cy = 25 + (i % 2) * 190, 85 + (i // 2) * 24
        items.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{COLORS.get(k, "#8b949e")}"/>'
                     f'<text x="{cx + 16}" y="{cy}" class="s">{escape(k)} {f"{100 * v / total:.1f}".replace(".", ",")}%</text>')
    h = 85 + ((len(top) + 1) // 2) * 24
    clip = '<clipPath id="c"><rect x="25" y="52" width="375" height="8" rx="4"/></clipPath>'
    (OUT / "top-langs.svg").write_text(
        card(425, h, "Linguagens mais usadas", f'<defs>{clip}</defs><g clip-path="url(#c)">{"".join(bar)}</g>{"".join(items)}'),
        encoding="utf-8")
    print("ok", stars, len(rs), top)


if __name__ == "__main__":
    main()
