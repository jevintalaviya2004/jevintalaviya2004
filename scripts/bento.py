"""Draws the bento grid of the profile README: light and dark, English and German.

The workflow .github/workflows/profile.yml runs it every day, so the 3D
contribution chart stays up to date. It needs a GitHub token in GH_TOKEN.

Usage:  pip install fonttools brotli pillow
        python scripts/bento.py <output folder> [user]
Test without network:  BENTO_MOCK=1 python scripts/bento.py /tmp/out

Fonts: Space Grotesk, Inter, JetBrains Mono (OFL). Icons: simple-icons (CC0).
Text is converted to paths, because GitHub does not load web fonts inside images.
"""
import base64, datetime as dt, io, json, math, os, random, sys, urllib.request
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
USER = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("GITHUB_REPOSITORY_OWNER", "jevintalaviya2004")
OUT.mkdir(parents=True, exist_ok=True)


# ---------- text as paths ----------
class Font:
    def __init__(self, file):
        tt = TTFont(HERE / "fonts" / file)
        self.glyphs, self.cmap = tt.getGlyphSet(), tt.getBestCmap()
        self.hmtx, self.upm = tt["hmtx"].metrics, tt["head"].unitsPerEm

    def g(self, ch):
        if ord(ch) not in self.cmap:
            raise SystemExit(f"character {ch!r} is not in the font")
        return self.cmap[ord(ch)]

    def width(self, text, size, sp=0):
        return sum(self.hmtx[self.g(c)][0] for c in text) * size / self.upm + sp * max(len(text) - 1, 0)


FONTS = {"display": Font("space-grotesk-latin-700-normal.woff2"), "title": Font("space-grotesk-latin-500-normal.woff2"),
         "text": Font("inter-latin-400-normal.woff2"), "bold": Font("inter-latin-600-normal.woff2"),
         "mono": Font("jetbrains-mono-latin-400-normal.woff2")}
ICONS = json.loads((HERE / "icons.json").read_text())


def T(x, y, text, size, font="text", fill="#000", anchor="start", max_w=None, sp=0):
    f = FONTS[font]
    w = f.width(text, size, sp)
    if max_w and w > max_w:
        raise SystemExit(f"text too wide ({w:.0f} > {max_w}): {text}")
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    pen, cx, s = SVGPathPen(f.glyphs, ntos=lambda v: str(round(v))), 0, size / f.upm
    for ch in text:
        f.glyphs[f.g(ch)].draw(TransformPen(pen, (1, 0, 0, 1, cx, 0)))
        cx += f.hmtx[f.g(ch)][0] + sp / s
    return f'<path fill="{fill}" transform="translate({x:.1f} {y}) scale({s:.5f} {-s:.5f})" d="{pen.getCommands()}"/>'


def label(x, y, text, fill):
    return T(x, y, text.upper(), 10.5, "bold", fill, sp=1.4)


def icon(name, x, y, size, fill):
    return f'<path fill="{fill}" transform="translate({x} {y}) scale({size/24:.4f})" d="{ICONS[name]}"/>'


# ---------- data ----------
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""


def fetch():
    if os.environ.get("BENTO_MOCK"):
        rnd = random.Random(2)
        today = dt.date.today()
        days = [{"date": str(today - dt.timedelta(days=i)), "contributionCount": rnd.choice([0, 0, 0, 1, 2, 3, 4, 6, 9])} for i in range(371)][::-1]
        return {"totalContributions": sum(d["contributionCount"] for d in days), "weeks": [{"contributionDays": days[i:i + 7]} for i in range(0, 371, 7)]}
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
                                 headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def photo_uri(bg):
    """The photo on the hero colour as a small JPEG (photo.png may have a transparent background)."""
    im = Image.open(HERE / "photo.png").convert("RGBA")
    im.thumbnail((480, 600))
    flat = Image.new("RGBA", im.size, bg)
    flat.alpha_composite(im)
    buf = io.BytesIO()
    flat.convert("RGB").save(buf, "JPEG", quality=86)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------- themes ----------
THEMES = {
    "light": dict(tile="#f6f8fa", line="#d8dee4", ink="#1f2328", mute="#59636e",
                  hero="#0d1117", hero_line="#0d1117", hero_ink="#ffffff", hero_mute="#9198a1",
                  blue="#0969da", blue_ink="#ffffff", blue_mute="#cfe3ff",
                  green="#dafbe1", green_line="#aceebb", green_dot="#1a7f37", pill="#ffffff",
                  amber="#fff4d6", amber_line="#f2d58a", chip="#ffffff",
                  base="#0d1117", base_ink="#ffffff", base_mute="#9198a1",
                  empty=("#ebedf0", "#dfe2e6", "#d3d7dc"),
                  levels=[("#9be9a8", "#86d495", "#72bf82"), ("#40c463", "#36a855", "#2c8c47"),
                          ("#30a14e", "#288844", "#21703a"), ("#216e39", "#1a5a2e", "#134624")]),
    "dark": dict(tile="#151b23", line="#30363d", ink="#e6edf3", mute="#9198a1",
                 hero="#010409", hero_line="#3d444d", hero_ink="#ffffff", hero_mute="#9198a1",
                 blue="#1f6feb", blue_ink="#ffffff", blue_mute="#cfe3ff",
                 green="#0f2a1a", green_line="#2ea04366", green_dot="#3fb950", pill="#0d1117",
                 amber="#2b2111", amber_line="#9e6a0366", chip="#0d1117",
                 base="#010409", base_ink="#ffffff", base_mute="#9198a1",
                 empty=("#212830", "#1a2028", "#151b22"),
                 levels=[("#0e4429", "#0b3a23", "#08301c"), ("#006d32", "#005c2a", "#004b22"),
                         ("#26a641", "#208c37", "#1a722d"), ("#39d353", "#2fb546", "#26963a")]),
}

TXT = {
    "en": dict(hi="Hi, I am", desc=["AI student at TH Deggendorf.", "I build ML models, RAG", "chatbots and APIs."],
               hack="Hackathon", hack_sub=["Bayerwald Hackathon", "2026"], status="Status", open="Open to work",
               status_sub=["Werkstudent, and an", "internship from 01/2027"],
               now="Now building", now_t="Fraud detection pipeline", now_d="Typed, tested and linted, like production code",
               contrib="Contributions", contrib_sub="in the last 12 months", weeks="last 30 weeks",
               job="JobPilot", job_sub=["applications sent", "with my own tool"], sign="Sign language AI", sign_sub=["test accuracy,", "CNN, real-time"],
               stack="Stack", feat="Featured", sw_d=["Voice chatbot with RAG. Answer time 1-2 s.", "University project, my part: the speech layer."],
               bh_d=["Coffee ordering app for offices. Won the", "Bayerwald Hackathon 2026 in a team of 7."],
               based="Based in", place="Deggendorf, Germany", langs="English  /  Deutsch (B2)  /  open to relocate",
               upd="Updated"),
    "de": dict(hi="Hallo, ich bin", desc=["KI-Student an der TH Deggendorf.", "Ich baue ML-Modelle, RAG-", "Chatbots und APIs."],
               hack="Hackathon", hack_sub=["Bayerwald Hackathon", "2026"], status="Status", open="Offen für Jobs",
               status_sub=["Werkstudent und", "Praxissemester ab 01/2027"],
               now="Aktuelles Projekt", now_t="Pipeline zur Betrugserkennung", now_d="Typisiert, getestet und gelintet wie Produktionscode",
               contrib="Beiträge", contrib_sub="in den letzten 12 Monaten", weeks="letzte 30 Wochen",
               job="JobPilot", job_sub=["Bewerbungen mit", "meinem eigenen Tool"], sign="Gebärdensprache-KI", sign_sub=["Testgenauigkeit,", "CNN in Echtzeit"],
               stack="Stack", feat="Projekt", sw_d=["Sprach-Chatbot mit RAG. Antwortzeit 1-2 s.", "Studienprojekt, mein Teil: die Sprachschicht."],
               bh_d=["Kaffee-Bestell-App für Büros. Sieger beim", "Bayerwald Hackathon 2026 im 7er-Team."],
               based="Wohnort", place="Deggendorf, Deutschland", langs="Englisch  /  Deutsch (B2)  /  umzugsbereit",
               upd="Stand"),
}

W, GAP, ROW = 880, 12, 150
CW = (W - 3 * GAP) / 4


def box(col, row, cs=1, rs=1, h=None):
    x, y = col * (CW + GAP), row * (ROW + GAP)
    return x, y, cs * CW + (cs - 1) * GAP, h or rs * ROW + (rs - 1) * GAP


def tile(b, fill, line, r=22):
    x, y, w, h = b
    return f'<rect x="{x+.5:.1f}" y="{y+.5:.1f}" width="{w-1:.1f}" height="{h-1:.1f}" rx="{r}" fill="{fill}" stroke="{line}"/>'


def city(cal, c, x0, y0, w0, h0):
    """Isometric 3D bars of the last 30 weeks."""
    weeks = [w["contributionDays"] for w in cal["weeks"]][-30:]
    counts = [d["contributionCount"] for wk in weeks for d in wk]
    peak = max(counts + [1])
    bars = []
    for wi, wk in enumerate(weeks):
        for di, d in enumerate(wk):
            n = d["contributionCount"]
            x, y = wi * 11.5 - di * 6.5, di * 4.5 + wi * 3.3
            if n == 0:
                col, hh = c["empty"], 2
            else:
                q = n / peak
                col, hh = c["levels"][min(3, int(q * 4))], 4 + 86 * math.sqrt(q)
            bars.append((y, x, hh, col, wi))
    xs = [b[1] for b in bars]
    ys = [b[0] for b in bars]
    bw, bh = max(xs) + 12 - min(xs), max(ys) + 4 - min(ys) + 90
    s = min(w0 / bw, h0 / bh)
    ox = x0 + (w0 - bw * s) / 2 - min(xs) * s
    oy = y0 + h0 - (max(ys) + 4) * s
    out = []
    for y, x, hh, (top, left, right), wi in sorted(bars):
        pts = lambda *p: " ".join(f"{a:.1f}" for a in p)
        out.append(f'<g class="bar" style="animation-delay:{wi*.035:.2f}s">'
                   f'<polygon points="{pts(x, y-hh, x+6.5, y-hh-2.5, x+12, y-hh, x+5.5, y-hh+2.5)}" fill="{top}"/>'
                   f'<polygon points="{pts(x, y-hh, x+5.5, y-hh+2.5, x+5.5, y+2.5, x, y)}" fill="{left}"/>'
                   f'<polygon points="{pts(x+5.5, y-hh+2.5, x+12, y-hh, x+12, y, x+5.5, y+2.5)}" fill="{right}"/></g>')
    return f'<g transform="translate({ox:.1f} {oy:.1f}) scale({s:.3f})">{"".join(out)}</g>'


def bento(cal, lang, theme, photo):
    c, t = THEMES[theme], TXT[lang]
    body = []
    # hero with photo
    b = box(0, 0, 2, 2)
    x, y, w, h = b
    ph_h = 300
    ph_w = ph_h * 300 / 375
    body.append(f'<clipPath id="hc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22"/></clipPath>'
                f'<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".45" stop-color="#fff"/></linearGradient>'
                f'<mask id="pm"><rect x="{x+w-ph_w+10:.0f}" y="{y}" width="{ph_w:.0f}" height="{h}" fill="url(#fade)"/></mask>')
    body.append(tile(b, c["hero"], c["hero_line"]))
    body.append(f'<g clip-path="url(#hc)"><image href="{photo}" x="{x+w-ph_w+10:.0f}" y="{y+h-ph_h+12:.0f}" width="{ph_w:.0f}" height="{ph_h}" mask="url(#pm)" opacity=".95"/></g>')
    body.append(label(x + 24, y + 38, t["hi"], c["hero_mute"]))
    body.append(T(x + 22, y + 150, "Jevin", 50, "display", c["hero_ink"], max_w=230, sp=-1))
    body.append(T(x + 22, y + 200, "Talaviya", 50, "display", c["hero_ink"], max_w=240, sp=-1))
    for i, line in enumerate(t["desc"]):
        body.append(T(x + 24, y + 238 + i * 21, line, 14.5, "text", c["hero_mute"], max_w=250))

    # hackathon
    x, y, w, h = b = box(2, 0)
    body.append(tile(b, c["blue"], c["blue"]))
    body += [label(x + 20, y + 32, t["hack"], c["blue_mute"]), T(x + 18, y + 86, "#1", 48, "display", c["blue_ink"], sp=-1)]
    body += [T(x + 20, y + 112 + i * 18, s, 13, "text", c["blue_mute"]) for i, s in enumerate(t["hack_sub"])]

    # status
    x, y, w, h = b = box(3, 0)
    body.append(tile(b, c["green"], c["green_line"]))
    pw = FONTS["bold"].width(t["open"], 13) + 40
    body += [label(x + 20, y + 32, t["status"], c["mute"]),
             f'<rect x="{x+20}" y="{y+48}" width="{pw:.0f}" height="30" rx="15" fill="{c["pill"]}"/>',
             f'<circle class="pulse" cx="{x+36}" cy="{y+63}" r="4" fill="{c["green_dot"]}"/><circle cx="{x+36}" cy="{y+63}" r="4" fill="{c["green_dot"]}"/>',
             T(x + 48, y + 68, t["open"], 13, "bold", c["ink"])]
    body += [T(x + 20, y + 106 + i * 18, s, 12.5, "text", c["mute"], max_w=176) for i, s in enumerate(t["status_sub"])]

    # now building
    x, y, w, h = b = box(2, 1, 2)
    body.append(tile(b, c["amber"], c["amber_line"]))
    body += [label(x + 20, y + 32, t["now"], c["mute"]), T(x + 20, y + 64, t["now_t"], 20, "title", c["ink"], max_w=390),
             T(x + 20, y + 88, t["now_d"], 13, "text", c["mute"], max_w=394)]
    cx = x + 20
    for chip in ("Python", "uv", "pytest", "mypy", "Ruff"):
        cw = FONTS["mono"].width(chip, 11.5) + 18
        body += [f'<rect x="{cx:.1f}" y="{y+106}" width="{cw:.1f}" height="24" rx="12" fill="{c["chip"]}" stroke="{c["amber_line"]}"/>',
                 T(cx + 9, y + 122, chip, 11.5, "mono", c["ink"])]
        cx += cw + 6

    # 3D contributions
    x, y, w, h = b = box(0, 2, 2, 2)
    body.append(tile(b, c["tile"], c["line"]))
    total = f"{cal['totalContributions']:,}".replace(",", "." if lang == "de" else ",")
    body += [label(x + 24, y + 36, t["contrib"], c["mute"]),
             T(x + w - 24, y + 50, total, 34, "display", c["ink"], "end", sp=-.5),
             T(x + w - 24, y + 70, t["contrib_sub"], 12, "text", c["mute"], "end")]
    body.append(city(cal, c, x + 18, y + 82, w - 36, h - 112))
    body.append(T(x + 24, y + h - 18, f"{t['weeks']}  /  {t['upd']} {dt.date.today().isoformat()}", 10.5, "text", c["mute"]))

    # small number tiles
    for col, key, big, sub in ((2, "job", "200", "job_sub"), (3, "sign", "85%", "sign_sub")):
        x, y, w, h = b = box(col, 2)
        body.append(tile(b, c["tile"], c["line"]))
        body += [label(x + 20, y + 32, t[key], c["mute"]), T(x + 18, y + 84, big, 46, "display", c["ink"], sp=-1)]
        body += [T(x + 20, y + 110 + i * 18, s, 12.5, "text", c["mute"], max_w=176) for i, s in enumerate(t[sub])]

    # stack
    x, y, w, h = b = box(2, 3, 2)
    body.append(tile(b, c["tile"], c["line"]))
    body.append(label(x + 20, y + 32, t["stack"], c["mute"]))
    icons = ["python", "tensorflow", "scikitlearn", "opencv", "fastapi", "react", "postgresql", "docker", "googlegemini", "supabase"]
    for i, ic in enumerate(icons):
        body.append(f'<g class="ic" style="animation-delay:{i*.08:.2f}s">{icon(ic, x + 20 + i * 39.5, y + 52, 26, c["ink"])}</g>')
    body += [T(x + 20, y + 112, "Python  TensorFlow  scikit-learn  OpenCV  FastAPI", 11.5, "mono", c["mute"], max_w=394),
             T(x + 20, y + 130, "React  PostgreSQL  Docker  Gemini  Supabase  RAG", 11.5, "mono", c["mute"], max_w=394)]

    # featured projects
    for col, name, d in ((0, "Swisscom AI Chatbot", "sw_d"), (2, "BrewHub", "bh_d")):
        x, y, w, h = b = box(col, 4, 2)
        body.append(tile(b, c["tile"], c["line"]))
        body += [label(x + 24, y + 34, t["feat"], c["mute"]), T(x + 24, y + 70, name, 22, "title", c["ink"])]
        body += [T(x + 24, y + 98 + i * 19, s, 13, "text", c["mute"], max_w=388) for i, s in enumerate(t[d])]

    # based in
    x, y, w, h = b = box(0, 5, 4, h=104)
    body.append(tile(b, c["base"], c["base"] if theme == "light" else c["line"]))
    body += [label(x + 24, y + 36, t["based"], c["base_mute"]), T(x + 24, y + 72, t["place"], 24, "title", c["base_ink"]),
             T(x + w - 24, y + 66, t["langs"], 13, "text", c["base_mute"], "end")]
    # small map pin
    px = x + 24 + FONTS["title"].width(t["place"], 24) + 18
    body.append(f'<path d="M{px} {y+50}a8 8 0 0 1 16 0c0 6-8 14-8 14s-8-8-8-14z" fill="#e5533d"/><circle cx="{px+8}" cy="{y+50}" r="3" fill="{c["base"]}"/>')

    H = 5 * (ROW + GAP) + 104
    css = (".bar{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1.2s cubic-bezier(.2,.8,.2,1) backwards}"
           "@keyframes grow{from{transform:scaleY(.05)}}"
           ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}"
           "@keyframes pulse{from{transform:scale(1);opacity:.6}to{transform:scale(3.2);opacity:0}}"
           "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    title = "Jevin Talaviya: " + " ".join(t["desc"])
    (OUT / f"bento-{lang}-{theme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
        f'<title>{title}</title><style>{css}</style>{"".join(body)}</svg>', encoding="utf-8")


if __name__ == "__main__":
    cal = fetch()
    for theme in ("light", "dark"):
        photo = photo_uri(THEMES[theme]["hero"])
        for lang in ("en", "de"):
            bento(cal, lang, theme, photo)
    print("bento written to", OUT)
