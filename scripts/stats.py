"""Draws the neon GitHub stats, top languages and streak cards (English and German).

Runs every day in .github/workflows/profile.yml. It needs a GitHub token in GH_TOKEN.
Usage:  python scripts/stats.py <output folder> [user]
Test without network:  STATS_MOCK=1 python scripts/stats.py /tmp/out
"""
import datetime as dt
import json, os, sys, urllib.request
from pathlib import Path

from neonlib import BG, CYAN, MAGENTA, PURPLE, LIME, TEXT, SOFT, GREY, T, svg

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
USER = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("GITHUB_REPOSITORY_OWNER", "jevintalaviya2004")
OUT.mkdir(parents=True, exist_ok=True)

QUERY = """query($login: String!) { user(login: $login) {
  followers { totalCount }
  contributionsCollection {
    totalCommitContributions totalPullRequestContributions totalIssueContributions restrictedContributionsCount
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
  }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    totalCount
    nodes { stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
  }
} }"""


def fetch():
    if os.environ.get("STATS_MOCK"):
        import random
        rnd = random.Random(1)
        today = dt.date.today()
        days = [{"date": str(today - dt.timedelta(days=i)), "contributionCount": rnd.choice([0, 0, 1, 2, 3, 5, 8])} for i in range(365)][::-1]
        for d in days[-9:]:
            d["contributionCount"] = max(d["contributionCount"], 1)
        langs = [("Python", 412000, "#3572A5"), ("JavaScript", 230000, "#f1e05a"), ("Jupyter Notebook", 120000, "#DA5B0B"),
                 ("HTML", 64000, "#e34c26"), ("CSS", 31000, "#563d7c"), ("TypeScript", 9000, "#3178c6")]
        return {"followers": {"totalCount": 12}, "contributionsCollection": {
            "totalCommitContributions": 431, "totalPullRequestContributions": 18, "totalIssueContributions": 6, "restrictedContributionsCount": 0,
            "contributionCalendar": {"totalContributions": sum(d["contributionCount"] for d in days), "weeks": [{"contributionDays": days}]}},
            "repositories": {"totalCount": 10, "nodes": [{"stargazerCount": 2, "languages": {"edges": [{"size": s, "node": {"name": n, "color": c}} for n, s, c in langs]}}]}}
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
                                 headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]


def streaks(days):
    """Current and longest run of days with at least one contribution."""
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today can still get contributions
        i -= 1
    current = 0
    while i >= 0 and counts[i]:
        current, i = current + 1, i - 1
    return current, longest


def fmt(n, lang):
    s = f"{n:,}"
    return s.replace(",", ".") if lang == "de" else s


L = {
    "en": {"stats": "OVERVIEW", "contrib": "Contributions (1 year)", "commits": "Commits", "prs": "Pull requests",
           "stars": "Stars", "repos": "Public repos", "followers": "Followers", "langs": "TOP LANGUAGES",
           "cur": "Current streak", "long": "Longest streak", "total": "Contributions", "days": "days", "day": "day",
           "year": "last 12 months", "upd": "Updated"},
    "de": {"stats": "ÜBERSICHT", "contrib": "Beiträge (1 Jahr)", "commits": "Commits", "prs": "Pull Requests",
           "stars": "Sterne", "repos": "Öffentliche Repos", "followers": "Follower", "langs": "TOP-SPRACHEN",
           "cur": "Aktuelle Serie", "long": "Längste Serie", "total": "Beiträge", "days": "Tage", "day": "Tag",
           "year": "letzte 12 Monate", "upd": "Stand"},
}


def title_bar(text, col):
    return (f'<rect x="24" y="28" width="4" height="22" fill="{col}" filter="url(#glow)"/>'
            f'<g filter="url(#glow)">{T(38, 47, text, 17, "head", TEXT, spacing=1.5, max_w=340)}</g>')


def stats_card(u, lang):
    l, cc = L[lang], u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    total = cc["contributionCalendar"]["totalContributions"]
    rows = [(l["contrib"], total, CYAN), (l["commits"], cc["totalCommitContributions"], MAGENTA),
            (l["prs"], cc["totalPullRequestContributions"], PURPLE), (l["repos"], u["repositories"]["totalCount"], LIME),
            (l["stars"], stars, CYAN), (l["followers"], u["followers"]["totalCount"], MAGENTA)]
    body = '<ellipse cx="40" cy="0" rx="260" ry="120" fill="url(#ga)"/>' + title_bar(l["stats"], CYAN)
    css = ".n{animation:up .9s cubic-bezier(.2,.8,.2,1) both}@keyframes up{from{opacity:0;transform:translateY(8px)}}"
    for i, (label, val, col) in enumerate(rows):
        x, y = 24 + (i % 2) * 184, 98 + (i // 2) * 52
        body += (f'<g class="n" style="animation-delay:{i*.12:.2f}s"><g filter="url(#glow)">{T(x, y, fmt(val, lang), 24, "display", col, max_w=170)}</g>'
                 + T(x, y + 18, label, 11, "mono", SOFT, max_w=176) + '</g>')
    svg(OUT / f"stats-{lang}.svg", 400, 268, body, f"{l['stats']}: " + ", ".join(f"{a} {b}" for a, b, _ in rows), css, gap=8)


def langs_card(u, lang):
    l = L[lang]
    sizes = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    total = sum(s for _, s in top) or 1
    cols = [CYAN, MAGENTA, PURPLE, LIME, "#ffb347", "#5aa9ff"]
    body = '<ellipse cx="40" cy="0" rx="260" ry="120" fill="url(#gb)"/>' + title_bar(l["langs"], MAGENTA)
    x, bar = 24, ""
    for i, (name, s) in enumerate(top):
        w = 352 * s / total
        bar += f'<rect class="sg" style="animation-delay:{i*.15:.2f}s" x="{x:.1f}" y="70" width="{max(w-2, 1):.1f}" height="10" rx="3" fill="{cols[i]}"/>'
        x += w
    body += f'<g filter="url(#glow)">{bar}</g>'
    for i, (name, s) in enumerate(top):
        cx, cy = 24 + (i % 2) * 184, 118 + (i // 2) * 44
        pct = f"{100*s/total:.1f}%".replace(".", "," if lang == "de" else ".")
        short = name if len(name) <= 16 else name[:15] + "."
        body += (f'<circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{cols[i]}" filter="url(#glow)"/>'
                 + T(cx + 18, cy, short, 12, "mono", TEXT, max_w=130) + T(cx + 18, cy + 17, pct, 11, "mono", SOFT))
    css = ".sg{transform-box:fill-box;transform-origin:left;animation:sg 1s cubic-bezier(.7,0,.2,1) both}@keyframes sg{from{transform:scaleX(0)}}"
    svg(OUT / f"langs-{lang}.svg", 400, 268, body, f"{l['langs']}: " + ", ".join(n for n, _ in top), css, gap=8, a=MAGENTA, b=PURPLE)


def streak_card(u, lang):
    l = L[lang]
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    cur, longest = streaks(days)
    total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    unit = lambda n: l["day"] if n == 1 else l["days"]
    W, H = 800, 230
    # mini heat strip of the last 26 weeks
    last = days[-182:]
    peak = max([d["contributionCount"] for d in last] + [1])
    strip = ""
    for i, d in enumerate(last):
        c = d["contributionCount"]
        op = .08 if c == 0 else .3 + .7 * c / peak
        col = PURPLE if c == 0 else (CYAN if c / peak < .5 else MAGENTA)
        strip += f'<rect x="{40 + i * 3.96:.1f}" y="{198 - 14 * min(c/peak, 1):.1f}" width="2.6" height="{max(2, 14 * min(c/peak, 1)):.1f}" rx="1" fill="{col}" fill-opacity="{op:.2f}"/>'
    body = '<ellipse cx="400" cy="80" rx="300" ry="150" fill="url(#gb)"/>'
    cols = [(l["total"], fmt(total, lang), l["year"], CYAN, 136), (l["cur"], fmt(cur, lang), unit(cur), MAGENTA, 400), (l["long"], fmt(longest, lang), unit(longest), PURPLE, 664)]
    for label, val, sub, col, cx in cols:
        if col == MAGENTA:  # ring with flame around the current streak
            body += (f'<circle cx="{cx}" cy="86" r="52" fill="none" stroke="{GREY}" stroke-opacity=".35" stroke-width="5"/>'
                     f'<circle class="ring" cx="{cx}" cy="86" r="52" fill="none" stroke="url(#bd)" stroke-width="5" stroke-linecap="round" pathLength="1" transform="rotate(-90 {cx} 86)" filter="url(#glow)"/>'
                     f'<path class="fl" d="M{cx} 18c7 9 11 14 11 20a11 11 0 0 1-22 0c0-4 2-7 4-9c0 4 2 6 4 6c0-6 0-11 3-17z" fill="{MAGENTA}" filter="url(#glow)"/>')
            body += f'<g filter="url(#glow2)">{T(cx, 100, val, 38, "display", TEXT, "middle", max_w=96)}</g>'
            body += T(cx, 168, label, 14, "monob", col, "middle") + T(cx, 128, sub, 11, "mono", SOFT, "middle")
        else:
            body += f'<g filter="url(#glow2)">{T(cx, 100, val, 44, "display", col, "middle", max_w=230)}</g>'
            body += T(cx, 128, sub, 11, "mono", SOFT, "middle") + T(cx, 168, label, 14, "monob", col, "middle")
    body += f'<line x1="268" y1="40" x2="268" y2="150" stroke="{GREY}" stroke-opacity=".4"/><line x1="532" y1="40" x2="532" y2="150" stroke="{GREY}" stroke-opacity=".4"/>'
    body += f'<g filter="url(#glow)">{strip}</g>'
    body += T(W - 24, 218, f"{l['upd']} {dt.date.today().isoformat()}", 10, "mono", GREY, "end")
    css = (".ring{stroke-dasharray:1;animation:rg 1.6s .3s cubic-bezier(.7,0,.2,1) both}@keyframes rg{from{stroke-dashoffset:1}}"
           ".fl{transform-box:fill-box;transform-origin:bottom;animation:fl 1.4s ease-in-out infinite alternate}@keyframes fl{to{transform:scale(1.12,1.2)}}")
    svg(OUT / f"streak-{lang}.svg", W, H, body, f"{l['total']} {total}, {l['cur']} {cur}, {l['long']} {longest}", css, 20, a=MAGENTA, b=CYAN)


if __name__ == "__main__":
    u = fetch()
    for lang in ("en", "de"):
        stats_card(u, lang)
        langs_card(u, lang)
        streak_card(u, lang)
    print("stats written to", OUT)
