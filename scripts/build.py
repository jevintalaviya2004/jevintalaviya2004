"""Draws all SVG files in assets/ for the profile README (English and German).

Usage:  pip install pillow numpy fonttools uharfbuzz
        python scripts/build.py <folder with portrait.png, serif.ttf, serif-i.ttf, sora.ttf, icons/*.svg>

Fonts: Instrument Serif and Sora (Google Fonts, OFL). Icons: simple-icons (CC0).
Text is converted to paths, because GitHub does not load web fonts inside images.
"""
import random, re, sys
from pathlib import Path
import numpy as np
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)
BG, GOLD, TEXT, SOFT, GREY = "#0b0b0d", "#e8b45a", "#f2efe8", "#c9c6be", "#9d9a94"


class Font:
    def __init__(self, tt, tmp):
        tt.save(tmp)
        self.glyphs, self.order = tt.getGlyphSet(), tt.getGlyphOrder()
        self.upm = tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(tmp))))

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def width(self, text, size):
        return sum(p.x_advance for _, p in self.shape(text)) * size / self.upm


FONTS = {"serif": Font(TTFont(SRC / "serif.ttf"), SRC / "_serif.ttf"),
         "italic": Font(TTFont(SRC / "serif-i.ttf"), SRC / "_italic.ttf")}
for name, wght in (("sans", 400), ("bold", 600)):
    FONTS[name] = Font(instantiateVariableFont(TTFont(SRC / "sora.ttf"), {"wght": wght}), SRC / f"_{name}.ttf")


def T(x, y, text, size, font="sans", fill=TEXT, anchor="start", max_w=None):
    f = FONTS[font]
    w = f.width(text, size)
    if max_w and w > max_w:
        raise SystemExit(f"text too wide ({w:.0f} > {max_w}): {text}")
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    pen, cx = SVGPathPen(f.glyphs, ntos=lambda v: str(round(v))), 0
    for info, pos in f.shape(text):
        f.glyphs[f.order[info.codepoint]].draw(TransformPen(pen, (1, 0, 0, 1, cx + pos.x_offset, pos.y_offset)))
        cx += pos.x_advance
    s = size / f.upm
    return f'<path fill="{fill}" transform="translate({x:.1f} {y}) scale({s:.5f} {-s:.5f})" d="{pen.getCommands()}"/>'


def icon(name, x, y, size, fill=GOLD):
    p = SRC / "icons" / f"{name}.svg"
    if not p.exists():  # no logo: gold diamond, as on the website
        r, c = size * .36, size / 2
        return f'<path d="M{x+c} {y+c-r}l{r} {r}l{-r} {r}l{-r} {-r}z" fill="none" stroke="{fill}" stroke-width="1.6"/>'
    d = re.search(r' d="([^"]+)"', p.read_text()).group(1)
    return f'<path fill="{fill}" transform="translate({x} {y}) scale({size/24:.4f})" d="{d}"/>'


def svg(name, w, h, body, title, css="", r=16, gap=0):
    """gap: empty space below, so that images do not touch when they wrap."""
    calm = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h+gap}" width="{w}" height="{h+gap}" role="img">'
        f'<title>{title}</title><style>{css}{calm}</style>'
        f'<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>'
        f'<radialGradient id="g"><stop stop-color="{GOLD}" stop-opacity=".16"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient></defs>'
        f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}</g>'
        f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="{r-.5}" fill="none" stroke="{GOLD}" stroke-opacity=".3" stroke-width="1.5"/></svg>',
        encoding="utf-8")


# ---------- banner ----------
def portrait(x0, y0, height, pitch):
    """Dots that fly together into the portrait, then a gold wave that runs through them."""
    rnd = random.Random(7)
    im = Image.open(SRC / "portrait.png").convert("LA")
    rows = int(height / pitch)
    cols = int(rows * im.width / im.height)
    a = np.asarray(im.resize((cols, rows), Image.LANCZOS)).astype(float) / 255
    lum, alpha = a[..., 0], a[..., 1]
    lo, hi = np.percentile(lum[alpha > .5], [2, 98])
    lum = np.clip((lum - lo) / (hi - lo), 0, 1) ** .85
    levels = [("#4b4943", 1.1), ("#77736a", 1.4), ("#a8a397", 1.75), ("#d5cfc1", 2.1), ("#f7f1e4", 2.45)]
    n_groups, n_bands = 9, 18
    groups, bands = {}, {}
    cx, cy = cols / 2, rows * .42
    far = np.hypot(cx, rows - cy)
    for r in range(rows):
        for c in range(cols):
            if alpha[r, c] < .5:
                continue
            v = lum[r, c]
            if v < .12 and rnd.random() > .55:
                continue
            lv = min(4, int(v * 5))
            pt = (round(x0 + c * pitch + rnd.uniform(-.5, .5)), round(y0 + r * pitch + rnd.uniform(-.5, .5)))
            groups.setdefault((lv, rnd.randrange(n_groups)), []).append(pt)
            if (r + c) % 2 == 0 and v > .2:
                bands.setdefault(int(np.hypot(c - cx, r - cy) / far * n_bands), []).append(pt)

    def path(pts):
        out, px, py = [], 0, 0
        for x, y in pts:  # relative moves keep the file small
            out.append(f"m{x-px} {y-py}h0".replace(" -", "-"))
            px, py = x, y
        return "".join(out)

    body, css = [], ""
    for i, ((lv, _), pts) in enumerate(sorted(groups.items())):
        col, sw = levels[lv]
        dx, dy, d = rnd.randint(-420, 160), rnd.randint(-200, 200), rnd.uniform(0, .7)
        css += f".p{i}{{--x:{dx}px;--y:{dy}px;animation-delay:{d:.2f}s}}"
        body.append(f'<path class="p p{i}" stroke="{col}" stroke-width="{sw}" d="{path(pts)}"/>')
    css += (".p{animation:fly 2.4s cubic-bezier(.2,.8,.2,1) both}"
            "@keyframes fly{from{transform:translate(var(--x),var(--y));opacity:0}to{transform:none;opacity:1}}"
            ".w{opacity:0;animation:wave 7s linear infinite}@keyframes wave{0%,16%,100%{opacity:0}6%{opacity:.95}}")
    for b, pts in sorted(bands.items()):
        body.append(f'<path class="w" style="animation-delay:{3+b*.085:.2f}s" stroke="#ffc76a" stroke-width="2.3" d="{path(pts)}"/>')
    return f'<g fill="none" stroke-linecap="round">{"".join(body)}</g>', css


def banner(lang):
    eyebrow, lines, title = {
        "en": ("B.Sc. Artificial Intelligence, THD Deggendorf",
               ["I build chatbots that speak.", "I train neural networks.", "Our team won a 24-hour hackathon."],
               "Jevin Talaviya, AI student and ML builder from Deggendorf, Germany"),
        "de": ("B.Sc. Künstliche Intelligenz, THD Deggendorf",
               ["Ich baue Chatbots mit Stimme.", "Ich trainiere neuronale Netze.", "Unser Team gewann einen 24-Stunden-Hackathon."],
               "Jevin Talaviya, KI-Student und ML-Entwickler aus Deggendorf"),
    }[lang]
    dots, css = portrait(770, 26, 500, 3.7)
    rnd = random.Random(3)
    dust = "".join(f'<circle class="d" style="animation-delay:{rnd.uniform(0,6):.1f}s" cx="{rnd.randint(20,1180)}" cy="{rnd.randint(16,420)}" r="{rnd.choice([1,1.3,1.8])}" fill="{GOLD}"/>' for _ in range(34))
    css += (".d{opacity:.2;animation:tw 6s ease-in-out infinite}@keyframes tw{50%{opacity:.75}}"
            ".l{opacity:0;animation:say 12s infinite}.l0{opacity:1}"
            "@keyframes say{0%{opacity:0;transform:translateY(10px)}4%,30%{opacity:1;transform:none}34%,100%{opacity:0;transform:translateY(-10px)}}"
            ".u{transform-box:fill-box;transform-origin:left;animation:draw 1.6s .4s cubic-bezier(.7,0,.2,1) both}@keyframes draw{from{transform:scaleX(0)}}")
    say = "".join(f'<g class="l l{i}" style="animation-delay:{i*4}s">{T(66, 330, s, 37, "italic", TEXT, max_w=700)}</g>' for i, s in enumerate(lines))
    body = (f'<ellipse cx="960" cy="200" rx="520" ry="380" fill="url(#g)"/>{dust}{dots}'
            + T(66, 112, eyebrow, 24, "sans", GOLD, max_w=700)
            + T(66, 232, "Jevin Talaviya", 126, "serif", max_w=720)
            + f'<rect class="u" x="66" y="276" width="120" height="2" fill="{GOLD}"/>' + say)
    svg(f"banner-{lang}.svg", 1200, 430, body, title, css, 22)


# ---------- project cards ----------
def art_brewhub():
    s = f'fill="none" stroke="{GOLD}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"'
    steam = "".join(f'<path class="s" style="animation-delay:{i*.7}s" {s} d="M{x} 58c-7-9 7-15 0-26"/>' for i, x in enumerate((296, 314, 332)))
    return (f'<path {s} d="M280 70h68v26a24 24 0 0 1-24 24h-20a24 24 0 0 1-24-24z"/><path {s} d="M348 78h8a11 11 0 0 1 0 24h-9"/><path {s} d="M270 132h88"/>{steam}',
            ".s{animation:st 3s ease-in-out infinite}@keyframes st{0%{opacity:0;transform:translateY(8px)}45%{opacity:1}100%{opacity:0;transform:translateY(-9px)}}")


def art_voice():
    rnd, out = random.Random(5), ""
    for i in range(20):
        h = 14 + 66 * abs(np.sin(i * .52)) * rnd.uniform(.6, 1)
        out += f'<rect class="v" style="animation-delay:-{rnd.uniform(0,2):.2f}s" x="{232+i*7.2:.1f}" y="{80-h/2:.1f}" width="3.4" height="{h:.1f}" rx="1.7" fill="{GOLD if i%3 else TEXT}"/>'
    return out, ".v{transform-box:fill-box;transform-origin:center;animation:vo 1.3s ease-in-out infinite alternate}@keyframes vo{from{transform:scaleY(.25)}}"


def art_salary():
    rnd = random.Random(11)
    dots = ""
    for i in range(30):
        x = rnd.uniform(246, 366)
        y = 122 - (x - 246) * .62 + rnd.gauss(0, 9)
        dots += f'<circle class="o" style="animation-delay:{i*.05:.2f}s" cx="{x:.0f}" cy="{y:.0f}" r="2.4" fill="{SOFT}"/>'
    return (f'<path d="M238 34v98h136" fill="none" stroke="{GREY}" stroke-width="1.4"/>{dots}'
            f'<path class="r" pathLength="1" d="M244 124L370 45" stroke="{GOLD}" stroke-width="3" stroke-linecap="round"/>',
            ".o{animation:in .6s both}@keyframes in{from{opacity:0}}.r{stroke-dasharray:1;animation:re 6s 1s ease-in-out infinite both}@keyframes re{0%{stroke-dashoffset:1}35%,100%{stroke-dashoffset:0}}")


def art_sign():
    out, n = "", 0
    for x, y, k, cell in ((236, 42, 6, 12), (318, 54, 4, 12), (374, 60, 1, 0)):
        for r in range(k if cell else 5):
            for c in range(k if cell else 1):
                if cell:
                    out += f'<rect class="k" style="animation-delay:{(c+r)*.12+(n*.9):.2f}s" x="{x+c*cell}" y="{y+r*cell}" width="9.5" height="9.5" rx="2" fill="{GOLD}"/>'
                else:
                    out += f'<circle class="k" style="animation-delay:{1.8+r*.12:.2f}s" cx="{x}" cy="{y-10+r*14}" r="4" fill="{TEXT}"/>'
        n += 1
    return out, ".k{opacity:.3;animation:ke 3.6s ease-in-out infinite}@keyframes ke{0%,45%,100%{opacity:.22}18%{opacity:1}}"


CARDS = {
    "brewhub": (art_brewhub, "BrewHub", "FastAPI · React · Supabase · Vercel", {
        "en": ("24 h", "Winner, Bayerwald Hackathon 2026", ["Coffee ordering app for offices with an admin", "area and reports. Team of 7. My role: backend."]),
        "de": ("24 h", "Sieger, Bayerwald Hackathon 2026", ["Kaffee-Bestell-App für Büros mit Admin-Bereich", "und Berichten. 7er-Team. Meine Rolle: Backend."])}),
    "voice": (art_voice, "Swisscom AI Chatbot", "RAG · OpenAI API · Deepgram · Python", {
        "en": ("1–2 s", "University project with Swisscom, 2025", ["Voice chatbot for a 65-page document. The team", "cut the answer time from 3–4 s. My part: speech."]),
        "de": ("1–2 s", "Studienprojekt mit Swisscom, 2025", ["Sprach-Chatbot für ein 65-seitiges Dokument.", "Vorher 3–4 s Antwortzeit. Mein Teil: Sprache."])}),
    "salary": (art_salary, "Salary Prediction", "scikit-learn · pandas · Random Forest", {
        "en": ("0.75", "R² score, up from 0.51. Own project, 2026", ["Cleaned a messy Kaggle dataset and compared", "three hyperparameter optimization methods."]),
        "de": ("0,75", "R², vorher 0,51. Eigenes Projekt, 2026", ["Kaggle-Datensatz bereinigt und drei Methoden", "der Hyperparameter-Optimierung verglichen."])}),
    "sign": (art_sign, "Sign Language Recognition", "TensorFlow · Keras · OpenCV · TTS", {
        "en": ("85%", "Test accuracy. University project, 2025", ["CNN trained on 93,000 images. It recognizes", "gestures in real time and speaks the result."]),
        "de": ("85 %", "Testgenauigkeit. Studienprojekt, 2025", ["CNN, trainiert mit 93.000 Bildern. Erkennt", "Gesten in Echtzeit und spricht das Ergebnis."])}),
}


def cards(lang):
    for key, (art, name, tech, txt) in CARDS.items():
        big, eyebrow, desc = txt[lang]
        a, css = art()
        body = (f'<ellipse cx="320" cy="70" rx="220" ry="150" fill="url(#g)"/>{a}'
                + T(23, 104, big, 82, "serif", max_w=200) + T(24, 160, eyebrow, 13.5, "sans", GOLD, max_w=352)
                + T(24, 196, name, 32, "serif", max_w=352)
                + "".join(T(24, 224 + i * 21, l, 14, "sans", SOFT, max_w=354) for i, l in enumerate(desc))
                + T(24, 278, tech, 12.5, "sans", GREY, max_w=352))
        svg(f"{key}-{lang}.svg", 400, 298, body, f"{name}: {big}. {eyebrow}. {' '.join(desc)}", css, gap=8)


# ---------- skills ----------
SKILLS = {
    "ml": ({"en": "Machine learning", "de": "Machine Learning"},
           [("tensorflow", "TensorFlow"), ("keras", "Keras"), ("scikitlearn", "scikit-learn"), ("opencv", "OpenCV"), ("numpy", "NumPy"), ("pandas", "pandas")]),
    "genai": ({"en": "Generative AI", "de": "Generative KI"},
              [("openai", "OpenAI API"), ("googlegemini", "Gemini API"), ("claude", "Claude API"), ("n8n", "n8n"), ("-", "RAG"), ("-", "Deepgram")]),
    "web": ({"en": "Backend and web", "de": "Backend und Web"},
            [("python", "Python"), ("fastapi", "FastAPI"), ("react", "React"), ("javascript", "JavaScript"), ("nodedotjs", "Node.js"), ("socketdotio", "Socket.IO")]),
    "cloud": ({"en": "Data and cloud", "de": "Daten und Cloud"},
              [("postgresql", "PostgreSQL"), ("supabase", "Supabase"), ("sqlite", "SQLite"), ("docker", "Docker"), ("vercel", "Vercel"), ("githubactions", "CI/CD")]),
}


def skills(lang):
    css = ".i{animation:gl 6s ease-in-out infinite}@keyframes gl{0%,30%,100%{opacity:.72}12%{opacity:1}}"
    for key, (title, items) in SKILLS.items():
        body = '<ellipse cx="60" cy="0" rx="260" ry="130" fill="url(#g)"/>' + T(24, 48, title[lang], 30, "serif")
        for i, (ic, label) in enumerate(items):
            x, y = 24 + (i % 3) * 120, 76 + (i // 3) * 46
            body += f'<g class="i" style="animation-delay:{i*.35:.2f}s">{icon(ic, x, y, 22)}</g>' + T(x + 30, y + 16, label, 13, "sans", TEXT, max_w=88)
        svg(f"skills-{key}-{lang}.svg", 400, 168, body, f"{title[lang]}: " + ", ".join(l for _, l in items), css, gap=8)


# ---------- buttons ----------
def buttons():
    s = f'fill="none" stroke="{GOLD}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
    globe = f'<g {s}><circle cx="34" cy="24" r="10"/><ellipse cx="34" cy="24" rx="4.4" ry="10"/><path d="M24 24h20"/></g>'
    mail = f'<g {s}><rect x="23" y="16" width="22" height="16" rx="2.5"/><path d="M24 18l10 8l10-8"/></g>'
    for key, ic, label in (("website", globe, "Portfolio"), ("linkedin", icon("linkedin", 24, 14, 20), "LinkedIn"), ("email", mail, "Email")):
        svg(f"button-{key}.svg", 170, 48, ic + T(98, 29.5, label, 15, "bold", TEXT, "middle"), label, r=24, gap=6)


for lang in ("en", "de"):
    banner(lang)
    cards(lang)
    skills(lang)
buttons()
print(f"{len(list(OUT.glob('*.svg')))} files, {sum(p.stat().st_size for p in OUT.glob('*.svg'))//1024} KB")
