"""Draw my GitHub contribution activity for the last 31 days as an SVG line chart.

Usage: GITHUB_TOKEN=... python scripts/activity_graph.py <github-login> <output.svg>
Runs daily in .github/workflows/snake.yml. Standard library only.
"""
import json
import os
import sys
import urllib.request
from datetime import date

DAYS = 31
W, H = 900, 300
PAD_L, PAD_R, PAD_T, PAD_B = 56, 24, 56, 44

BG, GRID, TEXT, MUTED = "#0d0d1a", "#2c2c55", "#ededf5", "#a0a0be"
LINE, AREA, POINT, TITLE = "#00e5ff", "#7c5cff", "#ffd166", "#ffd166"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""


def fetch_days(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    days = [d for d in days if d["date"] <= date.today().isoformat()]
    return days[-DAYS:]


def render(days):
    counts = [d["contributionCount"] for d in days]
    top = max(max(counts), 4)
    top += (-top) % 4  # round up to a multiple of 4 for even gridlines
    plot_w, plot_h = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    step = plot_w / (len(days) - 1)

    def xy(i, c):
        return PAD_L + i * step, PAD_T + plot_h - c / top * plot_h

    pts = [xy(i, c) for i, c in enumerate(counts)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    base = PAD_T + plot_h
    area = f"{PAD_L},{base} {line} {pts[-1][0]:.1f},{base}"

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="GitHub contributions over the last {DAYS} days, {sum(counts)} in total">',
        "<defs><linearGradient id='a' x1='0' y1='0' x2='0' y2='1'>"
        f"<stop offset='0' stop-color='{AREA}' stop-opacity='.55'/>"
        f"<stop offset='1' stop-color='{AREA}' stop-opacity='0'/></linearGradient></defs>",
        f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
        f'<text x="{PAD_L}" y="32" fill="{TITLE}" font-family="Consolas, Menlo, monospace" '
        f'font-size="15" font-weight="700" letter-spacing="1">CONTRIBUTION ACTIVITY · LAST {DAYS} DAYS</text>',
        f'<text x="{W - PAD_R}" y="32" fill="{MUTED}" font-family="Segoe UI, Helvetica, Arial, sans-serif" '
        f'font-size="13" text-anchor="end">{sum(counts)} contributions</text>',
    ]
    for k in range(5):
        v = top * k / 4
        y = base - v / top * plot_h
        out.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{W - PAD_R}" y2="{y:.1f}" stroke="{GRID}" stroke-dasharray="3 4"/>')
        out.append(f'<text x="{PAD_L - 10}" y="{y + 4:.1f}" fill="{MUTED}" font-family="Segoe UI, Helvetica, Arial, sans-serif" '
                   f'font-size="11" text-anchor="end">{int(v)}</text>')
    for i, d in enumerate(days):
        if i % 5 == 0 or i == len(days) - 1:
            x = PAD_L + i * step
            dd = date.fromisoformat(d["date"])
            out.append(f'<text x="{x:.1f}" y="{H - 18}" fill="{MUTED}" font-family="Segoe UI, Helvetica, Arial, sans-serif" '
                       f'font-size="11" text-anchor="middle">{dd.strftime("%b")} {dd.day}</text>')
    out.append(f'<polygon points="{area}" fill="url(#a)"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linejoin="round"/>')
    for (x, y), c in zip(pts, counts):
        if c:
            out.append(f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="{POINT}"><title>{c}</title></rect>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    login, path = sys.argv[1], sys.argv[2]
    token = os.environ["GITHUB_TOKEN"]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(fetch_days(login, token)))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
