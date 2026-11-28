"""Build the profile's top panel: the website's sky and Castor's signature in one picture with one clock.

    uv run --with fonttools --with brotli --with uharfbuzz python scripts/build_top.py <site-round3-folder> <castor-identity-folder>

Everything that moves together lives in this one SVG, on one CSS timeline, so nothing can fall out of step after going
back, a reload or a slow network. Light and dark live inside the file, reduced motion rests on the finished frame, and
frame zero is that same finished frame.

Nothing is redrawn:
  the sky       scripts/sky.json, the website's own stars and threads (stars.js sample(), see sample_sky.js), with the
                site's gravity lens resting at the centre: the stars pushed out to an Einstein ring around an empty hole.
                Painted with stars.js's own rules: teal discs (radius .34 of the size), stars far along the colour wave
                as terracotta asterisks (the site's glyph, size/19), .75 px threads in the stars' tint.
  the figure    Gemini from the site's constellation catalogue; Castor's star keeps its terracotta asterisk.
  the name      the site's e mark and Jost, where the site places them in its sky box.
  the signature Castor's README master (castor-identity master/footer/readme): Chip, Castor*, we give a dam* and its
                underline, laid out as the Castor films end (launch-film kit/castor-ending): the line runs from Chip's tail to just past
                the asterisk, centred, terracotta and teal in equal halves, the Castor mark of castor-footer-logo.svg at
                the junction.

The clock: the figure draws itself from Castor's star, its light runs on in the figure's colour through the sky, down
into Castor's box and into the right-hand end of the teal line, becoming that line; the light reaches the mark, the
mark turns once, Chip wags.
"""
import json
import math
import random
import re
import sys
from pathlib import Path

from build_assets import Face, e_mark, site_facts, SITE  # noqa: E402

IDENTITY = Path(sys.argv[2])
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "docs"

T = 16.0                                   # the one clock, seconds
W = 600                                    # shown at 600 px on a desktop, about 308 px on a phone
SKY_H, GAP = 260, 14                       # the sky box, then Castor's box below it
S = 1.8                                    # the signature's scale: one master unit is S px
LINE = 160.0                               # master units: Chip's tail to just past "Castor*", as the films fit it
MARK = 14.0                                # the mark at the junction, master units (clear of the wordmark's baseline)
LINE_Y0 = 57.477                           # the master's line, master units
CX = W / 2
NAME_K = 1.13                              # the name's growth over the site's 20.8 px (12 px on a phone)

# the website (stars.js: dotc, DOT_DARK, TERRA, figureColour; the frame's paper and ring)
INK = ("#000000", "#ECEAE3")
RING = ("#BDBBB0", "#3D4146")
PAPER = ("#FAF8F0", "#131517")
STAR = ("#004A48", "#82C5B0")
TERRA = ("#C4552A", "#E0714A")
FIGURE = ("#004A48", "#BAE6D7")
BLUE = "#2D90CF"
# Castor (castor-identity docs/SIGNATURE.md)
C_PAPER = ("#FAF9F4", "#141311")
C_INK = ("#14130F", "#E9E6DF")
C_MACHINE = ("#006770", "#00858F")
EASE = "cubic-bezier(.45,0,.55,1)"         # the signature's easing


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def pct(t):
    return f"{100 * t / T:.2f}".rstrip("0").rstrip(".") + "%"


def keyframes(name, stops):
    """stops: [(seconds, 'css declarations')]; the first and last are carried to 0 and T."""
    stops = sorted(stops, key=lambda s: s[0])
    if stops[0][0] > 0:
        stops.insert(0, (0, stops[0][1]))
    if stops[-1][0] < T:
        stops.append((T, stops[-1][1]))
    return f"@keyframes {name}{{" + "".join(f"{pct(t)}{{{d}}}" for t, d in stops) + "}"


def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    """stars.js blends its teal and terracotta in linear light."""
    def comps(h):
        v = int(h[1:], 16)
        return [((v >> s & 255) / 255) for s in (16, 8, 0)]

    def to_lin(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4

    def to_srgb(c):
        return c * 12.92 if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055
    out = [to_srgb(to_lin(x) * (1 - t) + to_lin(y) * t) for x, y in zip(comps(a), comps(b))]
    return "#" + "".join(f"{round(max(0, min(1, c)) * 255):02X}" for c in out)


def stars_js():
    src = (SITE / "assets" / "stars.js").read_text()
    glyph = re.search(r"^  var GLYPH = '([^']+)'", src, re.M).group(1)
    figures = [json.loads(m) for m in re.findall(r'\{"name":"[^"]+","pts":\[.*?\]\],"segs":\[.*?\]\]\}', src)]
    return glyph, {f["name"]: f for f in figures}



NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def compact(d, places=2):
    """The same outline in relative commands at `places` decimals. Each step is taken from the rounded point
    reached so far, so the rounding never accumulates: every point stays within half a unit of the last place."""
    if re.search(r"[AaSsTt]", d):
        return d                        # arcs and smooth curves stay as written
    toks = re.findall(r"[MLHVQCZmlhvqcz]|" + NUM.pattern, d)
    if "".join(re.findall(r"[A-Za-z]", d)) != "".join(x for x in toks if x.isalpha()):
        raise SystemExit("compact(): a path command was not understood")
    q = 10 ** places
    out, cmd, i = [], None, 0
    cx = cy = sx = sy = 0.0             # the exact current point and subpath start
    rx = ry = 0.0                       # the rounded point the output has reached
    last = None

    def num(v):
        v = round(v * q) / q
        s = f"{v:.{places}f}".rstrip("0").rstrip(".")
        s = "0" if s in ("-0", "") else s
        return s.replace("0.", ".", 1) if s.startswith("0.") else s.replace("-0.", "-.", 1)

    def emit(c, vals):
        nonlocal last
        piece = "" if c == last else c
        for v in vals:
            t = num(v)
            if not t.startswith("-") and (piece or out) and (piece[-1:] or out[-1][-1:]) not in "MLHVQCZmlhvqcz":
                piece += " "
            piece += t
        out.append(piece)
        last = c

    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                out.append("z")
                last = "z"
                cx, cy = sx, sy
                rx, ry = round(sx * q) / q, round(sy * q) / q
                continue
        c = cmd
        absl = c.isupper()
        C = c.upper()
        k = {"M": 2, "L": 2, "H": 1, "V": 1, "Q": 4, "C": 6}[C]
        v = [float(x) for x in toks[i:i + k]]
        i += k
        if C == "H":
            v = [v[0] if absl else cx + v[0], cy]
            C = "L"
        elif C == "V":
            v = [cx, v[0] if absl else cy + v[0]]
            C = "L"
        elif not absl:
            v = [v[j] + (cx if j % 2 == 0 else cy) for j in range(len(v))]
        pts = [(v[j], v[j + 1]) for j in range(0, len(v), 2)]
        rel = []
        for px, py in pts:
            rel += [round(px * q) / q - rx, round(py * q) / q - ry]
        if C == "L" and abs(rel[1]) < 1e-9:
            emit("h", [rel[0]])
        elif C == "L" and abs(rel[0]) < 1e-9:
            emit("v", [rel[1]])
        else:
            emit(C.lower(), rel)
        cx, cy = pts[-1]
        rx, ry = round(cx * q) / q, round(cy * q) / q
        if C == "M":
            sx, sy = cx, cy
            cmd = "L" if absl else "l"
            last = "m"
    return "".join(out)


# ---------------------------------------------------------------- the sky, painted as stars.js paints it
TINTS = 8                                  # stars.js: lines and halos in eight bins along the teal-to-terracotta wave
LEVELS = 6                                 # alpha steps kept in the file


def tint_colour(b, i):
    p = round(b / (TINTS - 1) * 127) / 127
    return mix(STAR[i], TERRA[i], smooth(.1, .95, p))


def line_cap(a):
    return .88 * (1 - math.exp(-max(0, min(8, a)) / .88))


def level(a):
    return max(1, min(LEVELS, round(a * LEVELS)))


def n1(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def paint_sky(sky, keep, rnd):
    """Stars and threads from the sample, grouped by colour bin and alpha step (and a disc's radius, to a fifth of a
    pixel), at a tenth of a pixel. keep(x, y) drops what the figure and the light's way need for themselves."""
    discs, glyphs = {}, {}
    for x, y, size, alpha, hue in sky["stars"]:
        if not keep(x, y):
            continue
        p = round(hue * 127) / 127
        b = max(0, min(TINTS - 1, round(hue * (TINTS - 1))))
        lv = level(min(1, alpha * 1.08))
        if p < .56:                        # the disc still outweighs the asterisk in the morph (gs < .5)
            d = max(.6, round(size * .68 * 5) / 5)
            discs.setdefault((b, lv, d), []).append(f"M{n1(x)} {n1(y)}h0")
        else:
            glyphs.setdefault((b, lv), []).append(
                f'<use href="#sg" transform="translate({n1(x)} {n1(y)}) rotate({rnd.randrange(60)}) scale({size / 19:.2f})"/>')
    out = []
    lines = {}
    for x0, y0, x1, y1, lit, tint in sky["web"]:
        if not (keep(x0, y0) and keep(x1, y1) and keep((x0 + x1) / 2, (y0 + y1) / 2)):
            continue
        lines.setdefault((tint, level(min(1, line_cap(lit) * 1.08))), []).append(f"M{n1(x0)} {n1(y0)}L{n1(x1)} {n1(y1)}")
    for (b, lv), ds in sorted(lines.items()):
        out.append(f'<path class="t{b} a{lv}" d="{"".join(ds)}"/>')
    for (b, lv, d), ds in sorted(discs.items()):
        out.append(f'<path class="t{b} a{lv}" stroke-width="{n1(d)}" d="{"".join(ds)}"/>')
    for (b, lv), us in sorted(glyphs.items()):
        out.append(f'<g class="c{b} a{lv}" stroke="none">{"".join(us)}</g>')
    return "".join(out)


def sky_colours(i):
    css = "".join(f".c{b}{{fill:{tint_colour(b, i)}}}.t{b}{{stroke:{tint_colour(b, i)}}}" for b in range(TINTS))
    # the dark sky's stars are drawn about 1.27 times as opaque as the light sky's (stars.js palettes, measured median)
    k = 1 if i == 0 else 1.27
    css += "".join(f".a{lv}{{opacity:{min(1, lv / LEVELS * k):.2f}}}" for lv in range(1, LEVELS + 1))
    return css


# ---------------------------------------------------------------- the panel
def colours(i):
    return (f".bg{{fill:{PAPER[i]};stroke:{RING[i]}}}.cb{{fill:{C_PAPER[i]};stroke:{RING[i]}}}"
            f".n{{fill:{INK[i]}}}.lt{{fill:{TERRA[i]}}}.fd{{fill:{STAR[i]}}}.f{{stroke:{FIGURE[i]}}}"
            f".g0{{stop-color:{FIGURE[i]}}}.g1{{stop-color:{C_MACHINE[i]}}}.m{{stroke:{C_MACHINE[i]}}}"
            f":root{{--fig:{FIGURE[i]};--mach:{C_MACHINE[i]};--sigink:{C_INK[i]};--sigground:{C_PAPER[i]};--sigmachine:{C_MACHINE[i]}}}"
            + sky_colours(i))


def name_block(face, facts):
    """The site's top-left, where the site's sky box has it: the e mark (34 px at 34, 7) and the name (Jost 500,
    20.8 px, from x 76.8 on the baseline 30.36), grown 1.13 times about the mark's corner so the name still reads
    at 12 px in a phone's README column. Returns the drawing and the box the sky keeps clear for it."""
    vb, mark = e_mark()
    ms = 34 / vb[2]
    d, adv = face.text(facts["name"], 20.8, 76.8, 30.36)
    mark = re.sub(r' d="([^"]+)"', lambda m: f' d="{compact(m.group(1))}"', mark)
    k = NAME_K
    return (f'<g transform="translate(34 7) scale({k}) translate(-34 -7)">'
            f'<g color="{BLUE}" transform="translate(34 6.98) scale({ms:.4f}) translate({-vb[0]} {-vb[1]})">{mark}</g>'
            f'<path class="n" d="{compact(d)}"/></g>'), (26, 0, 34 + (76.8 + adv - 34) * k + 8, 7 + 36 * k)


def signature_parts():
    """The README master's drawing, unchanged: Chip, the wordmark and its asterisk, the note, its asterisk and the
    underline; and the Castor mark from the logo variant. The lines and the dot are the layout's, drawn here."""
    src = (IDENTITY / "master" / "footer" / "readme" / "castor-footer.svg").read_text()
    body = re.search(r"</style>(.*)</svg>\s*$", src, re.S).group(1)
    body = re.sub(r'^<path d="M0 57\.477H[^"]+"[^>]*/><path d="M[\d.]+ 57\.477H320"[^>]*/>'
                  r'<circle [^>]*/><circle [^>]*/>', "", body)
    if body.startswith("<path d=\"M0"):
        raise SystemExit("castor-footer.svg: the master's line and dot moved; update signature_parts()")
    # the master keeps three or four decimals in absolute commands; two decimals (a hundredth of a unit, under 0.02 px
    # here, as the README rule asks) in relative commands draw the same outlines at about half the bytes
    body = re.sub(r' d="([^"]+)"', lambda m: f' d="{compact(m.group(1))}"', body)
    logo = (IDENTITY / "master" / "footer" / "readme" / "castor-footer-logo.svg").read_text()
    mark = re.search(r'<svg x="[\d.]+" y="[\d.]+" width="18" height="18" (viewBox="[^"]+" overflow="visible">.*?</svg>)'
                     r'<svg x="0"', logo, re.S).group(1)
    mark = re.sub(r' d="([^"]+)"', lambda m: f' d="{compact(m.group(1))}"', mark)
    return body, mark


def chip_clock(t0):
    """The master's wag and blink, same shape and length, started at t0 on this clock."""
    a = t0 - .35
    wag = keyframes("wag", [(0, "transform:rotate(0)"), (a + .35, f"transform:rotate(0);animation-timing-function:{EASE}"),
                            (a + .62, f"transform:rotate(18deg);animation-timing-function:{EASE}"),
                            (a + .98, f"transform:rotate(6deg);animation-timing-function:{EASE}"),
                            (a + 1.25, "transform:rotate(0)")])
    blink = keyframes("blink", [(0, "transform:scaleY(1)"), (a + .9, f"transform:scaleY(1);animation-timing-function:{EASE}"),
                                (a + 1.125, "transform:scaleY(.08)"), (a + 1.175, f"transform:scaleY(.08);animation-timing-function:{EASE}"),
                                (a + 1.4, "transform:scaleY(1)")])
    return (f"#c-tail{{transform-origin:37px 77px;transform-box:view-box;animation:wag {T}s linear infinite}}"
            f"#c-eye{{transform-box:fill-box;transform-origin:50% 50%;animation:blink {T}s linear infinite}}{wag}{blink}")


def drawn(name, t0, t1, fade1):
    """A stroke that is whole at frame zero, is taken away unseen once its group has faded (fade1), and draws
    itself from t0 to t1."""
    o = "stroke-dashoffset:"
    return keyframes(name, [(0, o + "0"), (fade1, o + "0"), (fade1 + .01, o + "1"), (t0, o + "1"), (t1, o + "0")])


def build(face, glyph, figs, facts, sky):
    rnd = random.Random(1128)
    css, moving, parts = [], [], []

    # -- layout: the signature centred in Castor's box, the line's right end where the light comes down
    box_y = SKY_H + GAP
    top_ink, bottom_ink = (LINE_Y0 - 23.35) * S, (87.43 - LINE_Y0) * S     # the wordmark's asterisk, the underline
    line_y = round(box_y + 26 + top_ink, 2)
    H = math.ceil(line_y + bottom_ink + 28)
    x0 = CX - LINE / 2 * S                    # the line's left end (Chip's tail)
    x_end = CX + LINE / 2 * S                 # the teal's right end: the light joins here

    # -- Gemini from the site's catalogue, right of the hole; point 0 is Castor's head, 10 a foot of Pollux's twin
    g = figs["Gemini"]
    gx, gy, k = 452, 116, 168
    P = [(gx + x * k, gy + y * k) for x, y in g["pts"]]
    segs = g["segs"]
    lens = (sky["lens"]["x"], sky["lens"]["y"])

    # -- the light's way on from the figure: foot 10, then field stars down to the sky's lower edge, above x_end + r
    stars = [(x, y) for x, y, *_ in sky["stars"]]
    far = [s for s in stars if all(math.dist(s, p) > 7 for p in P)]
    foot = P[10]
    want = (x_end + 22, SKY_H - 12)
    last = min((s for s in far if SKY_H - 34 < s[1] < SKY_H - 6 and 10 <= s[0] - x_end <= 40),
               key=lambda s: math.dist(s, want))
    mid = min((s for s in far if foot[1] + 6 < s[1] < last[1] - 6 and min(foot[0], last[0]) - 8 < s[0] < max(foot[0], last[0]) + 8),
              key=lambda s: abs(math.dist(foot, s) - math.dist(s, last)) + .3 * (math.dist(foot, s) + math.dist(s, last)),
              default=None)
    hops = [foot] + ([mid] if mid else []) + [last]
    r = last[0] - x_end                       # the corner's radius: the descent meets the line's end in a quarter turn

    def near_way(x, y, d=5):
        for a, b in zip(hops, hops[1:]):
            ux, uy = b[0] - a[0], b[1] - a[1]
            L2 = ux * ux + uy * uy
            t = max(0, min(1, ((x - a[0]) * ux + (y - a[1]) * uy) / L2))
            if math.hypot(x - a[0] - t * ux, y - a[1] - t * uy) < d:
                return True
        return abs(x - last[0]) < d and y > last[1]

    def near_fig(x, y):
        if any(math.dist((x, y), p) < 7 for p in P):
            return True
        for u, v in segs:
            (ax, ay), (bx, by) = P[u], P[v]
            ux, uy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy)))
            if math.hypot(x - ax - t * ux, y - ay - t * uy) < 4:
                return True
        return False

    hop_set = {tuple(h) for h in hops[1:]}
    name, (nx0, ny0, nx1, ny1) = name_block(face, facts)

    def keep(x, y):
        if (x, y) in hop_set:
            return False                      # drawn as the light's stars below
        if nx0 <= x <= nx1 and ny0 <= y <= ny1:
            return False                      # the name's room, as the site keeps it
        return not near_fig(x, y) and not near_way(x, y)

    # -- boxes and the sky
    parts.append(f'<rect class="bg" x=".5" y=".5" width="{W - 1}" height="{SKY_H - 1}" rx="22" stroke-width="1"/>')
    parts.append(f'<rect class="cb" x=".5" y="{box_y + .5}" width="{W - 1}" height="{H - box_y - 1}" rx="22" stroke-width="1"/>')
    parts.append(f'<clipPath id="sk"><rect x="1" y="1" width="{W - 2}" height="{SKY_H - 2}" rx="21.5"/></clipPath>')
    parts.append(f'<defs><path id="sg" d="{glyph}"/></defs>')
    parts.append(f'<g clip-path="url(#sk)" stroke-width=".75" stroke-linecap="round" fill="none">{paint_sky(sky, keep, rnd)}</g>')
    parts.append(name)

    # -- the clock (s)
    FADE0, FADE1 = 2.0, 3.0                   # the figure and its light fade, as the site's figures dissolve
    PING = 4.5                                # Castor's star wakes
    DRAW0 = 5.0                               # the figure draws itself from Castor's star
    V_FIG, V_WAY = 105.0, 150.0               # px/s: the site's pen (FORM_SPEED 130) slowed for a picture, and the light

    # the figure: each thread starts when the light reaches its first star, at the pen's speed
    lit, dots = [], []                        # the drawn light, faded as one group; the stars it joins
    reach = {0: DRAW0}
    pend = list(segs)
    order = []
    while pend:
        for e in list(pend):
            u, v = e
            if u in reach or v in reach:
                a, b = (u, v) if u in reach and (v not in reach or reach[u] <= reach[v]) else (v, u)
                t0 = reach[a]
                t1 = t0 + math.dist(P[a], P[b]) / V_FIG
                reach[b] = min(reach.get(b, 1e9), t1)
                order.append((a, b, t0, t1))
                pend.remove(e)
    for i, (a, b, t0, t1) in enumerate(order):
        css.append(drawn(f"f{i}", t0, t1, FADE1))
        css.append(f".f{i}{{animation:f{i} {T}s linear infinite}}")
        moving.append(f".f{i}")
        lit.append(f'<path class="f f{i}" pathLength="1" d="M{n(P[a][0])} {n(P[a][1])}L{n(P[b][0])} {n(P[b][1])}"/>')
    for i, (x, y) in enumerate(P):
        if i == 0:     # Castor's star: the site's terracotta asterisk
            dots.append(f'<use class="lt" href="#sg" transform="translate({n(x)} {n(y)}) scale(.5)"/>')
        else:
            dots.append(f'<circle class="fd" cx="{n(x)}" cy="{n(y)}" r="1.9"/>')
    css.append(keyframes("ping", [(0, "opacity:0;transform:scale(.4)"), (PING, "opacity:0;transform:scale(.4)"),
                                  (PING + .25, "opacity:.42;transform:scale(1)"), (DRAW0 + .5, "opacity:0;transform:scale(1.7)")]))
    css.append(f".ping{{transform-box:fill-box;transform-origin:50% 50%;opacity:0;animation:ping {T}s linear infinite}}")
    moving.append(".ping")
    dots.append(f'<circle class="lt ping" cx="{n(P[0][0])}" cy="{n(P[0][1])}" r="9"/>')

    # the light runs on from the foot: hop to hop in the figure's colour, then down, turning the figure's colour into
    # Castor's teal and its width into the line's, and into the line's right end
    t = reach[10]
    way_pts = [(hops[0], t)]
    for i, (a, b) in enumerate(zip(hops, hops[1:])):
        t1 = t + math.dist(a, b) / V_WAY
        css.append(drawn(f"w{i}", t, t1, FADE1))
        css.append(f".w{i}{{animation:w{i} {T}s linear infinite}}")
        moving.append(f".w{i}")
        lit.append(f'<path class="f w{i}" pathLength="1" d="M{n(a[0])} {n(a[1])}L{n(b[0])} {n(b[1])}"/>')
        t = t1
        way_pts.append((b, t))
    for h in hops[1:]:
        dots.append(f'<circle class="fd" cx="{n(h[0])}" cy="{n(h[1])}" r="1.6"/>')
    lw = 2 * S                                # the line's width in px
    xd, ys, yc = last[0], last[1] + 2.2, line_y - r
    t1 = t + (yc - ys) / V_WAY
    half0, half1 = .55, lw / 2
    parts.append(f'<linearGradient id="gd" gradientUnits="userSpaceOnUse" x1="0" y1="{SKY_H}" x2="0" y2="{n(yc)}">'
                 f'<stop class="g0" offset="0"/><stop class="g1" offset="1"/></linearGradient>'
                 f'<clipPath id="wd"><path d="M{n(xd - half0)} {n(ys)}H{n(xd + half0)}L{n(xd + half1)} {n(yc + .5)}H{n(xd - half1)}Z"/></clipPath>')
    css.append(drawn("dn", t, t1, FADE1))
    css.append(f".dn{{animation:dn {T}s linear infinite}}")
    moving.append(".dn")
    lit.append(f'<path class="dn" clip-path="url(#wd)" pathLength="1" stroke="url(#gd)" stroke-width="{n(lw)}" '
               f'stroke-linecap="butt" d="M{n(xd)} {n(ys)}V{n(yc + .5)}"/>')
    way_pts.append(((xd, yc), t1))
    t2 = t1 + (math.pi * r / 2) / V_WAY
    css.append(drawn("cn", t1, t2, FADE1))
    css.append(f".cn{{animation:cn {T}s linear infinite}}")
    moving.append(".cn")
    lit.append(f'<path class="m cn" pathLength="1" stroke-width="{n(lw)}" stroke-linecap="butt" '
               f'd="M{n(xd)} {n(yc)}A{n(r)} {n(r)} 0 0 1 {n(x_end)} {n(line_y)}"/>')
    # the light fades as one drawing, as the site's figures dissolve; its strokes are then taken away unseen
    css.append(keyframes("fade", [(0, "opacity:1"), (FADE0, f"opacity:1;animation-timing-function:{EASE}"), (FADE1, "opacity:0"),
                                  (FADE1 + .05, "opacity:1")]))
    css.append(f".lit{{animation:fade {T}s linear infinite}}.lit path{{stroke-dasharray:1}}")
    moving.append(".lit")
    parts.append(f'<g class="lit" fill="none" stroke-width="1.1" stroke-linecap="round">{"".join(lit)}</g>{"".join(dots)}')
    for a in (.25, .5, .75):                  # the head follows the quarter turn about (x_end, line_y - r)
        ang = a * math.pi / 2
        way_pts.append(((x_end + r * math.cos(ang), line_y - r + r * math.sin(ang)), t1 + (t2 - t1) * a))
    way_pts.append(((x_end, line_y), t2))
    # along the teal, the light is the line's own: only its head shows, running to the mark
    junction = CX + (MARK / 2 + 2) * S
    t3 = t2 + (x_end - junction) / V_WAY
    way_pts.append(((junction, line_y), t3))

    # the head: the site's spark, a small bright point with a soft halo, in the light's colour
    hs = [(0, f"transform:translate({n(way_pts[0][0][0])}px,{n(way_pts[0][0][1])}px);opacity:0"),
          (way_pts[0][1] - .01, f"transform:translate({n(way_pts[0][0][0])}px,{n(way_pts[0][0][1])}px);opacity:0;fill:var(--fig)")]
    for (x, y), tt in way_pts:
        fill = "var(--fig)" if y < SKY_H else "var(--mach)"
        hs.append((tt, f"transform:translate({n(x)}px,{n(y)}px);opacity:1;fill:{fill}"))
    hs.append((t3 + .2, f"transform:translate({n(junction)}px,{n(line_y)}px);opacity:0;fill:var(--mach)"))
    css.append(keyframes("hd", hs))
    css.append(f".hd{{opacity:0;animation:hd {T}s linear infinite}}")
    moving.append(".hd")

    # -- the signature, centred: the master's drawing, the line in equal halves, the mark at the junction
    body, mark = signature_parts()
    m0, m1 = LINE / 2 - MARK / 2 - 2, LINE / 2 + MARK / 2 + 2
    sig = (f'<g transform="translate({n(x0)} {n(line_y - LINE_Y0 * S)}) scale({S})">'
           f'<path d="M0 {LINE_Y0}H{n(m0)}" fill="none" stroke="#c4552a" stroke-width="2"/>'
           f'<path d="M{n(m1)} {LINE_Y0}H{n(LINE)}" fill="none" stroke="var(--sigmachine)" stroke-width="2"/>'
           f'{body}'
           f'<g class="mk"><svg x="{n(LINE / 2 - MARK / 2)}" y="{n(LINE_Y0 - MARK / 2)}" width="{n(MARK)}" height="{n(MARK)}" {mark}</g>'
           f'</g>')
    parts.append(sig)
    # the mark turns once when the light reaches it, the orbit's "one turn, then still"
    SPIN0, SPIN1 = t3 + .05, t3 + 1.85
    css.append(keyframes("spin", [(0, "transform:rotate(0)"), (SPIN0, f"transform:rotate(0);animation-timing-function:{EASE}"),
                                  (SPIN1, "transform:rotate(360deg)")]))
    css.append(f".mk{{transform-box:fill-box;transform-origin:50% 50%;animation:spin {T}s linear infinite}}")
    moving.append(".mk")
    css.append(chip_clock(SPIN1 + .25))
    moving += ["#c-tail", "#c-eye"]

    # a paper-coloured pinpoint keeps the head legible where it runs along the teal it has become
    parts.append('<g class="hd"><circle r="6" opacity=".22"/><circle r="2.4"/><circle r="1" style="fill:var(--sigground)"/></g>')

    label = (f"{facts['name']}'s sky, as on his website, with a gravitational lens in the middle: the constellation Gemini "
             f"draws itself from its star Castor, and its light runs down into Castor's signature and becomes its teal "
             f"line; the Castor mark turns once and Chip the beaver wags his tail")
    still = f"@media(prefers-reduced-motion:reduce){{{','.join(moving)}{{animation:none}}}}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
           f"<title>{label}</title><style>{colours(0)}@media(prefers-color-scheme:dark){{{colours(1)}}}</style>"
           f"<style>{''.join(css)}{still}</style>" + "".join(parts) + "</svg>")
    timeline = dict(T=T, fade=(FADE0, FADE1), ping=PING, draw=DRAW0, figure_done=max(t for *_, t in order), foot=reach[10],
                    descent=(way_pts[len(hops) - 1][1], t1), corner=t2, mark=t3, spin=(SPIN0, SPIN1), chip=SPIN1 + .25,
                    line=(n(x0), n(x_end), n(line_y)), corner_r=round(r, 2), hops=hops, H=H)
    return svg, timeline


def main():
    face = Face(SITE / "c" / "fonts" / "jost.woff2", 500)
    glyph, figs = stars_js()
    sky = json.loads((HERE / "sky.json").read_text())
    svg, tl = build(face, glyph, figs, site_facts(), sky)
    (OUT / "top.svg").write_text(svg)
    print(f"top.svg {len(svg.encode()):>7} bytes")
    print(json.dumps(tl, default=str))


main()
