"""Draws the static neon SVGs in assets/ (English and German).

Usage:  pip install fonttools brotli
        python scripts/neon.py
"""
import json, math, random
from pathlib import Path

from neonlib import (BG, CYAN, MAGENTA, PURPLE, LIME, TEXT, SOFT, GREY,
                     T, chips, icon, svg, text_width, HERE)

OUT = HERE.parent / "assets"
OUT.mkdir(exist_ok=True)


# ---------- banner with typing animation ----------
def portrait(dy):
    pts = json.loads((HERE / "portrait.json").read_text())
    rnd = random.Random(7)
    widths = [1.1, 1.4, 1.75, 2.1, 2.45]
    alphas = [.28, .5, .72, .9, 1]
    groups = {}
    for x, y, lv in pts:
        groups.setdefault((lv, rnd.randrange(8)), []).append((x, y + dy))

    def path(p):
        out, px, py = [], 0, 0
        for x, y in p:
            out.append(f"m{x-px} {y-py}h0".replace(" -", "-"))
            px, py = x, y
        return "".join(out)

    body, css = [], ""
    for i, ((lv, _), p) in enumerate(sorted(groups.items())):
        dx, dyy, d = rnd.randint(-420, 160), rnd.randint(-200, 200), rnd.uniform(0, .7)
        css += f".p{i}{{--x:{dx}px;--y:{dyy}px;animation-delay:{d:.2f}s}}"
        body.append(f'<path class="p p{i}" stroke-opacity="{alphas[lv]}" stroke-width="{widths[lv]}" d="{path(p)}"/>')
    css += (".p{animation:fly 2.4s cubic-bezier(.2,.8,.2,1) both}"
            "@keyframes fly{from{transform:translate(var(--x),var(--y));opacity:0}to{transform:none;opacity:1}}"
            ".holo{animation:fl 9s 3s infinite}@keyframes fl{0%,90%,94%,100%{opacity:1}91%,93%{opacity:.55}92%{opacity:.85}}")
    return f'<g class="holo" fill="none" stroke="url(#pg)" stroke-linecap="round">{"".join(body)}</g>', css


def banner(lang):
    W, H, HOR = 1200, 460, 388
    eyebrow, phrases, title = {
        "en": ("B.Sc. Artificial Intelligence · TH Deggendorf",
               ["ML engineer in the making", "I build chatbots that speak", "Our team won a 24 h hackathon", "Open to Werkstudent roles"],
               "Jevin Talaviya, AI student and ML builder from Deggendorf, Germany"),
        "de": ("B.Sc. Künstliche Intelligenz · TH Deggendorf",
               ["Angehender ML Engineer", "Ich baue Chatbots mit Stimme", "Unser Team gewann den Hackathon", "Offen für Werkstudentenstellen"],
               "Jevin Talaviya, KI-Student und ML-Entwickler aus Deggendorf"),
    }[lang]
    css = ""
    # synthwave sun behind the portrait
    sun_cx, sun_cy, sun_r = 968, 200, 150
    slits = "".join(f'<rect x="{sun_cx-sun_r}" y="{sun_cy+8+i*22}" width="{2*sun_r}" height="{4+i*2.2:.1f}" fill="{BG}"/>' for i in range(7))
    sun = (f'<defs><linearGradient id="sun" x1="0" y1="{sun_cy-sun_r}" x2="0" y2="{sun_cy+sun_r}" gradientUnits="userSpaceOnUse">'
           f'<stop stop-color="{MAGENTA}"/><stop offset=".55" stop-color="{PURPLE}"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></linearGradient>'
           f'<linearGradient id="pg" x1="0" y1="20" x2="0" y2="460" gradientUnits="userSpaceOnUse"><stop stop-color="{CYAN}"/><stop offset=".55" stop-color="#bfefff"/><stop offset="1" stop-color="{MAGENTA}"/></linearGradient>'
           f'<linearGradient id="fade" x1="0" y1="{HOR}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse"><stop stop-color="{BG}"/><stop offset=".6" stop-color="{BG}" stop-opacity="0"/></linearGradient></defs>'
           f'<circle cx="{sun_cx}" cy="{sun_cy}" r="{sun_r}" fill="url(#sun)" opacity=".34" filter="url(#glow2)"/>{slits}')
    # grid floor
    vx = 968
    grid = "".join(f'<line x1="{vx+(x-vx)*.12:.0f}" y1="{HOR}" x2="{x}" y2="{H}" />' for x in range(-560, 1800, 70))
    moving = "".join(f'<line class="hl" style="animation-delay:-{i*.5:.1f}s" x1="0" y1="{HOR}" x2="{W}" y2="{HOR}"/>' for i in range(8))
    css += (".hl{animation:floor 4s cubic-bezier(.55,0,1,1) infinite}"
            f"@keyframes floor{{from{{transform:translateY(0);opacity:0}}20%{{opacity:.8}}to{{transform:translateY({H-HOR}px);opacity:1}}}}")
    floor = (f'<g stroke="{MAGENTA}" stroke-opacity=".55" stroke-width="1.2">{grid}{moving}</g>'
             f'<rect y="{HOR}" width="{W}" height="{H-HOR}" fill="url(#fade)"/>'
             f'<line x1="0" y1="{HOR}" x2="{W}" y2="{HOR}" stroke="{MAGENTA}" stroke-width="1.5" filter="url(#glow)"/>')
    dots, pcss = portrait(-34)
    css += pcss
    scan = (f'<rect class="scan" x="760" y="0" width="420" height="3" fill="{CYAN}" opacity=".7" filter="url(#glow)"/>')
    css += ".scan{animation:scan 5s 2.6s linear infinite both}@keyframes scan{from{transform:translateY(10px);opacity:0}10%{opacity:.7}85%{opacity:.7}to{transform:translateY(400px);opacity:0}}"
    rnd = random.Random(3)
    dust = "".join(f'<circle class="d" style="animation-delay:{rnd.uniform(0,6):.1f}s" cx="{rnd.randint(20,1180)}" cy="{rnd.randint(16,370)}" '
                   f'r="{rnd.choice([1,1.3,1.8])}" fill="{rnd.choice([CYAN, MAGENTA, PURPLE])}"/>' for _ in range(40))
    css += ".d{opacity:.2;animation:tw 6s ease-in-out infinite}@keyframes tw{50%{opacity:.9}}"

    # typing line: one clip and one cursor per phrase, all on one 18 s timeline
    size, base_y, x_prompt = 24, 352, 66
    cw = text_width("a", size)
    x0 = x_prompt + text_width("$ ", size)
    slot = 100 / len(phrases)
    typing = T(x_prompt, base_y, "$", size, "monob", LIME)
    defs = ""
    for i, ph in enumerate(phrases):
        n = len(ph)
        if x0 + n * cw > 740:
            raise SystemExit(f"phrase too long: {ph}")
        s = i * slot
        k = [s, s + 8.3, s + 20, s + 23.3]
        frames = lambda a, b: (f"0%,{k[0]:.2f}%{{transform:{a}}}{k[1]:.2f}%,{k[2]:.2f}%{{transform:{b}}}{k[3]:.2f}%,100%{{transform:{a}}}")
        css += (f".ty{i}{{transform-box:fill-box;transform-origin:left;animation:ty{i} 18s steps({n},end) infinite}}"
                f"@keyframes ty{i}{{{frames('scaleX(0)', 'scaleX(1)')}}}"
                f".cu{i}{{animation:cu{i} 18s steps({n},end) infinite}}"
                f"@keyframes cu{i}{{{frames('translateX(0)', f'translateX({n*cw:.1f}px)')}}}"
                f".sl{i}{{animation:sl{i} 18s linear infinite}}"
                f"@keyframes sl{i}{{0%{{opacity:{1 if i == 0 else 0}}}{max(s-.01,0):.2f}%{{opacity:{1 if i == 0 else 0}}}{s:.2f}%{{opacity:1}}{k[3]+.3:.2f}%{{opacity:1}}{k[3]+.4:.2f}%,100%{{opacity:0}}}}")
        defs += f'<clipPath id="k{i}"><rect class="ty{i}" x="{x0:.1f}" y="{base_y-28}" width="{n*cw:.1f}" height="38"/></clipPath>'
        typing += f'<g clip-path="url(#k{i})">{T(x0, base_y, ph, size, "mono", TEXT)}</g>'
        typing += (f'<g class="sl{i}"><g class="cu{i}"><rect class="bl" x="{x0+2:.1f}" y="{base_y-21}" width="{cw-3:.1f}" height="26" '
                   f'fill="{CYAN}" filter="url(#glow)"/></g></g>')
    css += ".bl{animation:bl 1s steps(1) infinite}@keyframes bl{50%{opacity:0}}"
    css += ".nm{animation:nm 6s ease-in-out infinite}@keyframes nm{50%{opacity:.82}}"

    body = (f'<defs>{defs}</defs><ellipse cx="300" cy="200" rx="420" ry="260" fill="url(#ga)"/>{sun}{floor}{dust}{dots}{scan}'
            + T(66, 92, "> whoami", 18, "mono", CYAN)
            + f'<g class="nm" filter="url(#glow2)">'
            + T(62, 178, "JEVIN", 78, "display", "url(#ng)", max_w=690)
            + T(62, 262, "TALAVIYA", 78, "display", "url(#ng)", max_w=690) + '</g>'
            + f'<defs><linearGradient id="ng" x1="60" x2="560" gradientUnits="userSpaceOnUse"><stop stop-color="{CYAN}"/><stop offset=".5" stop-color="#8f8bff"/><stop offset="1" stop-color="{MAGENTA}"/></linearGradient></defs>'
            + T(66, 304, eyebrow, 17, "mono", SOFT, max_w=690)
            + typing)
    svg(OUT / f"banner-{lang}.svg", W, H, body, title, css, 22)


# ---------- section headers ----------
HEADERS = {
    "projects": ("01", {"en": "PROJECTS", "de": "PROJEKTE"}, CYAN),
    "skills": ("02", {"en": "SKILLS", "de": "SKILLS"}, MAGENTA),
    "stats": ("03", {"en": "GITHUB STATS", "de": "GITHUB-STATISTIK"}, PURPLE),
    "activity": ("04", {"en": "ACTIVITY", "de": "AKTIVITÄT"}, LIME),
}


def headers(lang):
    for key, (num, name, col) in HEADERS.items():
        label = name[lang]
        w = text_width(label, 30, "head", 3)
        x_line = 150 + w + 24
        css = (".ln{transform-box:fill-box;transform-origin:left;animation:ln 2s .3s cubic-bezier(.7,0,.2,1) both}@keyframes ln{from{transform:scaleX(0)}}"
               ".sq{animation:bl 1.2s steps(1) infinite}@keyframes bl{50%{opacity:0}}")
        body = (T(28, 54, f"// {num}", 18, "mono", col)
                + f'<g filter="url(#glow)">{T(150, 56, label, 30, "head", TEXT, spacing=3)}</g>'
                + f'<rect class="ln" x="{x_line:.0f}" y="44" width="{1150-x_line:.0f}" height="2" fill="url(#bd)" filter="url(#glow)"/>'
                + f'<rect class="sq" x="1158" y="38" width="14" height="14" fill="{col}" filter="url(#glow)"/>')
        svg(OUT / f"h-{key}-{lang}.svg", 1200, 84, body, label, css, 16, a=col, b=MAGENTA if col != MAGENTA else CYAN, run=False)


# ---------- buttons ----------
def buttons():
    for key, ic, label, col in (
            ("website", "globe", "Portfolio", CYAN),
            ("linkedin", "linkedin", "LinkedIn", PURPLE),
            ("email", "mail", "Email", MAGENTA)):
        s = f'fill="none" stroke="{col}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
        art = {"globe": f'<g {s}><circle cx="36" cy="24" r="10"/><ellipse cx="36" cy="24" rx="4.4" ry="10"/><path d="M26 24h20"/></g>',
               "mail": f'<g {s}><rect x="25" y="16" width="22" height="16" rx="2.5"/><path d="M26 18l10 8l10-8"/></g>',
               "linkedin": icon("linkedin", 26, 14, 20, col)}[ic]
        body = f'<rect width="170" height="48" fill="{col}" fill-opacity=".07"/><g filter="url(#glow)">{art}</g>' + T(100, 30, label, 15, "monob", TEXT, "middle")
        svg(OUT / f"button-{key}.svg", 170, 48, body, label, r=24, gap=6, a=col, b=col)


# ---------- project art (top right of each card) ----------
def art_brewhub(c):
    s = f'fill="none" stroke="{c}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"'
    steam = "".join(f'<path class="s" style="animation-delay:{i*.7}s" {s} d="M{x} 58c-7-9 7-15 0-26"/>' for i, x in enumerate((296, 314, 332)))
    return (f'<g filter="url(#glow)"><path {s} d="M280 70h68v26a24 24 0 0 1-24 24h-20a24 24 0 0 1-24-24z"/><path {s} d="M348 78h8a11 11 0 0 1 0 24h-9"/><path {s} d="M270 132h88"/>{steam}</g>',
            ".s{animation:st 3s ease-in-out infinite}@keyframes st{0%{opacity:0;transform:translateY(8px)}45%{opacity:1}100%{opacity:0;transform:translateY(-9px)}}")


def art_voice(c):
    rnd, out = random.Random(5), ""
    for i in range(20):
        h = 14 + 66 * abs(math.sin(i * .52)) * rnd.uniform(.6, 1)
        out += f'<rect class="v" style="animation-delay:-{rnd.uniform(0,2):.2f}s" x="{232+i*7.2:.1f}" y="{80-h/2:.1f}" width="3.4" height="{h:.1f}" rx="1.7" fill="{c if i%3 else TEXT}"/>'
    return f'<g filter="url(#glow)">{out}</g>', ".v{transform-box:fill-box;transform-origin:center;animation:vo 1.3s ease-in-out infinite alternate}@keyframes vo{from{transform:scaleY(.25)}}"


def art_salary(c):
    rnd = random.Random(11)
    dots = ""
    for i in range(30):
        x = rnd.uniform(246, 366)
        y = 122 - (x - 246) * .62 + rnd.gauss(0, 9)
        dots += f'<circle class="o" style="animation-delay:{i*.05:.2f}s" cx="{x:.0f}" cy="{y:.0f}" r="2.4" fill="{SOFT}"/>'
    return (f'<path d="M238 34v98h136" fill="none" stroke="{GREY}" stroke-width="1.4"/>{dots}'
            f'<path class="r" pathLength="1" d="M244 124L370 45" stroke="{c}" stroke-width="3" stroke-linecap="round" filter="url(#glow)"/>',
            ".o{animation:in .6s both}@keyframes in{from{opacity:0}}.r{stroke-dasharray:1;animation:re 6s 1s ease-in-out infinite both}@keyframes re{0%{stroke-dashoffset:1}35%,100%{stroke-dashoffset:0}}")


def art_sign(c):
    out, n = "", 0
    for x, y, k, cell in ((236, 42, 6, 12), (318, 54, 4, 12), (374, 60, 1, 0)):
        for r in range(k if cell else 5):
            for col in range(k if cell else 1):
                if cell:
                    out += f'<rect class="k" style="animation-delay:{(col+r)*.12+(n*.9):.2f}s" x="{x+col*cell}" y="{y+r*cell}" width="9.5" height="9.5" rx="2" fill="{c}"/>'
                else:
                    out += f'<circle class="k" style="animation-delay:{1.8+r*.12:.2f}s" cx="{x}" cy="{y-10+r*14}" r="4" fill="{TEXT}"/>'
        n += 1
    return f'<g filter="url(#glow)">{out}</g>', ".k{opacity:.3;animation:ke 3.6s ease-in-out infinite}@keyframes ke{0%,45%,100%{opacity:.22}18%{opacity:1}}"


def art_jobpilot(c):
    """Paper plane that flies along a dashed route and drops envelopes."""
    route = f'<path d="M236 118C270 118 286 60 330 70S380 40 384 30" fill="none" stroke="{GREY}" stroke-width="1.4" stroke-dasharray="4 6"/>'
    plane = (f'<g class="pl"><path d="M0 0l22 8l-22 8l5-8z" fill="{c}" filter="url(#glow)"/><path d="M5 8h17" stroke="{BG}" stroke-width="1.2"/></g>')
    css = (".pl{offset-path:path('M236 118C270 118 286 60 330 70S380 40 384 30');offset-rotate:auto;animation:pl 4.5s ease-in-out infinite}"
           "@keyframes pl{0%{offset-distance:0%;opacity:0}10%{opacity:1}85%{opacity:1}100%{offset-distance:100%;opacity:0}}")
    env = "".join(f'<g class="ev" style="animation-delay:{i*.9:.1f}s"><rect x="{246+i*34}" y="126" width="18" height="12" rx="2" fill="none" stroke="{c}" stroke-width="1.4"/>'
                  f'<path d="M{247+i*34} 127l8 6l8-6" fill="none" stroke="{c}" stroke-width="1.4"/></g>' for i in range(4))
    css += ".ev{opacity:.25;animation:ev 3.6s ease-in-out infinite}@keyframes ev{0%,60%,100%{opacity:.25}20%{opacity:1}}"
    return route + plane + env, css


def art_atsight(c):
    """CV page with a scan line and a check mark."""
    lines = "".join(f'<rect x="276" y="{48+i*12}" width="{[52,64,40,60,48,56,36][i]}" height="4" rx="2" fill="{SOFT}" fill-opacity=".55"/>' for i in range(7))
    page = f'<rect x="266" y="30" width="82" height="106" rx="6" fill="none" stroke="{TEXT}" stroke-opacity=".75" stroke-width="1.6"/>{lines}'
    scan = f'<rect class="sc" x="258" y="34" width="98" height="3" fill="{c}" filter="url(#glow)"/>'
    check = f'<g class="ck"><circle cx="356" cy="122" r="15" fill="{BG}" stroke="{c}" stroke-width="2"/><path d="M349 122l5 5l9-10" fill="none" stroke="{c}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>'
    css = (".sc{animation:sc 3s ease-in-out infinite alternate}@keyframes sc{to{transform:translateY(96px)}}"
           ".ck{filter:url(#glow);animation:ck 6s infinite}@keyframes ck{0%,40%{opacity:0}50%,95%{opacity:1}100%{opacity:0}}")
    return page + scan + check, css


def art_bytebites(c):
    """Chat bubbles that appear one after another."""
    bub = [(236, 34, 92, c, True), (288, 66, 92, TEXT, False), (236, 98, 70, c, True)]
    out = ""
    for i, (x, y, w, col, left) in enumerate(bub):
        tail = f"M{x+12} {y+24}l-6 8l14-8" if left else f"M{x+w-12} {y+24}l6 8l-14-8"
        dots = "".join(f'<circle cx="{x+18+j*12}" cy="{y+12}" r="2.6" fill="{col}"/>' for j in range(3)) if i == 2 else \
            f'<rect x="{x+12}" y="{y+10}" width="{w-30}" height="4" rx="2" fill="{col}" fill-opacity=".7"/>'
        out += (f'<g class="b" style="animation-delay:{i*1.1:.1f}s"><rect x="{x}" y="{y}" width="{w}" height="24" rx="12" fill="none" stroke="{col}" stroke-width="1.6"/>'
                f'<path d="{tail}" fill="none" stroke="{col}" stroke-width="1.6" stroke-linejoin="round"/>{dots}</g>')
    return f'<g filter="url(#glow)">{out}</g>', ".b{animation:bb 5.5s infinite both}@keyframes bb{0%{opacity:0;transform:translateY(6px)}8%,85%{opacity:1;transform:none}95%,100%{opacity:0}}"


def art_fraud(c):
    """Transaction network: one node lights up as an anomaly."""
    rnd = random.Random(4)
    nodes = [(250, 50), (290, 36), (334, 52), (372, 40), (262, 96), (306, 84), (350, 100), (380, 82), (286, 128), (336, 132)]
    edges = [(0, 1), (1, 2), (2, 3), (0, 4), (1, 5), (2, 5), (2, 6), (3, 7), (4, 5), (5, 6), (6, 7), (4, 8), (5, 8), (6, 9), (8, 9)]
    out = "".join(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" stroke="{GREY}" stroke-width="1.2"/>' for a, b in edges)
    out += "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{SOFT}"/>' for x, y in nodes)
    x, y = nodes[6]
    out += (f'<circle class="al" cx="{x}" cy="{y}" r="5" fill="{c}" filter="url(#glow)"/>'
            f'<circle class="ring" cx="{x}" cy="{y}" r="6" fill="none" stroke="{c}" stroke-width="2"/>')
    pk = "".join(f'<circle class="pk" style="offset-path:path(\'M{nodes[a][0]} {nodes[a][1]}L{nodes[b][0]} {nodes[b][1]}\');animation-delay:{rnd.uniform(0,2):.2f}s" r="2.2" fill="{CYAN}"/>'
                 for a, b in edges[::2])
    css = (".al{animation:al 2s ease-in-out infinite}@keyframes al{50%{opacity:.35}}"
           ".ring{transform-box:fill-box;transform-origin:center;animation:rg 2s ease-out infinite}@keyframes rg{from{transform:scale(1);opacity:1}to{transform:scale(3.4);opacity:0}}"
           ".pk{animation:pk 2.2s linear infinite}@keyframes pk{from{offset-distance:0%}to{offset-distance:100%}}")
    return out + pk, css


REPO = "https://github.com/jevintalaviya2004/"
SITE = "https://jevintalaviya2004.github.io"
CARDS = [
    ("brewhub", art_brewhub, CYAN, "BrewHub", REPO + "Brewhub_Coffee", ["FastAPI", "React", "Supabase", "Vercel"], {
        "en": ("#1", "WINNER · BAYERWALD HACKATHON 2026", ["Coffee ordering app for offices with an admin", "area and reports. Built in 24 hours by a team", "of 7. My role: backend."]),
        "de": ("#1", "SIEGER · BAYERWALD HACKATHON 2026", ["Kaffee-Bestell-App für Büros mit Admin-Bereich", "und Berichten. In 24 Stunden im 7er-Team", "gebaut. Meine Rolle: Backend."])}),
    ("voice", art_voice, MAGENTA, "Swisscom AI Chatbot", REPO + "Swisscom-AI-Chatbot", ["RAG", "OpenAI API", "Deepgram", "Python"], {
        "en": ("1-2 s", "UNIVERSITY PROJECT × SWISSCOM · 2025", ["Voice chatbot for a 65-page document. The team", "cut the answer time from 3-4 s. My part: the", "speech layer (speech-to-text, text-to-speech)."]),
        "de": ("1-2 s", "STUDIENPROJEKT × SWISSCOM · 2025", ["Sprach-Chatbot für ein 65-seitiges Dokument.", "Vorher 3-4 s Antwortzeit. Mein Teil: die", "Sprachschicht (Speech-to-Text, Text-to-Speech)."])}),
    ("jobpilot", art_jobpilot, LIME, "JobPilot", SITE, ["Automation", "AI-assisted", "Own tool"], {
        "en": ("200", "APPLICATIONS SENT WITH IT · OWN PROJECT", ["My own tool that tailors my CV and cover", "letter to each job ad. My biggest project", "so far, built and tested step by step."]),
        "de": ("200", "BEWERBUNGEN DAMIT GESENDET · EIGENES PROJEKT", ["Mein eigenes Tool, das Lebenslauf und", "Anschreiben an jede Stelle anpasst. Mein", "bisher größtes Projekt."])}),
    ("atsight", art_atsight, PURPLE, "ATSight", REPO + "ATSight", ["FastAPI", "React", "Vite", "pypdf"], {
        "en": ("ATS", "CV CHECKER · OWN PROJECT · 2026", ["Upload a CV as a PDF or Word file. It checks", "the CV the way an applicant tracking system", "does and shows what to fix."]),
        "de": ("ATS", "LEBENSLAUF-CHECKER · EIGENES PROJEKT · 2026", ["Lebenslauf als PDF oder Word hochladen. Es", "prüft ihn wie ein Bewerbermanagement-System", "und zeigt, was man verbessern kann."])}),
    ("salary", art_salary, CYAN, "Salary Prediction", SITE, ["scikit-learn", "pandas", "Random Forest"], {
        "en": ("0.75", "R² SCORE, UP FROM 0.51 · OWN PROJECT · 2026", ["Cleaned a messy Kaggle dataset and compared", "three hyperparameter optimization methods."]),
        "de": ("0,75", "R², VORHER 0,51 · EIGENES PROJEKT · 2026", ["Kaggle-Datensatz bereinigt und drei Methoden", "der Hyperparameter-Optimierung verglichen."])}),
    ("sign", art_sign, MAGENTA, "Sign Language AI", SITE, ["TensorFlow", "Keras", "OpenCV", "TTS"], {
        "en": ("85%", "TEST ACCURACY · UNIVERSITY PROJECT · 2025", ["CNN trained on 93,000 images. It recognizes", "gestures in real time and speaks the result."]),
        "de": ("85 %", "TESTGENAUIGKEIT · STUDIENPROJEKT · 2025", ["CNN, trainiert mit 93.000 Bildern. Erkennt", "Gesten in Echtzeit und spricht das Ergebnis."])}),
    ("bytebites", art_bytebites, LIME, "ByteBites", SITE, ["React", "Vite", "Socket.IO", "Gemini API"], {
        "en": ("~20", "QUESTIONS IT CAN ASK · TEAM PROJECT", ["Restaurant ordering chatbot with soft and", "hard fallbacks. University team project.", "My part: the frontend."]),
        "de": ("~20", "FRAGEN, DIE ER STELLT · TEAMPROJEKT", ["Bestell-Chatbot für Restaurants mit Soft- und", "Hard-Fallbacks. Teamprojekt an der Hochschule.", "Mein Teil: das Frontend."])}),
    ("fraud", art_fraud, PURPLE, "Fraud Detection", REPO + "01-fraud-detection-pipeline", ["Python", "uv", "pytest", "mypy", "Ruff"], {
        "en": ("WIP", "IN PROGRESS · OWN PROJECT · 2026", ["A fraud detection pipeline, built like real", "production code: typed, tested and linted."]),
        "de": ("WIP", "IN ARBEIT · EIGENES PROJEKT · 2026", ["Eine Pipeline zur Betrugserkennung, gebaut", "wie echter Produktionscode: typisiert, getestet."])}),
]


def cards(lang):
    for key, art, col, name, _, tech, txt in CARDS:
        big, eyebrow, desc = txt[lang]
        a, css = art(col)
        body = (f'<ellipse cx="320" cy="60" rx="200" ry="130" fill="url(#ga)"/>{a}'
                + f'<g filter="url(#glow2)">{T(22, 100, big, 58, "display", col, max_w=205)}</g>'
                + T(24, 146, eyebrow, 10.5, "monob", col, max_w=356, spacing=.3)
                + f'<g filter="url(#glow)">{T(24, 182, name, 22, "head", TEXT, max_w=352)}</g>'
                + "".join(T(24, 209 + i * 18, l, 11.5, "mono", SOFT, max_w=356) for i, l in enumerate(desc))
                + chips(24, 266, tech, col))
        b = {CYAN: MAGENTA, MAGENTA: PURPLE, PURPLE: CYAN, LIME: CYAN}[col]
        svg(OUT / f"{key}-{lang}.svg", 400, 300, body, f"{name}: {big}. {eyebrow}. {' '.join(desc)}", css, gap=8, a=col, b=b)


# ---------- skills ----------
SKILLS = {
    "ml": ({"en": "MACHINE LEARNING", "de": "MACHINE LEARNING"}, CYAN,
           [("tensorflow", "TensorFlow"), ("keras", "Keras"), ("scikitlearn", "scikit-learn"), ("opencv", "OpenCV"), ("numpy", "NumPy"), ("pandas", "pandas")]),
    "genai": ({"en": "GENERATIVE AI", "de": "GENERATIVE KI"}, MAGENTA,
              [("-", "OpenAI API"), ("googlegemini", "Gemini API"), ("claude", "Claude API"), ("n8n", "n8n"), ("-", "RAG"), ("-", "Deepgram")]),
    "web": ({"en": "BACKEND AND WEB", "de": "BACKEND UND WEB"}, PURPLE,
            [("python", "Python"), ("fastapi", "FastAPI"), ("react", "React"), ("javascript", "JavaScript"), ("nodedotjs", "Node.js"), ("socketdotio", "Socket.IO")]),
    "cloud": ({"en": "DATA AND CLOUD", "de": "DATEN UND CLOUD"}, LIME,
              [("postgresql", "PostgreSQL"), ("supabase", "Supabase"), ("sqlite", "SQLite"), ("docker", "Docker"), ("vercel", "Vercel"), ("githubactions", "CI/CD")]),
}


def skills(lang):
    css = ".i{animation:gl 6s ease-in-out infinite}@keyframes gl{0%,30%,100%{opacity:.7}12%{opacity:1}}"
    for key, (title, col, items) in SKILLS.items():
        body = (f'<ellipse cx="40" cy="0" rx="260" ry="120" fill="url(#ga)"/>'
                + f'<rect x="24" y="30" width="4" height="22" fill="{col}" filter="url(#glow)"/>'
                + f'<g filter="url(#glow)">{T(38, 49, title[lang], 17, "head", TEXT, spacing=1.5, max_w=340)}</g>')
        for i, (ic, label) in enumerate(items):
            x, y = 24 + (i % 3) * 122, 78 + (i // 3) * 44
            body += f'<g class="i" style="animation-delay:{i*.35:.2f}s" filter="url(#glow)">{icon(ic, x, y, 22, col)}</g>' + T(x + 30, y + 16, label, 12, "mono", TEXT, max_w=90)
        b = {CYAN: MAGENTA, MAGENTA: PURPLE, PURPLE: CYAN, LIME: CYAN}[col]
        svg(OUT / f"skills-{key}-{lang}.svg", 400, 168, body, f"{title[lang]}: " + ", ".join(l for _, l in items), css, gap=8, a=col, b=b)


if __name__ == "__main__":
    for lang in ("en", "de"):
        banner(lang)
        headers(lang)
        cards(lang)
        skills(lang)
    buttons()
    print(f"{len(list(OUT.glob('*.svg')))} files, {sum(p.stat().st_size for p in OUT.glob('*.svg'))//1024} KB")
