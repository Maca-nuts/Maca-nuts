"""Generate theme-specific SVG charts from public, owned repository languages."""

import json
import math
import os
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


COLORS = ["#3572A5", "#f34b7d", "#f1e05a", "#e34c26", "#563d7c", "#89e051", "#8b949e"]


def fetch_json(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-language-chart"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(f"https://api.github.com{path}", headers=headers), timeout=30) as response:
        return json.load(response)


def collect_languages(owner):
    totals = Counter()
    page = 1
    while True:
        repos = fetch_json(f"/users/{quote(owner, safe='')}/repos?type=owner&per_page=100&page={page}")
        for repo in repos:
            if repo["private"] or repo["fork"] or repo["archived"]:
                continue
            name = quote(repo["name"], safe="")
            for language, size in fetch_json(f"/repos/{quote(owner, safe='')}/{name}/languages").items():
                totals[language] += size
        if len(repos) < 100:
            return totals
        page += 1


def chart_svg(totals, dark=False):
    foreground = "#e6edf3" if dark else "#24292f"
    background = "#0d1117" if dark else "#ffffff"
    border = "#30363d" if dark else "#d0d7de"
    items = sorted(((name, size) for name, size in totals.items() if size > 0),
                   key=lambda item: (-item[1], item[0]))
    if len(items) > 6:
        items = items[:6] + [("Other", sum(size for _, size in items[6:]))]
    total = sum(size for _, size in items)
    height = max(230, 52 + 26 * len(items))
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="520" height="{height}" viewBox="0 0 520 {height}" role="img" aria-label="Public repository language distribution">',
             f'<rect x="1" y="1" width="518" height="{height - 2}" rx="12" fill="{background}" stroke="{border}"/>',
             f'<g font-family="system-ui, sans-serif" fill="{foreground}">',
             '<text x="20" y="29" font-size="17" font-weight="600">Public repository languages</text>']
    cx, cy, radius = 110, height / 2 + 15, 65
    circumference = 2 * math.pi * radius
    offset = 0.0
    if not total:
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{border}" stroke-width="24"/>')
        parts.append(f'<text x="220" y="110" font-size="14">No language data</text>')
    for index, (name, size) in enumerate(items):
        color = COLORS[index]
        fraction = size / total
        length = fraction * circumference
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" stroke-width="24" stroke-dasharray="{length:.4f} {circumference - length:.4f}" stroke-dashoffset="{-offset:.4f}" transform="rotate(-90 {cx} {cy})"/>')
        offset += length
        y = 57 + index * 26
        parts.append(f'<circle cx="220" cy="{y - 5}" r="6" fill="{color}"/><text x="235" y="{y}" font-size="14">{escape(name)}</text><text x="494" y="{y}" text-anchor="end" font-size="14">{fraction * 100:.1f}%</text>')
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    totals = collect_languages(owner)
    output = Path("generated")
    output.mkdir(exist_ok=True)
    for theme in ("light", "dark"):
        (output / f"languages-{theme}.svg").write_text(chart_svg(totals, theme == "dark"), encoding="utf-8")
