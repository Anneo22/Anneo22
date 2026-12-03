"""Build the profile's pictures from the website's own sources.

    uv run --with fonttools --with brotli --with uharfbuzz python scripts/build_assets.py <site-round3-folder> <castor-identity-folder>

<site-round3-folder> is the website's source folder (the one holding c_build.py, c/fonts and icons/mark).
<castor-identity-folder> is Castor's identity source (the one holding logo/castor.svg), for the studio's asterisk.
Everything is drawn with the site's fonts turned into outlines, because an SVG shown through <img> cannot load
a web font. Each picture carries its own light and dark colours, so one plain <img> serves both GitHub themes.

Writes docs/contact-*.svg (the About page's contact row, one seal per place), docs/come-say-hi.svg (the row's
heading, in the site's hand) and docs/site-card.svg (the website, as the last thing on the page).
"""
import io
import math
import random
import re
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SITE = Path(sys.argv[1])
IDENTITY = Path(sys.argv[2])
OUT = Path(__file__).resolve().parent.parent / "docs"

# The site's About page, measured in the browser (computed styles, light and dark).
INK = ("#000000", "#ECEAE3")
SOFT = ("#404040", "#A9A79F")
RING = ("#BDBBB0", "#3D4146")
HAND = "#C4552A"                      # "Come say hi", the same on both grounds
BLUE = "#2D90CF"                      # the title blue and the e mark
PAPER = ("#FAF8F0", "#131517")        # the site's ground; the card brings its own
STAR = ("#004A48", "#82C5B0")         # stars.js: dotc and DOT_DARK
STAR_HUMAN = ("#C4552A", "#E0714A")   # stars.js: TERRA
FIGURE = ("#004A48", "#BAE6D7")       # stars.js: figureColour()


class Face:
    """One font at one weight: shapes a string with HarfBuzz, draws it with fontTools."""

    def __init__(self, path, wght=None):
        tt = TTFont(path)
        if wght is not None and "fvar" in tt:
            tt = instantiateVariableFont(tt, {"wght": wght})
        buf = io.BytesIO()
        tt.flavor = None
        tt.save(buf)
        self.tt = TTFont(io.BytesIO(buf.getvalue()))
        self.hb = hb.Font(hb.Face(buf.getvalue()))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()

    def text(self, s, size, x=0.0, y=0.0):
        """Path data for s with its baseline at y, starting at x; returns (d, advance in px)."""
        b = hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        hb.shape(self.hb, b, {"kern": True, "liga": True})
        k = size / self.upem
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        cx = 0
        for info, pos in zip(b.glyph_infos, b.glyph_positions):
            name = self.order[info.codepoint]
            if name == ".notdef":
                raise SystemExit(f"{s!r}: a glyph is missing from the subset font")
            t = TransformPen(pen, (k, 0, 0, -k, x + (cx + pos.x_offset) * k, y - pos.y_offset * k))
            self.glyphs[name].draw(t)
            cx += pos.x_advance
        return pen.getCommands(), cx * k


def themed(light_rules, dark_rules, extra=""):
    return f"<style>{light_rules}@media(prefers-color-scheme:dark){{{dark_rules}}}{extra}</style>"


def site_icons():
    src = (SITE / "c_build.py").read_text()
    out = {}
    for name in ("LI_SVG", "TG_SVG", "BS_SVG", "SG_SVG"):
        raw = re.search(rf"^{name} = '(.*)'$", src, re.M).group(1)
        out[name] = re.search(r"<svg[^>]*>(.*)</svg>", raw).group(1)
    return out


def castor_asterisk():
    """Castor's asterisk alone, the human half of the studio's mark, drawn like the other icons: one shape in ink.
    Its thin arms carry less ink than a filled glyph, so it is set 1.2 times larger about its centre to match them."""
    svg = (IDENTITY / "logo" / "castor.svg").read_text()
    d = re.findall(r'<path d="([^"]+)" fill="#C4552A"/>', svg)[-1]
    return f'<g transform="translate(12 12) scale(1.2) translate(-12 -12)"><path fill="currentColor" d="{d}"/></g>'


def site_facts():
    """The site's own contact row and address, read from its sources so this repository holds none of them."""
    c_build = (SITE / "c_build.py").read_text()
    content = (SITE / "content.py").read_text()
    name = re.search(r'^NAME = "([^"]+)"', content, re.M).group(1)
    urls = dict(re.findall(r'^\s+(\w+)="(https://[^"]+)",', content, re.M))
    bluesky = re.search(r'^BLUESKY = \("([^"]+)", "([^"]+)"\)', c_build, re.M).groups()
    signal = re.search(r'^SIGNAL_USER = "([^"]+)"', c_build, re.M).group(1)
    telegram = re.search(r"C\.URL\['telegram'\], 'Telegram', '([^']+)'", c_build).group(1)
    castor = urls["castor"].split("//", 1)[1].rstrip("/")
    site = re.search(r'^SITE = "https://([^"]+)"', c_build, re.M).group(1)
    return dict(name=name, castor=castor, telegram=telegram, bluesky=bluesky[1], signal=signal, site=site)


def contact(face_n, face_h, icon, name, handle, label):
    """One place in the About page's contact row: the seal, the name, the handle (site: .lk, .lk-ic, .lk-n, .lk-h)."""
    w, h = 200, 46
    name_d, _ = face_n.text(name, 16, 58.8, 19.6)
    hand_d, _ = face_h.text(handle, 12.8, 58.8, 37.2)
    icon = icon.replace('fill="currentColor"', 'class="i"')
    s = 19.2 / 24
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f"<title>{label}</title>"
            + themed(f".r{{stroke:{RING[0]}}}.i,.n{{fill:{INK[0]}}}.h{{fill:{SOFT[0]}}}",
                     f".r{{stroke:{RING[1]}}}.i,.n{{fill:{INK[1]}}}.h{{fill:{SOFT[1]}}}")
            + f'<circle class="r" cx="23" cy="23" r="22.5" fill="none" stroke-width="1"/>'
            f'<g transform="translate({23 - 9.6} {23 - 9.6}) scale({s})">{icon}</g>'
            f'<path class="n" d="{name_d}"/><path class="h" d="{hand_d}"/></svg>')


def come_say_hi(face):
    d, adv = face.text("Come say hi", 44, 1, 44)
    w = math.ceil(adv + 4)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="58" viewBox="0 0 {w} 58" role="img" aria-label="Come say hi">'
            f'<title>Come say hi</title><path fill="{HAND}" d="{d}"/></svg>')


def e_mark():
    """The site's Skywritten e, unchanged, as a group to place."""
    svg = (SITE / "icons" / "mark" / "mark" / "master.svg").read_text()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    inner = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)
    inner = re.sub(r"<title>.*?</title>", "", inner)
    return vb, inner


def site_card(face_name, face_url, face_small, facts):
    """The website as a small piece of its own home: the sky box, a figure drawing itself, the name and the address.
    One file, one timeline: every star and every stroke runs on the same 14 s clock."""
    W, H, R = 560, 210, 22
    # the words, measured first, so no star lands on a letter
    nd, nw = face_name.text(facts["name"], 24, 88, 55)
    ud, uw = face_url.text(facts["site"], 36, 30, 142)
    sd, sw = face_small.text("Works, writing, and what I'm doing now", 22, 31, 180)
    keep_out = [(24, 20, 88 + nw + 12, 66), (24, 108, 30 + uw + 14, 152), (24, 158, 31 + sw + 14, 190)]
    figure = [(392, 34), (428, 58), (470, 46), (508, 76), (490, 104), (446, 92)]
    rnd = random.Random(1128)
    stars = []
    while len(stars) < 64:
        x, y = rnd.uniform(14, W - 14), rnd.uniform(14, H - 14)
        if any(a <= x <= c and b <= y <= d for a, b, c, d in keep_out):
            continue
        if any(math.hypot(x - fx, y - fy) < 9 for fx, fy in figure):
            continue
        stars.append((round(x, 1), round(y, 1), rnd.choice((1.1, 1.3, 1.6, 2.0)), rnd.random() < 0.16))
    T = 14.0
    seg = []
    for i in range(len(figure) - 1):
        (x1, y1), (x2, y2) = figure[i], figure[i + 1]
        seg.append((x1, y1, x2, y2, math.hypot(x2 - x1, y2 - y1)))
    css = [themed(
        f".bg{{fill:{PAPER[0]};stroke:{RING[0]}}}.s{{fill:{STAR[0]}}}.t{{fill:{STAR_HUMAN[0]}}}.f{{stroke:{FIGURE[0]}}}.fd{{fill:{FIGURE[0]}}}.n{{fill:{INK[0]}}}.h{{fill:{SOFT[0]}}}",
        f".bg{{fill:{PAPER[1]};stroke:{RING[1]}}}.s{{fill:{STAR[1]}}}.t{{fill:{STAR_HUMAN[1]}}}.f{{stroke:{FIGURE[1]}}}.fd{{fill:{FIGURE[1]}}}.n{{fill:{INK[1]}}}.h{{fill:{SOFT[1]}}}")]
    # the figure: each stroke draws in turn, holds, then all fade together and the sky starts again
    kf = []
    for i, (*_, L) in enumerate(seg):
        a = 6 + i * 7
        b = a + 6
        kf.append(f"@keyframes g{i}{{0%,{a}%{{stroke-dashoffset:{L:.1f}}}{b}%,80%{{stroke-dashoffset:0;opacity:1}}90%,100%{{stroke-dashoffset:0;opacity:0}}}}")
    for i in range(len(figure)):
        a = 6 + max(0, i - 1) * 7 + (6 if i else 0)
        kf.append(f"@keyframes p{i}{{0%,{a}%{{opacity:0}}{a + 2}%,80%{{opacity:1}}90%,100%{{opacity:0}}}}")
    kf.append("@keyframes tw{0%,100%{opacity:.35}50%{opacity:1}}")
    anim = "".join(kf)
    rules = "".join(f".g{i}{{stroke-dasharray:{L:.1f};animation:g{i} {T}s linear infinite}}" for i, (*_, L) in enumerate(seg))
    rules += "".join(f".p{i}{{animation:p{i} {T}s linear infinite}}" for i in range(len(figure)))
    rules += "".join(f".w{k}{{animation:tw {T / 2}s ease-in-out {-(k * T / 14):.2f}s infinite}}" for k in range(7))
    moving = ",".join([f".g{i}" for i in range(len(seg))] + [f".p{i}" for i in range(len(figure))] + [f".w{k}" for k in range(7)])
    still = f"@media(prefers-reduced-motion:reduce){{{moving}{{animation:none;stroke-dashoffset:0;opacity:1}}}}"
    css.append(f"<style>{anim}{rules}{still}</style>")
    parts = [f'<rect class="bg" x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{R}" stroke-width="1"/>']
    for k, (x, y, r, human) in enumerate(stars):
        parts.append(f'<circle class="{"t" if human else "s"} w{k % 7}" cx="{x}" cy="{y}" r="{r}"/>')
    for i, (x1, y1, x2, y2, _) in enumerate(seg):
        parts.append(f'<path class="f g{i}" d="M{x1} {y1}L{x2} {y2}" fill="none" stroke-width="1.1" stroke-linecap="round"/>')
    for i, (x, y) in enumerate(figure):
        parts.append(f'<circle class="fd p{i}" cx="{x}" cy="{y}" r="2.6"/>')
    vb, mark = e_mark()
    ms = 48 / vb[2]
    parts.append(f'<g color="{BLUE}" transform="translate(30 30) scale({ms:.4f}) translate({-vb[0]} {-vb[1]})">{mark}</g>')
    parts.append(f'<path class="n" d="{nd}"/><path fill="{BLUE}" d="{ud}"/><path class="h" d="{sd}"/>')
    label = f"{facts['site']}: my website, with works, writing, and what I'm doing now"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
            f"<title>{label}</title>" + "".join(css) + "".join(parts) + "</svg>")


def main():
    jost = SITE / "c" / "fonts" / "jost.woff2"
    hand = SITE / "c" / "marks" / "castor-hand.woff2"
    j500, j400 = Face(jost, 500), Face(jost, 400)
    icons = site_icons()
    OUT.mkdir(exist_ok=True)
    f = site_facts()
    rows = [
        ("castor", castor_asterisk(), "Castor", f["castor"]),
        ("linkedin", icons["LI_SVG"], "LinkedIn", f["name"]),
        ("telegram", icons["TG_SVG"], "Telegram", f["telegram"]),
        ("bluesky", icons["BS_SVG"], "Bluesky", f["bluesky"]),
        ("signal", icons["SG_SVG"], "Signal", f["signal"]),
    ]
    for slug, icon, name, handle in rows:
        label = f"{name} username: {handle}" if slug == "signal" else f"{name}: {handle}"
        (OUT / f"contact-{slug}.svg").write_text(contact(j500, j400, icon, name, handle, label))
    (OUT / "come-say-hi.svg").write_text(come_say_hi(Face(hand)))
    (OUT / "site-card.svg").write_text(site_card(j500, j500, j400, f))
    for p in sorted(OUT.glob("*.svg")):
        print(f"{p.name:24} {p.stat().st_size:>7} bytes")


if __name__ == "__main__":
    main()
