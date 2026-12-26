"""Shared drawing helpers for the neon profile SVGs.

Text is converted to paths, because GitHub does not load web fonts inside images.
Fonts: Orbitron and JetBrains Mono (OFL, from Fontsource). Icons: simple-icons (CC0).
"""
import json
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent

BG = "#05050b"
CYAN, MAGENTA, PURPLE, LIME = "#22e6ff", "#ff2bd6", "#a66bff", "#b6ff3b"
TEXT, SOFT, GREY = "#eaf6ff", "#a9b8cc", "#64728a"
ACCENTS = [CYAN, MAGENTA, PURPLE, LIME]


class Font:
    def __init__(self, file):
        tt = TTFont(HERE / "fonts" / file)
        self.glyphs = tt.getGlyphSet()
        self.cmap = tt.getBestCmap()
        self.hmtx = tt["hmtx"].metrics
        self.upm = tt["head"].unitsPerEm

    def glyph(self, ch):
        name = self.cmap.get(ord(ch))
        if name is None:
            raise SystemExit(f"character {ch!r} is not in the font")
        return name

    def width(self, text, size, spacing=0):
        return sum(self.hmtx[self.glyph(c)][0] for c in text) * size / self.upm + spacing * max(len(text) - 1, 0)


FONTS = {
    "display": Font("orbitron-latin-900-normal.woff2"),
    "head": Font("orbitron-latin-700-normal.woff2"),
    "mono": Font("jetbrains-mono-latin-400-normal.woff2"),
    "monob": Font("jetbrains-mono-latin-700-normal.woff2"),
}
ICONS = json.loads((HERE / "icons.json").read_text())


def text_width(text, size, font="mono", spacing=0):
    return FONTS[font].width(text, size, spacing)


def T(x, y, text, size, font="mono", fill=TEXT, anchor="start", max_w=None, spacing=0, extra=""):
    """Text as one path. spacing: extra letter spacing in px."""
    f = FONTS[font]
    w = f.width(text, size, spacing)
    if max_w and w > max_w:
        raise SystemExit(f"text too wide ({w:.0f} > {max_w}): {text}")
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    pen, cx = SVGPathPen(f.glyphs, ntos=lambda v: str(round(v))), 0
    s = size / f.upm
    for ch in text:
        g = f.glyph(ch)
        f.glyphs[g].draw(TransformPen(pen, (1, 0, 0, 1, cx, 0)))
        cx += f.hmtx[g][0] + spacing / s
    return f'<path fill="{fill}" {extra} transform="translate({x:.1f} {y}) scale({s:.5f} {-s:.5f})" d="{pen.getCommands()}"/>'


def icon(name, x, y, size, fill=CYAN):
    d = ICONS.get(name)
    if d is None:  # no logo: neon diamond
        r, c = size * .36, size / 2
        return f'<path d="M{x+c} {y+c-r}l{r} {r}l{-r} {r}l{-r} {-r}z" fill="none" stroke="{fill}" stroke-width="1.8"/>'
    return f'<path fill="{fill}" transform="translate({x} {y}) scale({size/24:.4f})" d="{d}"/>'


def chips(x, y, items, color, size=11, max_w=352):
    """Small outlined tags in one row."""
    out, cx = "", x
    for it in items:
        w = text_width(it, size) + 16
        if cx + w - x > max_w:
            raise SystemExit(f"chips too wide: {items}")
        out += (f'<rect x="{cx}" y="{y}" width="{w:.1f}" height="22" rx="11" fill="{color}" fill-opacity=".08" stroke="{color}" stroke-opacity=".7"/>'
                + T(cx + 8, y + 15, it, size, "mono", color))
        cx += w + 6
    return out


def svg(path, w, h, body, title, css="", r=18, gap=0, a=CYAN, b=MAGENTA, run=True):
    """Black panel with a neon gradient border. run: a light runs around the border.
    gap: empty space below, so that images do not touch when they wrap."""
    calm = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    runner = ""
    if run:
        css += ".run{stroke-dasharray:.09 .91;animation:run 7s linear infinite}@keyframes run{to{stroke-dashoffset:-1}}"
        runner = (f'<rect class="run" pathLength="1" x="1" y="1" width="{w-2}" height="{h-2}" rx="{r-1}" fill="none" '
                  f'stroke="url(#bd)" stroke-width="2.5" filter="url(#glow)"/>')
    Path(path).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h+gap}" width="{w}" height="{h+gap}" role="img">'
        f'<title>{title}</title><style>{css}{calm}</style><defs>'
        f'<clipPath id="c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>'
        f'<linearGradient id="bd" x1="0" y1="0" x2="{w}" y2="{h}" gradientUnits="userSpaceOnUse"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
        f'<linearGradient id="tg" x1="0" x2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
        f'<radialGradient id="ga"><stop stop-color="{a}" stop-opacity=".22"/><stop offset="1" stop-color="{a}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="gb"><stop stop-color="{b}" stop-opacity=".18"/><stop offset="1" stop-color="{b}" stop-opacity="0"/></radialGradient>'
        f'<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.2" result="b"/>'
        f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<filter id="glow2" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="7" result="b"/>'
        f'<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{SOFT}" fill-opacity=".09"/></pattern>'
        f'</defs><g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{BG}"/><rect width="{w}" height="{h}" fill="url(#dots)"/>{body}</g>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r-1}" fill="none" stroke="url(#bd)" stroke-opacity=".45" stroke-width="1.5"/>'
        f'{runner}</svg>',
        encoding="utf-8")
