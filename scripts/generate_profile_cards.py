import json
import os
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

owner = os.environ["GITHUB_REPOSITORY_OWNER"]
token = os.environ["GITHUB_TOKEN"]
root = "https://api.github.com"

def api(path):
    req = Request(root + path, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-card-generator",
    })
    with urlopen(req, timeout=30) as response:
        return json.load(response)

repos = []
page = 1
while True:
    batch = api(f"/users/{quote(owner)}/repos?type=owner&per_page=100&page={page}")
    repos.extend(r for r in batch if not r["private"])
    if len(batch) < 100:
        break
    page += 1
projects = [r for r in repos if not r["fork"] and r["name"].lower() != owner.lower()]
languages = Counter()
for r in projects:
    languages.update(api(f"/repos/{quote(owner)}/{quote(r['name'])}/languages"))
portfolio = next(r for r in repos if r["name"].lower() == owner.lower() + ".github.io")
out = Path("dist")
out.mkdir(exist_ok=True)

themes = {
    "light": ("#ffffff", "#d0d7de", "#24292f", "#57606a", "#0969da"),
    "dark": ("#0d1117", "#30363d", "#f0f6fc", "#8b949e", "#58a6ff"),
}
palette = ["#e34c26", "#563d7c", "#f1e05a", "#3572A5", "#2b7489", "#178600"]
stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")

for theme, (bg, border, fg, muted, accent) in themes.items():
    def txt(x, y, label, size=14, color=fg, weight=400, anchor="start"):
        return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>'

    def card(name, title, body, height=190):
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="440" height="{height}" viewBox="0 0 440 {height}" role="img" aria-label="{escape(title, quote=True)}">'
            f'<rect x=".5" y=".5" width="439" height="{height-1}" rx="10" fill="{bg}" stroke="{border}"/>'
            '<g font-family="Arial, Helvetica, sans-serif">'
            + txt(20, 30, title, 19, accent, 700)
            + "".join(body)
            + txt(20, height-13, "Public data • Updated " + stamp, 11, muted)
            + "</g></svg>"
        )
        (out / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8")

    card("portfolio", "AdolfoGu.github.io", [
        txt(20, 58, "Personal portfolio website", 15, fg, 600),
        txt(20, 82, "Professional experience and technical skills", 13, muted),
        txt(20, 111, "Primary language: " + (portfolio.get("language") or "Not detected"), 13),
        txt(20, 136, f"Stars: {portfolio['stargazers_count']}   |   Forks: {portfolio['forks_count']}", 13),
    ])

    rows = [("Public repositories", len(repos)),
            ("Original public projects (excl. profile)", len(projects)),
            ("Stars on public repositories", sum(r["stargazers_count"] for r in repos)),
            ("Forks of public repositories", sum(r["forks_count"] for r in repos))]
    body = []
    for i, (label, value) in enumerate(rows):
        body += [txt(20, 60 + i*27, label, 13, fg), txt(420, 60+i*27, value, 14, accent, 700, "end")]
    card("statistics", "GitHub public statistics", body)

    total = sum(languages.values())
    top = languages.most_common(5)
    if len(languages) > 5:
        top.append(("Other", total - sum(n for _, n in top)))
    body = []
    if total:
        x = 20
        for i, (lang, count) in enumerate(top):
            w = 400 * count / total
            body.append(f'<rect x="{x:.3f}" y="48" width="{w:.3f}" height="10" fill="{palette[i]}"/>')
            x += w
            col, row = i % 2, i // 2
            lx, ly = 20 + col*205, 83 + row*25
            body += [f'<circle cx="{lx+5}" cy="{ly-4}" r="4" fill="{palette[i]}"/>',
                     txt(lx+15, ly, lang, 12),
                     txt(lx+190, ly, f"{count/total:.1%}", 12, muted, 400, "end")]
    else:
        body.append(txt(20, 85, "No public source language data available.", 13, muted))
    card("languages", "Public code languages", body)
