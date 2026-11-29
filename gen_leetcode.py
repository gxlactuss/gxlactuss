"""Draw the LeetCode section of mohitsamant.me as light and dark SVGs for the profile README."""

import base64
import json
import math
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = "gxlactus"
SOLUTIONS = "gxlactuss/Leetcode"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

THEMES = {
    "light": dict(bg="#f5f2ea", surface="#faf8f3", surface2="#ede8dd", line="#e2dccf", ink="#1c1a16",
                  ink2="#33302a", faint="#7a7368", accent="#b3581f", live="#2f8a55", hard="#cf222e"),
    "dark": dict(bg="#0d0c0b", surface="#151412", surface2="#1c1a17", line="#2a2724", ink="#ece7dc",
                 ink2="#d3cdc1", faint="#857e73", accent="#f0a868", live="#62c38a", hard="#f85149"),
}

QUERY = """query ($username: String!) {
  userContestRanking(username: $username) {
    rating globalRanking totalParticipants topPercentage badge { name }
  }
  userContestRankingHistory(username: $username) {
    attended rating ranking problemsSolved totalProblems contest { title startTime }
  }
}"""


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read()


def stats():
    body = json.dumps({"query": QUERY, "variables": {"username": USER}}).encode()
    data = json.loads(get("https://leetcode.com/graphql", body,
                          {"Content-Type": "application/json", "Referer": "https://leetcode.com"}))["data"]
    r = data["userContestRanking"]
    contests = [
        dict(title=c["contest"]["title"], start=c["contest"]["startTime"], rank=c["ranking"],
             rating=round(c["rating"]), solved=c["problemsSolved"], total=c["totalProblems"])
        for c in data["userContestRankingHistory"] if c["attended"] and c["ranking"] > 0
    ]
    readme = get(f"https://raw.githubusercontent.com/{SOLUTIONS}/main/README.md").decode()
    m = re.search(r"^\|\s*\d+\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", readme, re.M)
    return dict(rating=round(r["rating"]), rank=r["globalRanking"], participants=r["totalParticipants"],
                top=r["topPercentage"], badge=(r["badge"] or {}).get("name"), contests=contests,
                solved=[int(m[1]), int(m[2]), int(m[3])])


def font(family, text):
    """A woff2 subset of a Google font holding only the characters drawn."""
    q = urllib.parse.urlencode({"family": family, "text": text})
    css = get(f"https://fonts.googleapis.com/css2?{q}").decode()
    url = re.search(r"url\((.+?)\)", css)[1]
    return base64.b64encode(get(url)).decode()


def month_year(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%b %Y")


def n(x):
    return f"{x:,}"


def build(s, c, fonts):
    W, P = 600, 24  # content width, outer padding
    out, y = [], P
    t = lambda x, yy, text, cls, extra="": out.append(
        f'<text x="{x}" y="{yy}" class="{cls}" {extra}>{escape(str(text))}</text>')

    # Three stat tiles.
    tw, th = (W - 16) / 3, 72
    tiles = [(n(s["rating"]), f'{s["badge"]} rating' if s["badge"] else "rating"),
             (f'#{n(s["rank"])}', f'of {n(s["participants"])}'),
             (f'Top {s["top"]}%', "worldwide")]
    for i, (value, label) in enumerate(tiles):
        x = P + i * (tw + 8)
        out.append(f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="12" class="card"/>')
        t(x + 14, y + 38, value, "display v")
        t(x + 14, y + 58, label, "mono s11 faint")
    y += th + 24

    # Rating line.
    cs = s["contests"]
    ratings = [k["rating"] for k in cs]
    t(P, y + 12, "Rating", "mono s12 faint")
    out.append(f'<text x="{P + W}" y="{y + 12}" class="mono s12 faint" text-anchor="end">{ratings[0]} → '
               f'<tspan class="ink">{ratings[-1]}</tspan></text>')
    y += 20
    H, top, bot, px = 140, 14, 8, 8
    lo, hi = min(ratings) - 20, max(ratings) + 20
    pts = [(P + px + i / (len(cs) - 1) * (W - px * 2),
            y + top + (1 - (r - lo) / (hi - lo)) * (H - top - bot)) for i, r in enumerate(ratings)]
    line = " ".join(f'{"L" if i else "M"}{x:.1f},{yy:.1f}' for i, (x, yy) in enumerate(pts))
    out.append(f'<path d="{line} L{pts[-1][0]:.1f},{y + H} L{pts[0][0]:.1f},{y + H} Z" fill="url(#fill)"/>')
    out.append(f'<path d="{line}" fill="none" stroke="{c["accent"]}" stroke-width="2" '
               'stroke-linecap="round" stroke-linejoin="round"/>')
    for x, yy in pts:
        out.append(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="3.5" fill="{c["bg"]}" stroke="{c["accent"]}" stroke-width="2"/>')
    y += H + 16
    t(P, y, month_year(cs[0]["start"]), "mono s10 faint")
    t(P + W, y, month_year(cs[-1]["start"]), "mono s10 faint", 'text-anchor="end"')
    y += 32

    # Recent contests.
    t(P, y + 12, "Recent contests", "mono s12 faint")
    y += 20
    recent = cs[-3:][::-1]
    for i, k in enumerate(recent):
        mid = y + 22
        t(P, mid + 5, f'#{n(k["rank"])}', "mono s14 accent")
        t(P + 76, mid + 5, k["title"].replace(" Contest", ""), "sans s14 ink2")
        t(P + W, mid + 4, f'{k["solved"]}/{k["total"]} solved · {month_year(k["start"])}', "mono s11 faint",
          'text-anchor="end"')
        y += 44
        if i < len(recent) - 1:
            out.append(f'<line x1="{P}" x2="{P + W}" y1="{y}" y2="{y}" stroke="{c["line"]}"/>')
    y += 32

    # Problems solved ring, with the bottom left open like LeetCode's.
    t(P, y + 12, "Problems solved", "mono s12 faint")
    y += 24
    ch = 160
    out.append(f'<rect x="{P}" y="{y}" width="{W}" height="{ch}" rx="12" class="card"/>')
    cx, cy, r = P + 16 + 64, y + ch / 2, 44 * 1.28
    circ = 2 * math.pi * r
    arc, gap = 75, 3
    colors = [c["live"], c["accent"], c["hard"]]
    total = sum(s["solved"])
    usable = arc - gap * 2

    def seg(start, length, color):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.2f}" fill="none" stroke="{color}" stroke-width="6.4" '
                   f'stroke-linecap="round" stroke-dasharray="{length / 100 * circ:.2f} {circ:.2f}" '
                   f'stroke-dashoffset="{-start / 100 * circ:.2f}" transform="rotate(135 {cx} {cy})"/>')

    seg(0, arc, c["line"])
    start = 0
    for count, color in zip(s["solved"], colors):
        length = count / total * usable
        seg(start, length, color)
        start += length + gap
    t(cx, cy + 6, total, "display s30 ink", 'text-anchor="middle"')
    t(cx, cy + 26, "Solved", "mono s11 faint", 'text-anchor="middle"')
    lx = P + 16 + 128 + 20
    lw = P + W - 16 - lx
    for i, (label, count, color) in enumerate(zip(["Easy", "Med.", "Hard"], s["solved"], colors)):
        ry = y + 16 + i * 44
        out.append(f'<rect x="{lx}" y="{ry}" width="{lw}" height="40" rx="8" fill="{c["surface2"]}"/>')
        t(lx + lw / 2, ry + 17, label, "sans s12 med", f'text-anchor="middle" fill="{color}"')
        t(lx + lw / 2, ry + 34, count, "sans s14 ink", 'text-anchor="middle"')
    y += ch + P

    full_w = W + P * 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{full_w}" height="{y}" viewBox="0 0 {full_w} {y}">
<style>
@font-face {{ font-family: "Instrument Serif"; src: url(data:font/woff2;base64,{fonts["display"]}); }}
@font-face {{ font-family: "Geist"; src: url(data:font/woff2;base64,{fonts["sans"]}); }}
@font-face {{ font-family: "Geist Mono"; src: url(data:font/woff2;base64,{fonts["mono"]}); }}
.display {{ font-family: "Instrument Serif", Georgia, serif; fill: {c["ink"]}; }}
.sans {{ font-family: Geist, system-ui, sans-serif; }}
.mono {{ font-family: "Geist Mono", ui-monospace, monospace; }}
.v {{ font-size: 30px; font-variant-numeric: tabular-nums; }}
.s10 {{ font-size: 10px; }} .s11 {{ font-size: 11px; }} .s12 {{ font-size: 12px; }}
.s14 {{ font-size: 14px; }} .s30 {{ font-size: 30px; }} .med {{ font-weight: 500; }}
.ink {{ fill: {c["ink"]}; }} .ink2 {{ fill: {c["ink2"]}; }} .faint {{ fill: {c["faint"]}; }} .accent {{ fill: {c["accent"]}; }}
.card {{ fill: {c["surface"]}; stroke: {c["line"]}; }}
</style>
<defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1">
<stop offset="0%" stop-color="{c["accent"]}" stop-opacity="0.18"/><stop offset="100%" stop-color="{c["accent"]}" stop-opacity="0"/>
</linearGradient></defs>
<rect width="{full_w}" height="{y}" rx="16" fill="{c["bg"]}"/>
{chr(10).join(out)}
</svg>
"""


def main():
    s = stats()
    chars = "".join(sorted(set(
        "0123456789,#%.→/·-+ abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")))
    fonts = dict(display=font("Instrument Serif", chars), sans=font("Geist:wght@100..900", chars),
                 mono=font("Geist Mono", chars))
    for name, c in THEMES.items():
        with open(f"leetcode-{name}.svg", "w") as f:
            f.write(build(s, c, fonts))


if __name__ == "__main__":
    main()
