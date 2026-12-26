"""Build assets/stats-{light,dark}.svg from public GitHub data.

Run locally or from the daily GitHub Action. Uses GITHUB_TOKEN when set (higher rate limit).
"""
import json
import os
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

USER = "Masbahul-bari"
OUT = Path(__file__).resolve().parent.parent / "assets"
W, H = 808, 150
TOP_N = 6

LANG_COLORS = {
    "Jupyter Notebook": "#DA5B0B", "Python": "#3572A5", "Kotlin": "#A97BFF",
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "C++": "#f34b7d", "C#": "#178600",
    "HTML": "#e34c26", "CSS": "#663399", "SCSS": "#c6538c", "PHP": "#4F5D95",
    "Java": "#b07219", "C": "#555555", "Shell": "#89e051",
}
THEMES = {
    "light": dict(bg="#ffffff", border="#d0d7de", title="#1f2328", text="#59636e", dots="#d8dee4", track="#eff2f5"),
    "dark": dict(bg="#0d1117", border="#30363d", title="#f0f6fc", text="#9198a1", dots="#30363d", track="#21262d"),
}
LABELS = {"Jupyter Notebook": "Jupyter"}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER, "Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    user = get(f"https://api.github.com/users/{USER}")
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
             if not r["fork"] and r["name"] != USER]
    langs = Counter()
    for r in repos:
        for lang, size in get(r["languages_url"]).items():
            langs[lang] += size
    return dict(
        repos=len(repos),
        stars=sum(r["stargazers_count"] for r in repos),
        followers=user["followers"],
        langs=langs,
    )


def card(s, t):
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="GitHub stats"><title>GitHub stats</title><g font-family="{FONT}">',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>',
    ]
    out += [f'<circle cx="{W - 22 - c * 9}" cy="{20 + r * 9}" r="2" fill="{t["dots"]}"/>'
            for r in range(3) for c in range(4) if (r + c) % 2 == 0 or r == 1]

    # left: three numbers
    for i, (label, value) in enumerate([("repositories", s["repos"]), ("stars", s["stars"]), ("followers", s["followers"])]):
        x = 30 + i * 100
        out.append(f'<text x="{x}" y="72" font-size="30" font-weight="600" fill="{t["title"]}">{value}</text>')
        out.append(f'<text x="{x}" y="96" font-size="12" fill="{t["text"]}">{label}</text>')

    # right: language bar + legend
    total = sum(s["langs"].values()) or 1
    top = s["langs"].most_common(TOP_N)
    other = total - sum(v for _, v in top)
    if other > 0:
        top.append(("Other", other))
    bx, bw, by = 330, W - 330 - 30, 60
    out.append(f'<text x="{bx}" y="42" font-size="12" font-weight="600" fill="{t["text"]}">TOP LANGUAGES</text>')
    out.append(f'<clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="8" rx="4"/></clipPath>')
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="8" rx="4" fill="{t["track"]}"/><g clip-path="url(#bar)">')
    x = bx
    for lang, size in top:
        w = bw * size / total
        out.append(f'<rect x="{x:.1f}" y="{by}" width="{w + 0.5:.1f}" height="8" fill="{LANG_COLORS.get(lang, "#8b949e")}"/>')
        x += w
    out.append("</g>")
    for i, (lang, size) in enumerate(top):
        lx = bx + (i % 4) * (bw / 4)
        ly = by + 34 + (i // 4) * 24
        out.append(f'<circle cx="{lx + 5:.1f}" cy="{ly - 4}" r="5" fill="{LANG_COLORS.get(lang, "#8b949e")}"/>')
        out.append(f'<text x="{lx + 16:.1f}" y="{ly}" font-size="12" fill="{t["text"]}">{escape(LABELS.get(lang, lang))} '
                   f'<tspan fill="{t["title"]}">{100 * size / total:.1f}%</tspan></text>')
    out.append("</g></svg>")
    return "".join(out)


if __name__ == "__main__":
    stats = collect()
    for name, theme in THEMES.items():
        (OUT / f"stats-{name}.svg").write_text(card(stats, theme), encoding="utf-8")
    print({k: v for k, v in stats.items() if k != "langs"}, dict(stats["langs"].most_common(TOP_N)))
