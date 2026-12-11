#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Giorgi Maghlakelidze. See ../LICENSE-MIT.txt.
"""Vector artwork set in MG Kartuli Puri.

    .venv/bin/python make_posters.py      -> ../posters/*.svg (+ .png previews)

All lettering is shaped with HarfBuzz from ../fonts/MGKartuliPuri-Regular.ttf (kerning and the bite before უ
included) and written as outlines, so the SVGs open anywhere without the font installed.
Every part of a drawing is a named group, so it can be found and edited in Inkscape.
"""
import math
import pathlib

import cairosvg
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = pathlib.Path(__file__).parent
FONT = ROOT.parent / "fonts" / "MGKartuliPuri-Regular.ttf"
OUT = ROOT.parent / "posters"
CAP = 702       # letter height of the font in design units (1000 per em)


# ---------------------------------------------------------------- lettering

class Type:
    def __init__(self, font=FONT):
        self.tt = TTFont(font)
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(pathlib.Path(font).read_bytes()))
        self.cache = {}
        self.fine = self.tt["head"].unitsPerEm / 1000      # the file's grid is finer than the design grid

    def outline(self, name):
        if name not in self.cache:
            pen = SVGPathPen(self.gs)
            self.gs[name].draw(pen)
            self.cache[name] = pen.getCommands()
        return self.cache[name]

    def shape(self, text):
        """[(glyph name, x)], width: in design units."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {})
        x, run = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            run.append((self.order[info.codepoint], x + pos.x_offset / self.fine))
            x += pos.x_advance / self.fine
        return run, x

    def width(self, text, cap):
        return self.shape(text)[1] * cap / CAP

    def set(self, text, x, y, cap, fill, anchor="middle", name=None, colours=None, tracking=0):
        """Text with its baseline at y and letter height `cap`. anchor: start | middle | end.
        colours: {index of glyph: fill} for single letters. tracking: extra units between glyphs."""
        run, w = self.shape(text)
        w += tracking * (len(run) - 1)
        k = cap / CAP
        x0 = x - {"start": 0, "middle": w * k / 2, "end": w * k}[anchor]
        parts = []
        for i, (g, gx) in enumerate(run):
            d = self.outline(g)
            if d:
                c = f' fill="{colours[i]}"' if colours and i in colours else ""
                parts.append(f'<path transform="translate({gx + tracking * i} 0) scale({1 / self.fine})"{c} d="{d}"/>')
        ident = f' id="{name}"' if name else ""
        return f'<g{ident} fill="{fill}" transform="translate({x0:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})">{"".join(parts)}</g>'


# ---------------------------------------------------------------- ornaments (all from the sign)

def P(cx, cy, r, a):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def f(*pts):
    return " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def sun(cx, cy, R, disc, petal, line, n=9, swirl=1.0, name=None):
    """The whirl rosette on top of the sign's pillars: a domed disc with curved petals around a boss."""
    out = [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{disc}"/>']
    r0, r1, w = R * 0.16, R * 0.9, 2 * math.pi / n
    for i in range(n):
        a = i * w - math.pi / 2
        A, B, C = P(cx, cy, r0, a), P(cx, cy, r1, a + swirl), P(cx, cy, r1, a + swirl + w * 0.78)
        A2 = P(cx, cy, r0, a + w * 0.78)
        c1, c2 = P(cx, cy, R * 0.5, a + swirl * 0.1), P(cx, cy, R * 0.82, a + swirl * 0.62)
        c3, c4 = P(cx, cy, R * 0.82, a + swirl * 0.62 + w * 0.78), P(cx, cy, R * 0.5, a + swirl * 0.1 + w * 0.78)
        out.append(f'<path fill="{petal}" d="M{f(A)} C{f(c1, c2, B)} A{r1:.1f} {r1:.1f} 0 0 1 {f(C)} C{f(c3, c4, A2)} Z"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{R * 0.17:.1f}" fill="{petal}" stroke="{line}" stroke-width="{R * 0.035:.1f}"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{R * 0.06:.1f}" fill="{line}"/>')
    ident = f' id="{name}"' if name else ""
    return f"<g{ident}>{''.join(out)}</g>"


def grain(x, y, length, width, angle, fill, line):
    """One grain / leaf: a pointed lens with a rib, its base at (x, y), pointing along `angle`
    (degrees, 0 = up)."""
    L, W = length, width / 2
    d = f"M0 0 C{W * 1.25:.1f} {-L * 0.2:.1f} {W * 1.1:.1f} {-L * 0.72:.1f} 0 {-L:.1f} C{-W * 1.1:.1f} {-L * 0.72:.1f} {-W * 1.25:.1f} {-L * 0.2:.1f} 0 0 Z"
    sw = max(width * 0.07, 1.5)
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})"><path fill="{fill}" stroke="{line}" stroke-width="{sw:.1f}" stroke-linejoin="round" d="{d}"/>'
            f'<path d="M0 {-L * 0.14:.1f} V{-L * 0.8:.1f}" stroke="{line}" stroke-width="{sw:.1f}" stroke-linecap="round" fill="none"/></g>')


def ear(cx, y_base, y_top, width, fill, line, pairs=4, awns=True, name=None):
    """Wheat ear standing on y_base and reaching up to y_top: pairs of grains, one on top, and the
    fluted awns above it, as on the sign's pillars."""
    awn_h = (y_base - y_top) * 0.17 if awns else 0
    body = y_base - y_top - awn_h
    step = body / (pairs + 1.25)
    L, W = step * 1.75, width * 0.5
    out = []
    if awns:
        n = 7
        for i in range(n):
            x = cx - width * 0.42 + i * width * 0.84 / (n - 1)
            out.append(f'<path d="M{x:.1f} {y_top:.1f} V{y_top + awn_h + step * 0.5:.1f}" stroke="{fill}" stroke-width="{width * 0.045:.1f}" stroke-linecap="round"/>')
    out.append(grain(cx, y_base - pairs * step - step * 0.15, L * 0.95, W * 0.95, 0, fill, line))
    for i in reversed(range(pairs)):
        y = y_base - i * step - step * 0.1
        out.append(grain(cx - width * 0.02, y, L, W, -34, fill, line))
        out.append(grain(cx + width * 0.02, y, L, W, 34, fill, line))
    ident = f' id="{name}"' if name else ""
    return f"<g{ident}>{''.join(out)}</g>"


def spray(x, y, length, height, direction, fill, line, n=4):
    """Half of the garland on the sign's top edge: plump grains lying along a line in two rows,
    overlapping, pointing away from the knot. direction: +1 to the right, -1 to the left."""
    step = length / (n + 0.9)
    out = [grain(x + direction * (n - 0.1) * step, y, step * 1.6, height * 0.46, direction * 90, fill, line)]
    for i in reversed(range(n)):
        bx = x + direction * i * step
        for s in (-1, 1):
            out.append(grain(bx, y + s * height * 0.17, step * 1.45, height * 0.5, direction * (90 + s * 10), fill, line))
    return "".join(out)


def boss(cx, cy, r, fill, line):
    """Ring boss: the small concentric buttons at the sign's corners."""
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.58:.1f}" fill="none" stroke="{line}" stroke-width="{r * 0.16:.1f}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.16:.1f}" fill="{line}"/>')


def grooves(x0, x1, ys, colour, width):
    return "".join(f'<path d="M{x0:.1f} {y:.1f} H{x1:.1f}" stroke="{colour}" stroke-width="{width}" stroke-linecap="round"/>' for y in ys)


def spiral(cx, cy, r, turns, colour, width, direction=1, start=0.0):
    """Line spiral winding inwards, for corner scrolls and vine tendrils."""
    pts, steps = [], int(turns * 40)
    for i in range(steps + 1):
        t = i / steps
        pts.append(P(cx, cy, r * (1 - 0.86 * t), start + direction * t * turns * 2 * math.pi))
    return f'<path d="M{f(*pts)}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}">'
            f"<title>{title}</title>{body}</svg>")


def save(name, w, h, body, title, px=2200):
    OUT.mkdir(exist_ok=True)
    doc = svg(w, h, body, title)
    (OUT / f"{name}.svg").write_text(doc, encoding="utf8")
    cairosvg.svg2png(bytestring=doc.encode(), write_to=str(OUT / f"{name}.png"), output_width=px)
    print(f"posters/{name}.svg")


# ---------------------------------------------------------------- 1. the sign

def sign_art(T):
    """The bakery sign redrawn flat: same layout, ornaments and proportions, in three clay tones.
    -> width, height, SVG body."""
    wall, clay, dark, light, pale, deep = "#4a3a33", "#a4604a", "#6f3a2d", "#c58a68", "#dcae8c", "#8c4d3b"
    cream, shade = "#f1e7d3", "#5a2e24"
    cap = 500
    text = "ქართული პური"
    tw = T.width(text, cap)
    m, pw, th, bh, pad = 44, 250, 112, 150, 62          # wall margin, pillar width, top and bottom band, panel padding
    panel_w, panel_h = tw + 2 * pad, cap + 2 * 58
    W, H = 2 * m + 2 * pw + panel_w, 2 * m + th + panel_h + bh
    x0, x1 = m + pw, m + pw + panel_w                    # panel edges
    y0, y1 = m + th, m + th + panel_h
    b = [f'<rect width="{W}" height="{H}" fill="{wall}"/>']

    # slab and the lettering panel
    b.append(f'<g id="slab"><rect x="{m}" y="{m + 16}" width="{W - 2 * m}" height="{H - 2 * m - 16}" rx="26" fill="{clay}"/>'
             f'<rect x="{x0}" y="{y0}" width="{panel_w}" height="{panel_h}" fill="{light}"/>'
             f'<rect x="{x0}" y="{y0}" width="{panel_w}" height="{panel_h}" fill="none" stroke="{dark}" stroke-width="7"/></g>')
    # top band: mouldings that turn down at the ends, the garland in the middle
    cx = W / 2
    ty = [m + 34, m + 56, m + 78, m + 98]
    top = grooves(x0 + 30, x1 - 30, ty, dark, 6)
    for sx, ex in ((x0 + 30, x0 + 4), (x1 - 30, x1 - 4)):
        for i, y in enumerate(ty):
            top += f'<path d="M{sx} {y} Q{ex} {y} {ex} {y + 30 + i * 4}" fill="none" stroke="{dark}" stroke-width="6" stroke-linecap="round"/>'
    gl = panel_w * 0.3
    top += f'<rect x="{cx - gl - 40:.1f}" y="{m + 14}" width="{2 * gl + 80:.1f}" height="{th - 18}" rx="40" fill="{clay}"/>'
    top += spray(cx + 44, m + 68, gl - 50, 70, 1, pale, dark) + spray(cx - 44, m + 68, gl - 50, 70, -1, pale, dark)
    top += boss(cx, m + 66, 42, light, dark) + boss(cx - gl - 6, m + 68, 20, pale, dark) + boss(cx + gl + 6, m + 68, 20, pale, dark)
    b.append(f'<g id="top-garland">{top}</g>')

    # bottom band: mouldings, the fan of leaves with awns, two bosses
    by = [y1 + 34, y1 + 62, y1 + 90, y1 + 116]
    bot = grooves(x0 + 26, x1 - 26, by, dark, 6)
    bot += f'<rect x="{cx - 150}" y="{y1 + 8}" width="300" height="{bh - 22}" rx="30" fill="{clay}"/>'
    for i in range(9):
        bot += f'<path d="M{cx - 72 + i * 18} {y1 + 12} V{y1 + 62}" stroke="{pale}" stroke-width="5" stroke-linecap="round"/>'
    bot += grain(cx - 6, y1 + bh - 20, 112, 50, -50, pale, dark) + grain(cx + 6, y1 + bh - 20, 112, 50, 50, pale, dark) + grain(cx, y1 + bh - 22, 124, 52, 0, pale, dark)
    bot += boss(cx - 118, y1 + bh - 40, 22, light, dark) + boss(cx + 118, y1 + bh - 40, 22, light, dark)
    bot += boss(x0 + 40, y1 + bh - 34, 18, pale, dark) + boss(x1 - 40, y1 + bh - 34, 18, pale, dark)
    b.append(f'<g id="bottom-leaves">{bot}</g>')

    # pillars: sun on top, wheat ear, boss and scroll at the foot
    for side, px in (("left", m), ("right", W - m - pw)):
        pcx = px + pw / 2
        R = pw * 0.46
        g = f'<path d="M{px + 8} {H - m} V{m + R + 10} A{pw / 2 - 8} {pw / 2 - 8} 0 0 1 {px + pw - 8} {m + R + 10} V{H - m} Z" fill="{clay}"/>'
        g += f'<rect x="{px + 30}" y="{m + 2 * R + 6}" width="{pw - 60}" height="{H - 2 * m - 2 * R - 150}" fill="{deep}" stroke="{dark}" stroke-width="6"/>'
        g += sun(pcx, m + R + 4, R, deep, pale, dark, name=f"sun-{side}", swirl=1.0 if side == "left" else -1.0)
        g += f'<circle cx="{pcx}" cy="{m + R + 4}" r="{R}" fill="none" stroke="{dark}" stroke-width="7"/>'
        g += ear(pcx, H - m - 168, m + 2 * R + 22, pw - 86, pale, dark, pairs=4, name=f"wheat-{side}")
        d = 1 if side == "left" else -1
        g += spiral(pcx - d * 6, H - m - 76, 72, 1.6, dark, 6, direction=d, start=math.pi / 2)
        g += boss(pcx - d * 4, H - m - 78, 40, pale, dark)
        b.append(f'<g id="pillar-{side}">{g}</g>')

    # the lettering: a darker copy underneath stands in for the relief
    base = y1 - 58
    b.append(T.set(text, cx + 9, base + 11, cap, shade, name="lettering-shadow"))
    b.append(T.set(text, cx, base, cap, cream, name="lettering"))
    return W, H, "".join(b)


def sign(T):
    W, H, body = sign_art(T)
    save("01_sign_recreated", W, H, body, "ქართული პური – the bakery sign redrawn")


def card(T):
    """The picture that social media show for a link to the explorer page (1200 x 630): the redrawn sign
    with the alphabet under it. Written to ../docs/preview.png only."""
    W, H, wall, cream = 1200, 630, "#4a3a33", "#f1e7d3"
    sw, sh, body = sign_art(T)
    w = 1130
    h = w * sh / sw
    b = [f'<rect width="{W}" height="{H}" fill="{wall}"/>',
         f'<svg x="{(W - w) / 2}" y="22" width="{w}" height="{h:.1f}" viewBox="0 0 {sw:.0f} {sh:.0f}">{body}</svg>']
    row = "აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ"
    cap = fit(T, row, 100, 1090, 14)
    b.append(T.set(row, W / 2, (22 + h + H + cap) / 2 - 6, cap, cream, tracking=14))      # centred in the room under the sign
    out = ROOT.parent / "docs" / "preview.png"
    cairosvg.svg2png(bytestring=svg(W, H, "".join(b), "MG Kartuli Puri").encode(), write_to=str(out), output_width=W)
    print("docs/preview.png")


# ---------------------------------------------------------------- 2. wine label

def qvevri(cx, top, h, fill, line, width):
    """The clay wine vessel that is buried in the ground: short neck, egg-shaped body, pointed foot."""
    w = h * 0.33
    X = lambda s, k: f"{cx + s * w * k:.1f}"
    Y = lambda t: f"{top + h * t:.1f}"
    d = (f"M{X(1, .3)} {Y(.05)} C{X(1, .36)} {Y(.1)} {X(1, 1)} {Y(.15)} {X(1, 1)} {Y(.39)} "
         f"C{X(1, 1)} {Y(.68)} {X(1, .46)} {Y(.9)} {X(1, .07)} {Y(1)} H{X(-1, .07)} "
         f"C{X(-1, .46)} {Y(.9)} {X(-1, 1)} {Y(.68)} {X(-1, 1)} {Y(.39)} "
         f"C{X(-1, 1)} {Y(.15)} {X(-1, .36)} {Y(.1)} {X(-1, .3)} {Y(.05)} Z")
    rim = f'<rect x="{cx - w * 0.4:.1f}" y="{top:.1f}" width="{w * 0.8:.1f}" height="{h * 0.055:.1f}" rx="{h * 0.02:.1f}" fill="{fill}" stroke="{line}" stroke-width="{width}"/>'
    bands = "".join(f'<path d="M{X(-1, k)} {Y(t)} Q{cx:.1f} {Y(t + 0.035)} {X(1, k)} {Y(t)}" fill="none" stroke="{line}" stroke-width="{width}" stroke-linecap="round"/>'
                    for t, k in ((0.2, 0.84), (0.25, 0.93), (0.56, 0.9), (0.74, 0.62)))
    return f'<path d="{d}" fill="{fill}" stroke="{line}" stroke-width="{width}" stroke-linejoin="round"/>{bands}{rim}'


def grapes(cx, top, r, fill, line, rows=(3, 4, 3, 2, 1)):
    out = []
    for j, n in enumerate(rows):
        for i in range(n):
            x, y = cx + (i - (n - 1) / 2) * r * 1.9, top + j * r * 1.65
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{line}" stroke-width="{r * 0.16:.1f}"/>')
            out.append(f'<circle cx="{x - r * 0.3:.1f}" cy="{y - r * 0.3:.1f}" r="{r * 0.2:.1f}" fill="{line}"/>')
    return "".join(out)


def wine(T):
    """A label for a qvevri wine: the sign's sun, garland and bosses, with the vessel and grapes."""
    bg, deep, cream, gold, dim = "#3a0f1e", "#2a0a15", "#f0e3c6", "#cba552", "#8d6f3a"
    W, H = 1400, 1960
    cx = W / 2
    b = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
    b.append(f'<g id="frame"><rect x="46" y="46" width="{W - 92}" height="{H - 92}" rx="34" fill="none" stroke="{gold}" stroke-width="8"/>'
             f'<rect x="70" y="70" width="{W - 140}" height="{H - 140}" rx="20" fill="none" stroke="{gold}" stroke-width="3"/>'
             + "".join(boss(x, y, 22, gold, bg) for x in (118, W - 118) for y in (118, H - 118)) + "</g>")
    # sun with a garland on each side
    top = sun(cx, 262, 128, deep, gold, bg, n=11, name="sun")
    top += f'<circle cx="{cx}" cy="262" r="128" fill="none" stroke="{gold}" stroke-width="6"/>'
    top += spray(cx + 176, 262, 330, 84, 1, gold, bg) + spray(cx - 176, 262, 330, 84, -1, gold, bg)
    b.append(f'<g id="crest">{top}</g>')
    b.append(T.set("საფერავი", cx, 760, 300, cream, name="name"))
    b.append(f'<g id="rule-1">{grooves(210, cx - 60, (836,), gold, 5)}{grooves(cx + 60, W - 210, (836,), gold, 5)}{boss(cx, 836, 24, gold, bg)}</g>')
    b.append(T.set("ქვევრის ღვინო", cx, 990, 104, gold, name="kind", tracking=14))
    # the vessel, grapes hanging beside it, tendrils
    v = qvevri(cx, 1070, 540, deep, gold, 6)
    for d in (-1, 1):
        x = cx + d * 360
        v += f'<path d="M{x} 1110 V1196" stroke="{gold}" stroke-width="6" stroke-linecap="round"/>'
        v += grain(x, 1150, 130, 86, d * 62, gold, bg) + grain(x, 1150, 110, 76, -d * 118, gold, bg)
        v += grapes(x, 1226, 30, bg, gold)
        v += spiral(x + d * 104, 1420, 44, 1.5, gold, 5, direction=d, start=math.pi)
    b.append(f'<g id="qvevri-and-grapes">{v}</g>')
    b.append(T.set("კახეთი – 2026", cx, 1742, 92, cream, name="origin", tracking=10))
    b.append(T.set("წითელი მშრალი / 0.75 ლ", cx, 1848, 56, gold, name="facts", tracking=12))
    save("02_wine_label", W, H, "".join(b), "საფერავი – wine label set in MG Kartuli Puri", px=1400)


# ---------------------------------------------------------------- 3. Rustaveli

def rustaveli(T):
    """A page for Shota Rustaveli's "The Knight in the Panther's Skin" (12th century): the title with
    a red initial as in manuscripts, and the line everyone knows by heart."""
    paper, ink, red, gold, soft = "#f0e4c4", "#1e2742", "#a52e26", "#b98a2b", "#dcc99a"
    W, H = 2200, 1500
    cx = W / 2
    b = [f'<rect width="{W}" height="{H}" fill="{paper}"/>']
    fr = (f'<rect x="56" y="56" width="{W - 112}" height="{H - 112}" fill="none" stroke="{ink}" stroke-width="10"/>'
          f'<rect x="82" y="82" width="{W - 164}" height="{H - 164}" fill="none" stroke="{ink}" stroke-width="3"/>')
    for x, sw in ((190, 1.0), (W - 190, -1.0)):
        for y in (190, H - 190):
            fr += f'<circle cx="{x}" cy="{y}" r="96" fill="{paper}"/>' + sun(x, y, 84, soft, gold, ink, n=9, swirl=sw) + f'<circle cx="{x}" cy="{y}" r="84" fill="none" stroke="{ink}" stroke-width="5"/>'
    # ears up the sides, between the suns
    for x in (190, W - 190):
        fr += f'<rect x="{x - 70}" y="300" width="140" height="{H - 600}" fill="{paper}"/>'
        fr += ear(x, H - 310, 318, 118, gold, ink, pairs=9)
    b.append(f'<g id="frame">{fr}</g>')
    title = "ვეფხისტყაოსანი"
    b.append(T.set(title, cx, 520, 262, ink, name="title", colours={0: red}))
    rule = grooves(cx - 640, cx - 250, (624,), ink, 5) + grooves(cx + 250, cx + 640, (624,), ink, 5)
    rule += spray(cx + 52, 624, 190, 58, 1, gold, ink, n=3) + spray(cx - 52, 624, 190, 58, -1, gold, ink, n=3) + boss(cx, 624, 30, gold, ink)
    b.append(f'<g id="rule">{rule}</g>')
    b.append(T.set("„რასაცა გასცემ, შენია;", cx, 850, 132, ink, name="line-1", tracking=6))
    b.append(T.set("რას არა, დაკარგულია“", cx, 1050, 132, ink, name="line-2", tracking=6))
    b.append(f'<g id="rule-2">{grooves(cx - 330, cx - 60, (1142,), ink, 4)}{grooves(cx + 60, cx + 330, (1142,), ink, 4)}{boss(cx, 1142, 18, red, paper)}</g>')
    b.append(T.set("შოთა რუსთაველი", cx, 1290, 96, red, name="author", tracking=16))
    save("03_rustaveli", W, H, "".join(b), "ვეფხისტყაოსანი – Rustaveli page set in MG Kartuli Puri", px=2200)


# ---------------------------------------------------------------- 4. white wine label

def fan(x, y, size, angle, fill, line, spread=52, lengths=(0.62, 0.86, 1.0, 0.86, 0.62)):
    """A vine leaf in the sign's own vocabulary: pointed lobes fanning out from the stalk, like the
    leaves on the sign's bottom edge. Base at (x, y), middle lobe pointing along `angle` (0 = up)."""
    n = len(lengths)
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))        # outer lobes first, middle one on top
    return "".join(grain(x, y, size * lengths[i], size * 0.46, angle + (i - (n - 1) / 2) * spread, fill, line) for i in order)


def fit(T, text, cap, room, tracking=0):
    """Letter height not above `cap` at which the line fits into `room`."""
    run, w = T.shape(text)
    return min(cap, room * CAP / (w + tracking * (len(run) - 1)))


# ---------------------------------------------------------------- 0. specimen sheet

def specimen(T):
    """One sheet that shows what is in the font: the name, the alphabet, digits, marks and a line of text.
    The small headings are set in the font too (it has no Latin letters)."""
    paper, ink, clay, soft, gold = "#f3ead6", "#3b2a25", "#a8452f", "#d9c3a0", "#c58a3d"
    W, H, m = 2400, 3050, 150
    cx = W / 2
    b = [f'<rect width="{W}" height="{H}" fill="{paper}"/>',
         f'<rect x="60" y="60" width="{W - 120}" height="{H - 120}" fill="none" stroke="{ink}" stroke-width="8"/>']
    head = sun(m + 110, 330, 110, soft, gold, ink, n=9) + sun(W - m - 110, 330, 110, soft, gold, ink, n=9, swirl=-1.0)
    head += "".join(f'<circle cx="{x}" cy="330" r="110" fill="none" stroke="{ink}" stroke-width="6"/>' for x in (m + 110, W - m - 110))
    b.append(f'<g id="suns">{head}</g>')
    name = "ქართული პური"
    b.append(T.set(name, cx, 480, fit(T, name, 330, W - 2 * m - 520), clay, name="name"))

    def heading(text, y):
        w = T.width(text, 58) + 12 * (len(text) - 1) * 58 / CAP
        return (T.set(text, m, y, 58, clay, anchor="start", tracking=12)
                + grooves(m + w + 40, W - m, (y - 20,), soft, 5))

    y = 720
    b.append(f'<g id="alphabet">{heading("ანბანი", y)}'
             + "".join(T.set(row, cx, y + 290 + i * 300, fit(T, row, 200, W - 2 * m, 30), ink, tracking=30)
                       for i, row in enumerate(("აბგდევზთიკლ", "მნოპჟრსტუფქ", "ღყშჩცძწჭხჯჰ"))) + "</g>")
    y = 1760
    digits, marks = "0123456789", ". , : ; ! ? - – — ( ) [ ] / „ “ …"
    b.append(f'<g id="digits">{heading("ციფრები და ნიშნები", y)}'
             + T.set(digits, cx, y + 290, fit(T, digits, 200, W - 2 * m, 30), ink, tracking=30)
             + T.set(marks, cx, y + 540, fit(T, marks, 150, W - 2 * m), ink) + "</g>")
    y = 2460
    b.append(f'<g id="text">{heading("ტექსტი", y)}'
             + T.set("პური, ყველი და ჭიქა ღვინო", cx, y + 250, fit(T, "პური, ყველი და ჭიქა ღვინო", 170, W - 2 * m), ink)
             + T.set("თუთა – ჟურნალი – შუქურა – კუ", cx, y + 440, fit(T, "თუთა – ჟურნალი – შუქურა – კუ", 110, W - 2 * m), clay) + "</g>")
    save("00_specimen", W, H, "".join(b), "MG Kartuli Puri – specimen", px=1800)


def white_wine(T):
    """A label for a white wine, sister of the red one: light ground, the sign's sun and garland,
    and a bunch of grapes on the vine with fan leaves and tendrils."""
    bg, green, leaf, gold, olive, grape = "#f2ead0", "#2c4a36", "#7f9b55", "#d9b95a", "#8a6a1f", "#dcd98a"
    W, H = 1400, 1960
    cx = W / 2
    b = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
    b.append(f'<g id="frame"><rect x="46" y="46" width="{W - 92}" height="{H - 92}" rx="34" fill="none" stroke="{green}" stroke-width="8"/>'
             f'<rect x="70" y="70" width="{W - 140}" height="{H - 140}" rx="20" fill="none" stroke="{green}" stroke-width="3"/>'
             + "".join(boss(x, y, 22, gold, green) for x in (118, W - 118) for y in (118, H - 118)) + "</g>")
    top = sun(cx, 262, 128, green, gold, green, n=11, swirl=-1.0, name="sun")
    top += f'<circle cx="{cx}" cy="262" r="128" fill="none" stroke="{green}" stroke-width="6"/>'
    top += spray(cx + 176, 262, 330, 84, 1, leaf, green) + spray(cx - 176, 262, 330, 84, -1, leaf, green)
    b.append(f'<g id="crest">{top}</g>')
    name = "ვისმინო"
    b.append(T.set(name, cx, 760, fit(T, name, 300, W - 300), green, name="name"))
    b.append(f'<g id="rule-1">{grooves(210, cx - 60, (836,), green, 5)}{grooves(cx + 60, W - 210, (836,), green, 5)}{boss(cx, 836, 24, gold, green)}</g>')
    b.append(T.set("ტვიში", cx, 1010, 130, olive, name="kind", tracking=22))
    # the vine: a cane with a bunch hanging from the middle, a leaf on each side, tendrils at the ends
    y = 1128
    v = f'<path d="M{cx - 470} {y + 40} Q{cx} {y - 52} {cx + 470} {y + 40}" fill="none" stroke="{green}" stroke-width="12" stroke-linecap="round"/>'
    for d in (-1, 1):
        v += spiral(cx + d * 470, y + 88, 48, 1.6, green, 7, direction=-d, start=-math.pi / 2)
        v += f'<path d="M{cx + d * 262} {y + 4} v34" stroke="{green}" stroke-width="8" stroke-linecap="round"/>'
        v += fan(cx + d * 262, y + 36, 206, 180 - d * 42, leaf, green, spread=43)
    v += f'<path d="M{cx} {y - 6} V{y + 60}" stroke="{green}" stroke-width="8" stroke-linecap="round"/>'
    v += grapes(cx, y + 86, 38, grape, green, rows=(4, 5, 4, 3, 2, 1))
    b.append(f'<g id="vine-and-grapes">{v}</g>')
    origin, facts = "ლეჩხუმი – 2026", "თეთრი ნახევრადტკბილი / 0.75 ლ"
    b.append(T.set(origin, cx, 1742, 92, green, name="origin", tracking=10))
    b.append(T.set(facts, cx, 1848, fit(T, facts, 56, W - 330, 12), olive, name="facts", tracking=12))
    save("04_vismino_label", W, H, "".join(b), "ვისმინო – white wine label set in MG Kartuli Puri", px=1400)


if __name__ == "__main__":
    T = Type()
    sign(T)
    wine(T)
    rustaveli(T)
    white_wine(T)
    specimen(T)
    card(T)
