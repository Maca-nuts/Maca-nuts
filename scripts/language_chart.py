"""Generate SVG charts from owned public and private repository languages."""

import json
import math
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


# Colors from GitHub Linguist's languages.yml.
# https://github.com/github-linguist/linguist/blob/main/lib/linguist/languages.yml
LANGUAGE_COLORS = {
    "Python": "#3572A5",
    "C++": "#f34b7d",
    "JavaScript": "#f1e05a",
    "Rust": "#dea584",
    "C": "#555555",
    "TypeScript": "#3178c6",
    "Java": "#b07219",
    "Go": "#00ADD8",
    "C#": "#7355dd",
    "Ruby": "#701516",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Shell": "#89e051",
    "Jupyter Notebook": "#DA5B0B",
    "Dart": "#00B4AB",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Objective-C": "#438eff",
    "PHP": "#4F5D95",
    "Lua": "#000080",
    "R": "#198CE7",
    "MATLAB": "#e16737",
    "Scala": "#c22d40",
    "Assembly": "#6E4C13",
    "Dockerfile": "#384d54",
    "CMake": "#DA3434",
    "Makefile": "#427819",
    "Vue": "#41b883",
    "TeX": "#3D6117",
}
DEFAULT_COLOR = "#8b949e"


def fetch_json(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-language-chart"}
    token = os.environ.get("PROFILE_READ_TOKEN")
    if not token:
        raise RuntimeError("PROFILE_READ_TOKEN is required")
    headers["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(f"https://api.github.com{path}", headers=headers), timeout=30) as response:
            return json.load(response)
    except Exception as error:
        # Avoid exposing private repository names or credentials in Actions logs.
        raise RuntimeError(f"GitHub API request failed ({type(error).__name__})") from None


def collect_languages(owner):
    """Average language shares across eligible repositories with language data."""
    if fetch_json("/user")["login"].casefold() != owner.casefold():
        raise RuntimeError("Token must belong to the profile owner")
    shares = {}
    repository_count = 0
    page = 1
    while True:
        repos = fetch_json(f"/user/repos?affiliation=owner&visibility=all&per_page=100&page={page}")
        for repo in repos:
            if repo["owner"]["login"].casefold() != owner.casefold() or repo["fork"] or repo["archived"]:
                continue
            name = quote(repo["name"], safe="")
            languages = fetch_json(f"/repos/{quote(owner, safe='')}/{name}/languages")
            size_total = sum(size for size in languages.values() if size > 0)
            if not size_total:
                continue
            repository_count += 1
            for language, size in languages.items():
                if size > 0:
                    shares[language] = shares.get(language, 0.0) + size / size_total
        if len(repos) < 100:
            return {language: share / repository_count for language, share in shares.items()}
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
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="520" height="{height}" viewBox="0 0 520 {height}" role="img" aria-label="Mean repository language share">',
             f'<rect x="1" y="1" width="518" height="{height - 2}" rx="12" fill="{background}" stroke="{border}"/>',
             f'<g font-family="system-ui, sans-serif" fill="{foreground}">',
             '<text x="20" y="29" font-size="17" font-weight="600">Repository languages</text>']
    cx, cy, radius = 110, height / 2 + 15, 65
    circumference = 2 * math.pi * radius
    offset = 0.0
    if not total:
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{border}" stroke-width="24"/>')
        parts.append(f'<text x="220" y="110" font-size="14">No language data</text>')
    for index, (name, size) in enumerate(items):
        color = LANGUAGE_COLORS.get(name, DEFAULT_COLOR)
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
