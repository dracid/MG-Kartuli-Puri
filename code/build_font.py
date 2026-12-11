#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Giorgi Maghlakelidze. See ../LICENSE-MIT.txt.
"""Build the MG Kartuli Puri font from the Inkscape drawing.

    .venv/bin/python build_font.py      (run in this folder, code/)

Inputs
  puri_v5*.svg        the drawing (never modified)
  glyph_sources.json  which SVG shapes make up each glyph variant
  selection.json      optional {"<char>": <variant index>} overrides of the default variant,
                      and "no_bite": ["<char>", ...] for letters that stay whole before უ

Outputs
  ../fonts/MGKartuliPuri-Regular.ttf  the font; non-default variants are kept as OpenType alternates
  dist/review_data.json               outlines of every variant, used by the review and explorer pages
"""
import json
import pathlib

import numpy as np
import pathops
from pathops import Path as SkPath, PathOp, FillType, LineCap, LineJoin
from svgelements import SVG, Path as SEPath, Shape, Move, Close, Line, CubicBezier, QuadraticBezier, Arc
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

import spacing

ROOT = pathlib.Path(__file__).parent
SRC = next(ROOT.glob("puri_v5*.svg"))
DIST = ROOT / "dist"                # working output: data for the pages, proofs
FONTS = ROOT.parent / "fonts"       # the finished font, at the top of the repository

FAMILY, STYLE, VERSION = "MG Kartuli Puri", "Regular", "1.000"
AUTHOR = "Giorgi Maghlakelidze"
COPYRIGHT = f"Copyright 2024-2026 {AUTHOR}."
DESCRIPTION = "Decorative Georgian display font based on the lettering of an old bakery sign, \"Kartuli Puri\" (Georgian bread)."
LICENSE = ("Licensed under Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International "
           "(CC BY-NC-ND 4.0): free for personal and educational, non-commercial use. "
           "Commercial use needs the author's permission. See LICENSE.md.")
LICENSE_URL = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
URL = "https://github.com/dracid/MG-Kartuli-Puri"      # the project's page; written into the font
PAGE = "https://dracid.github.io/MG-Kartuli-Puri/"    # where docs/ is served: the explorer page
UPM = 1000          # the design grid: every measure in this file is in these units
FINE = 4            # the font file is written on a grid this many times finer (4000 units per em):
                    # on the 1000 grid, rounding bends the small curls at every joint of their curves
S = 20.0            # font units per mm of the drawing: 35.12 mm letter height -> 702 units

# The drawing's own grid, measured from the digits (mm)
T = 3.9755          # stroke width
G = 1.0361          # thin gap between strokes
BAR = 3.5166        # horizontal bar thickness
H = 35.12           # letter height
M = T + G           # one module
SLANT = 6.0145 / 13.4966   # dx/dy of the diagonal in "2" and "7"
DESC = 3.6          # depth of the drawn descenders

# Spacing, in font units
GAP = 60            # white space between two flat-sided letters
SPACE = 180         # advance of the word space
KERN_POWER = 3              # how strongly narrow stretches of white outweigh wide ones (see spacing.py)
KERN_MIN_CLEAR = 30         # two letters never come closer than this (preset 2 of 44 / 30 / 20)
KERN_STRENGTH = 1.0         # 0 = spacing by bounding box only, 1 = fully evened out
KERN_REF = "uni10D8"        # ი: flat on both sides, defines "no correction"

# The "bite": on the sign the spiral of უ reaches into the letter before it, and that letter is
# cut away around the spiral. The font does the same with a contextual alternate (calt).
CURL_TAPER = 150           # degrees over which the white channel of a redrawn curl thins to its tip
BITE_RIGHT = "uni10E3"      # უ; only bites if the chosen variant has the overhanging spiral
BITE_CLEAR = 21             # white line left around the spiral: the thin gap of the grid (G)
BITE_BODY_CLEAR = 52        # the hook of უ stays this far from the bitten letter (52 on the sign)
BITE_MIN_AREA = 400         # a cut smaller than this (units^2) is not worth a separate glyph
BITE_SKIP = set()           # glyph names that must not be bitten (cut looks wrong)
BITE_LOWER = "ც"            # letters whose part under the spiral is shortened instead: its top (the curl
                            # of ც) moves down and the straight stem below it gets shorter

ASCENT, DESCENT = 850, -150


# ---------------------------------------------------------------- geometry

def load_shapes():
    svg = SVG.parse(str(SRC), reify=True, ppi=25.4)   # ppi=25.4 keeps coordinates in mm
    shapes = {}
    for e in svg.elements():
        if isinstance(e, Shape) and e.id:
            shapes[e.id] = e
    return shapes


def r(v):
    return int(round(v))


def shape_segments(shape, fx, fy):
    """svgelements shape -> [(op, [(x, y), ...])] in unrounded font units (fx/fy map mm to units)."""
    pt = lambda p: (fx(p.x), fy(p.y))
    segs, is_open = [], False
    for seg in abs(SEPath(shape)):      # abs() applies any transform left on the shape (flipped rects)
        if isinstance(seg, Move):
            if is_open:
                segs.append(("closePath", []))
            segs.append(("moveTo", [pt(seg.end)]))
            is_open = True
        elif isinstance(seg, Close):
            segs.append(("closePath", []))
            is_open = False
        elif isinstance(seg, Line):
            segs.append(("lineTo", [pt(seg.end)]))
        elif isinstance(seg, CubicBezier):
            segs.append(("curveTo", [pt(seg.control1), pt(seg.control2), pt(seg.end)]))
        elif isinstance(seg, QuadraticBezier):
            segs.append(("qCurveTo", [pt(seg.control), pt(seg.end)]))
        elif isinstance(seg, Arc):
            for c in seg.as_cubic_curves():
                segs.append(("curveTo", [pt(c.control1), pt(c.control2), pt(c.end)]))
    if is_open:
        segs.append(("closePath", []))
    style = (shape.values.get("style") or "") + ";fill-rule:" + str(shape.values.get("fill-rule"))
    return segs, "evenodd" in style


def snap_table(values, tol=1.3):
    """Map coordinates that lie within `tol` units of each other to one integer, so that
    pieces drawn a hair apart end up sharing an edge instead of leaving a seam."""
    table, group = {}, []
    for v in sorted(set(values)):
        if group and v - group[0] > tol:
            table.update(dict.fromkeys(group, r(sum(group) / len(group))))
            group = []
        group.append(v)
    table.update(dict.fromkeys(group, r(sum(group) / len(group))))
    return table


def shapes_to_sk(shapes, fx, fy):
    parts = [shape_segments(e, fx, fy) for e in shapes]
    sx = snap_table([p[0] for segs, _ in parts for _, pts in segs for p in pts])
    sy = snap_table([p[1] for segs, _ in parts for _, pts in segs for p in pts])
    out = []
    for segs, evenodd in parts:
        sk = SkPath()
        pen = sk.getPen()
        for op, pts in segs:
            getattr(pen, op)(*[(sx[x], sy[y]) for x, y in pts])
        sk.fillType = FillType.EVEN_ODD if evenodd else FillType.WINDING
        out.append(sk)
    return out


def poly_to_sk(points):
    sk = SkPath()
    pen = sk.getPen()
    pts = [(r(x * S), r(y * S)) for x, y in points]
    pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.closePath()
    return sk


def union(paths):
    res = SkPath()
    for p in paths:
        p.simplify(fix_winding=True, clockwise=True)
        res = pathops.op(res, p, PathOp.UNION, fix_winding=True, clockwise=True)
    # drop slivers left where two pieces nearly touch
    clean = SkPath()
    for c in res.contours:
        if abs(c.area) >= 40:
            clean.addPath(c)
    return clean


def shifted(sk, dx):
    return sk.transform(1, 0, 0, 1, dx, 0)


def shifted_y(sk, dy):
    return sk.transform(1, 0, 0, 1, 0, dy)


def mirrored(sk):
    x0, _, x1, _ = sk.bounds
    out = sk.transform(-1, 0, 0, 1, x0 + x1, 0)
    out.simplify(fix_winding=True, clockwise=True)
    return out


def rotated(sk):
    """Half turn about the centre of the letter box, as 6 -> 9."""
    x0, _, x1, _ = sk.bounds
    out = sk.transform(-1, 0, 0, -1, x0 + x1, r(H * S))
    out.simplify(fix_winding=True, clockwise=True)
    return shifted(out, -out.bounds[0])


# The thin diagonal cut drawn through "0" and "6": rises to the right at 30 degrees.
CUT_SLOPE = 2.2955 / 3.976
CUT_THICK = 0.744      # measured vertically
CUT_LEFT = 18.979      # in "0", distance from the top of the letter to the cut at the left edge


def diagonal_cut(sk, left=CUT_LEFT):
    """Subtract a "0"-style cut whose upper edge meets the glyph's left edge `left` mm below the top."""
    x0, _, x1, _ = sk.bounds
    xa, xb = x0 / S - 1, x1 / S + 1
    ya, yb = H - left + (xa - x0 / S) * CUT_SLOPE, H - left + (xb - x0 / S) * CUT_SLOPE
    band = poly_to_sk([(xa, ya - CUT_THICK), (xb, yb - CUT_THICK), (xb, yb), (xa, ya)])
    return pathops.op(sk, band, PathOp.DIFFERENCE, fix_winding=True, clockwise=True)


def dilated(sk, d):
    """The shape grown by d on all sides."""
    ring = SkPath(sk)
    ring.stroke(2 * d, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4)
    ring.convertConicsToQuads(0.25)      # round joins come out as conics
    return pathops.op(sk, ring, PathOp.UNION, fix_winding=True, clockwise=True)


def signed_area(contour):
    pts = spacing.flatten(contour)[0]
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1])) / 2


def stroke_under(sk, hit):
    """x range of the stroke(s) of sk that `hit` (the part the spiral would remove) reaches lowest."""
    hx0, y, hx1, _ = hit.bounds
    strip = box_path(-9999, y, 9999, y + 4)
    runs = [c.bounds for c in pathops.op(sk, strip, PathOp.INTERSECTION, fix_winding=True, clockwise=True).contours]
    runs = [b for b in runs if b[2] > hx0 and b[0] < hx1] or [hit.bounds]
    return min(b[0] for b in runs), max(b[2] for b in runs)


def box_path(x0, y0, x1, y1):
    sk = SkPath()
    pen = sk.getPen()
    pen.moveTo((x0, y0)); pen.lineTo((x1, y0)); pen.lineTo((x1, y1)); pen.lineTo((x0, y1)); pen.closePath()
    return sk


def level_cut(sk, hit):
    """Everything from the lowest point of `hit` upwards, across the full width of the stroke it
    belongs to: the stroke ends level, below the spiral."""
    return box_path(stroke_under(sk, hit)[0] - 1, hit.bounds[1], 9999, 9999)


def lowered(sk, cutter, hit):
    """Shorten the stroke of sk that the cutter touches until it ends below the cutter: the head of
    the stroke (everything above its straight stem, like the curl of ც) is kept as drawn and moved
    down, and the stem loses the difference. Where the stem is shorter than that, the head slides
    over what is below it and is trimmed to the outline that was there.
    Returns None where that is not possible (no straight stem under the head)."""
    op = lambda a, b, how: pathops.op(a, b, how, fix_winding=True, clockwise=True)
    xl, xr = stroke_under(sk, hit)
    side = op(sk, box_path(xl, -9999, 9999, 9999), PathOp.INTERSECTION)     # the glyph from that stroke rightwards
    # straight stretches: rows where both edges of `side` stay where they are; the head sits on the topmost
    lo, hi = spacing.profile(side)
    rows, runs, start = spacing.ROWS, [], None
    for i in range(1, len(rows) + 1):
        same = i < len(rows) and np.isfinite(lo[i]) and abs(lo[i] - lo[i - 1]) < 0.5 and abs(hi[i] - hi[i - 1]) < 0.5
        if same and start is None:
            start = i - 1
        elif not same and start is not None:
            if i - 1 - start >= 15:
                runs.append((start, i - 1))
            start = None
    if not runs:
        return None
    split = rows[runs[-1][1]] - spacing.STEP                # the head starts here
    above = box_path(-9999, split, 9999, 9999)
    bulge = 12                                              # a head may be a little wider than its stem
    head = op(sk, box_path(xl - bulge, split, 9999, 9999), PathOp.INTERSECTION)
    under = op(cutter, box_path(xl, -9999, xr, 9999), PathOp.INTERSECTION).bounds[1]    # the stroke must end here
    down = head.bounds[3] - under
    if down <= 0 or split - down < rows[runs[0][0]]:
        return None
    head = shifted_y(head, -down)
    room = op(op(side, above, PathOp.UNION), box_path(xl - bulge, split - down, xl, split), PathOp.UNION)
    head = op(head, room, PathOp.INTERSECTION)              # below the old head: only where there was ink
    rest = op(sk, box_path(xl, split - down, 9999, 9999), PathOp.DIFFERENCE)
    rest = op(rest, box_path(xl - bulge, split, 9999, 9999), PathOp.DIFFERENCE)
    return op(rest, head, PathOp.UNION)


def make_bites(glyphs, spacer, lefts, cap, lower=()):
    """{left glyph name: (bitten outline, distance between its box and the box of BITE_RIGHT)}.
    lower: names whose part under the spiral is shortened (see lowered), or cut level where that
    is not possible, instead of getting the round cut.

    The pair is spaced as if the spiral did not exist: the left profile of უ is clipped to the
    left edge of its hook. Whatever the spiral then overlaps is cut out of the left letter."""
    right = glyphs[BITE_RIGHT]
    dl = spacer.left[BITE_RIGHT]
    rows = spacing.ROWS
    body_x = float(dl[(rows > 0) & (rows < 0.75 * cap)].min())      # left edge of the hook
    if body_x < 2 * BITE_CLEAR:
        return {}                                                   # this უ has no overhang
    body = np.maximum(dl, body_x)
    grown = dilated(right, BITE_CLEAR)
    body_spacer = spacing.Spacer({}, spacer.gap, cap, spacer.power, BITE_BODY_CLEAR, spacer.strength)
    body_spacer.left, body_spacer.right = spacer.left, spacer.right
    bites = {}
    for name in lefts:
        if name in BITE_SKIP:
            continue
        sk = glyphs[name]
        dist = body_spacer.box_distance(name, BITE_RIGHT, body)
        cutter = shifted(grown, sk.bounds[2] + dist)
        hit = pathops.op(sk, cutter, PathOp.INTERSECTION, fix_winding=True, clockwise=True)
        if abs(hit.area) < BITE_MIN_AREA:
            continue
        short = lowered(sk, cutter, hit) if name in lower else None
        if short is not None:
            bites[name] = (short, dist)
            continue
        if name in lower:
            cutter = level_cut(sk, hit)
        cut = pathops.op(sk, cutter, PathOp.DIFFERENCE, fix_winding=True, clockwise=True)
        # drop the crumbs the cut leaves next to the spiral: small pieces of ink (not holes) near the cut
        hx0, hy0, hx1, hy1 = hit.bounds
        contours = list(cut.contours)
        ink = signed_area(max(contours, key=lambda c: c.area)) > 0
        clean = SkPath()
        for c in contours:
            x0, y0, x1, y1 = c.bounds
            near = x1 > hx0 - 40 and x0 < hx1 + 40 and y1 > hy0 - 40 and y0 < hy1 + 40
            if not (near and c.area < 3000 and (signed_area(c) > 0) == ink):
                clean.addPath(c)
        bites[name] = (clean, dist)
    return bites


def even_inner_gap(sk):
    """ა: the curved top part is drawn 10 units from the stem, the hook at the bottom 22 (the thin
    gap of the grid). Trim the top part so both gaps are the same."""
    strip = box_path(-9999, 100, 9999, 104)                 # a row through the hook and the stem
    runs = sorted(c.bounds for c in pathops.op(sk, strip, PathOp.INTERSECTION, fix_winding=True, clockwise=True).contours)
    if len(runs) != 2:
        return sk
    gap = box_path(runs[0][2], 250, runs[1][0], 9999)       # the slit between them, continued upwards
    return pathops.op(sk, gap, PathOp.DIFFERENCE, fix_winding=True, clockwise=True)


def without_nicks(sk, tiny=2.0):
    """Remove dents left where two drawn shapes do not quite meet: an edge shorter than `tiny` between
    two straight edges is replaced by the point where those two meet, or simply left out if they
    are parallel (one edge continued with a slight offset)."""
    out = SkPath()
    pen = out.getPen()
    for c in sk.contours:
        segs = [(op, [np.array(q, float) for q in pts]) for op, pts in c.segments if op != "closePath"]
        n, drop = len(segs), {}
        for i in range(n):
            a, b, nxt, prev = segs[i], segs[(i + 1) % n], segs[(i + 2) % n], segs[i - 1]
            if "curveTo" in (a[0], b[0], nxt[0]) or b[0] != "lineTo":
                continue
            p, q = a[1][-1], b[1][-1]
            if np.hypot(*(q - p)) >= tiny:
                continue
            d1, d2 = p - prev[1][-1], nxt[1][-1] - q            # the edge arriving at p, the edge leaving q
            den = d1[0] * d2[1] - d1[1] * d2[0]
            x = p + ((q[0] - p[0]) * d2[1] - (q[1] - p[1]) * d2[0]) / den * d1 if abs(den) > 1e-6 else None
            if x is not None and np.hypot(*(x - p)) < 4 * tiny:
                drop[i], drop[(i + 1) % n] = x, None
            else:                                               # the two edges are one line, slightly offset
                drop[i], drop[(i + 1) % n] = None, None
        first = True
        for i, (op, pts) in enumerate(segs):
            if i in drop:
                if drop[i] is None:
                    continue
                pts = [drop[i]]
            if first:
                pen.moveTo(tuple(pts[-1])); first = False
            elif op == "curveTo":
                pen.curveTo(*[tuple(q) for q in pts])
            else:
                pen.lineTo(tuple(pts[-1]))
        pen.closePath()
    return out


def round_curl(sk):
    """Redraw a hand-drawn curl (რ, უ, ქ) as a regular spiral that follows it as closely as possible.

    The curl is the longest run of curves in the outline; the straight strokes around it stay as they
    are. It has an outer edge that winds inwards from the stroke to the tip in the middle, and an inner
    edge that comes back out to the stroke; between the turns lies the white channel. The outer edge
    becomes r = ball + k * angle^p around a fitted centre, and the inner edge follows it one turn
    further in at a constant channel width (the drawn channels wander between 4 and 19 units), so
    the black band thickens steadily from the tip to the stroke."""
    contours = list(sk.contours)
    top = max(contours, key=lambda c: sum(op == "curveTo" for op, _ in c.segments))
    segs, cur, start = [], None, None
    for op, pts in top.segments:
        pts = [np.array(q, float) for q in pts]
        if op == "moveTo":
            start = cur = pts[0]
        elif op == "lineTo":
            segs.append((cur, pts[0])); cur = pts[0]
        elif op == "curveTo":
            segs.append((cur, *pts)); cur = pts[-1]
        elif op == "closePath":
            if np.hypot(*(cur - start)) > 1e-6:
                segs.append((cur, start))
        else:
            return sk
    n = len(segs)
    soft = [len(s) == 4 or np.hypot(*(s[1] - s[0])) < 12 for s in segs]
    if all(soft) or not any(soft):
        return sk
    runs = []
    for i in range(n):
        if soft[i] and not soft[i - 1]:
            m = 0
            while soft[(i + m) % n]:
                m += 1
            runs.append((sum(len(segs[(i + j) % n]) == 4 for j in range(m)), i, m))
    _, i0, m = max(runs)
    run = [segs[(i0 + j) % n] for j in range(m)]
    rest = [segs[(i0 + m + j) % n] for j in range(n - m)]          # straight part, from the end of the run back to its start
    curves = [s if len(s) == 4 else (s[0], s[0] + (s[1] - s[0]) / 3, s[0] + (s[1] - s[0]) * 2 / 3, s[1]) for s in run]
    bez = lambda c, t: (1 - t) ** 3 * c[0] + 3 * (1 - t) ** 2 * t * c[1] + 3 * (1 - t) * t ** 2 * c[2] + t ** 3 * c[3]
    turn = lambda a, b_: np.arccos(np.clip(np.dot(a, b_) / (np.hypot(*a) * np.hypot(*b_) + 1e-9), -1, 1))
    tip = 1 + max(range(len(curves) - 1), key=lambda i: turn(curves[i][3] - bez(curves[i], 0.9), bez(curves[i + 1], 0.1) - curves[i + 1][0]))
    t = np.linspace(0, 1, 25)[:, None]
    dense = lambda cs: np.vstack([bez(c, t) for c in cs])
    length = lambda P: np.sum(np.hypot(*np.diff(P, axis=0).T))
    flipped = length(dense(curves[:tip])) < length(dense(curves[tip:]))
    if flipped:                                                 # drawn from the channel outwards: turn it round
        curves = [c[::-1] for c in curves[::-1]]
        tip = len(curves) - tip
    outer, inner = dense(curves[:tip]), dense(curves[tip:])
    polar = lambda P, C: (np.unwrap(np.arctan2(P[:, 1] - C[1], P[:, 0] - C[0])), np.hypot(P[:, 0] - C[0], P[:, 1] - C[1]))
    balls = np.arange(6.0, 18.0)[:, None]
    powers = np.arange(1.2, 2.3, 0.05)[None, :]
    best = None
    tipP = outer[-1]
    def scan(xs, ys):
        nonlocal best
        for cx in xs:
            for cy in ys:
                th, rr = polar(outer, (cx, cy))
                u = np.abs(th - th[-1])
                if np.any(np.diff(u) > 0.02) or u[0] < np.pi:
                    continue
                k = (rr[0] - balls) / u[0] ** powers
                err = np.sum((balls + k * u[:, None, None] ** powers - rr[:, None, None]) ** 2, axis=0)
                j = np.unravel_index(np.argmin(err), err.shape)
                if best is None or err[j] < best[0]:
                    best = (err[j], cx, cy, balls[j[0], 0], powers[0, j[1]], k[j], th[-1], u[0], np.sign(th[0] - th[-1]))
    scan(np.arange(tipP[0] - 28, tipP[0] + 29, 2), np.arange(tipP[1] - 28, tipP[1] + 29, 2))
    if best is None:
        return sk
    scan(np.arange(best[1] - 2, best[1] + 3), np.arange(best[2] - 2, best[2] + 3))
    err, cx, cy, ball, p, k, th_end, u_start, way = best
    centre = np.array([cx, cy])
    turn_ = 2 * np.pi
    r_outer = lambda u: ball + k * np.maximum(u, 0) ** p
    th2, rr2 = polar(inner, centre)
    u2 = np.abs(th2 - th2[0]) + turn_
    width = rr2 - r_outer(u2 - turn_)
    mid = (u2 > turn_ + np.pi / 2) & (u2 < u2[-1] - np.pi / 2)
    channel = float(np.median(width[mid]))
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    r_inner = lambda u: r_outer(u - turn_) + channel * ease((u - turn_) / np.radians(CURL_TAPER))
    point = lambda rf, u: centre + rf(u) * np.array([np.cos(th_end + way * u), np.sin(th_end + way * u)])

    def arcs(rf, ua, ub):
        nn = max(1, int(np.ceil(abs(ub - ua) / np.radians(60) - 0.2)))
        us, h, du = np.linspace(ua, ub, nn + 1), 1e-4, (ub - ua) / nn
        P = [point(rf, u) for u in us]
        D = [(point(rf, u + h) - point(rf, u - h)) / (2 * h) for u in us]
        out = []
        for i in range(nn):
            h0, h1, want = D[i] * du / 3, -D[i + 1] * du / 3, rf((us[i] + us[i + 1]) / 2)
            midp = lambda f: (P[i] + P[i + 1]) / 2 + 0.375 * f * (h0 + h1)
            lo, hi = 0.7, 1.5
            for _ in range(30):
                f = (lo + hi) / 2
                if np.hypot(*(midp(f) - centre)) < want:
                    lo = f
                else:
                    hi = f
            out.append((P[i], P[i] + f * h0, P[i + 1] + f * h1, P[i + 1]))
        return out

    leave = u2[-1] - np.radians(95)
    new = arcs(r_outer, u_start, 0) + arcs(r_inner, turn_, leave)
    p0, end = new[-1][3], curves[-1][3]
    d0 = point(r_inner, leave + 1e-4) - point(r_inner, leave - 1e-4)
    d1 = curves[-1][3] - bez(curves[-1], 0.9)
    reach = np.hypot(*(end - p0)) / 3
    new.append((p0, p0 + d0 / np.hypot(*d0) * reach, end - d1 / np.hypot(*d1) * reach, end))
    if flipped:
        new = [c[::-1] for c in new[::-1]]

    out = SkPath()
    for c in contours:
        if c is not top:
            out.addPath(c)
    pen = out.getPen()
    pen.moveTo(tuple(rest[0][0]))
    for s in rest:
        pen.lineTo(tuple(s[-1]))
    for c in new:
        pen.curveTo(*[tuple(q) for q in c[1:]])
    pen.closePath()
    out.simplify(fix_winding=True, clockwise=True)
    return shifted(out, -out.bounds[0])


def xor_ratio(a, b):
    x = pathops.op(a, b, PathOp.XOR, fix_winding=True)
    return abs(x.area) / max(abs(a.area), 1)


# ---------------------------------------------------------------- constructed glyphs (mm, y up from baseline)

def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def slab(x, y0, y1, w=T, slant=SLANT):
    """Parallelogram leaning right, bottom-left corner at (x, y0)."""
    dx = (y1 - y0) * slant
    return [(x, y0), (x + w, y0), (x + w + dx, y1), (x + dx, y1)]


def bracket(w, chamfer):
    c = chamfer
    pts = [(c, 0), (w, 0), (w, BAR), (T, BAR), (T, H - BAR), (w, H - BAR), (w, H), (c, H)]
    if c:
        pts += [(0, H - c), (0, c)]
    return pts


TICK = T + DESC                       # height of comma / quote marks
QY = H - TICK
QUESTION = [
    # hook copied from the drawn "2"
    [(0, H), (0, H - 6.607), (T, H - 6.607), (T, H - 4.045), (M, H - 4.045), (M, H - 16.79), (M + T, H - 16.79), (M + T, H)],
    slab(M - (H - 16.79 - G - M) * SLANT, M, H - 16.79 - G),
    rect(M - (H - 16.79 - G - M) * SLANT, 0, M - (H - 16.79 - G - M) * SLANT + T, T),
]

CONSTRUCTED = {
    # name: (codepoints, polygons)
    "period":        ([0x2E], [rect(0, 0, T, T)]),
    "comma":         ([0x2C, 0x201A], [slab(0, -DESC, T)]),
    "colon":         ([0x3A], [rect(0, 0, T, T), rect(0, 3 * M, T, 3 * M + T)]),
    "semicolon":     ([0x3B], [slab(0, -DESC, T), rect(TICK * SLANT, 3 * M, TICK * SLANT + T, 3 * M + T)]),
    "ellipsis":      ([0x2026], [rect(i * (T + 2 * G), 0, i * (T + 2 * G) + T, T) for i in range(3)]),
    "exclam":        ([0x21], [rect(0, 0, T, T), rect(0, M, T, H)]),
    "question":      ([0x3F], QUESTION),
    "hyphen":        ([0x2D, 0x2010, 0x2011], [rect(0, H / 2 - BAR / 2, 2 * T + G, H / 2 + BAR / 2)]),
    "endash":        ([0x2013], [rect(0, H / 2 - BAR / 2, 3 * T + 2 * G, H / 2 + BAR / 2)]),
    "emdash":        ([0x2014], [rect(0, H / 2 - BAR / 2, 5 * T + 4 * G, H / 2 + BAR / 2)]),
    "quotesingle":   ([0x27, 0x2018, 0x2019], [slab(0, QY, H)]),
    "quotedbl":      ([0x22, 0x201C, 0x201D], [slab(0, QY, H), slab(M, QY, H)]),
    "quotedblbase":  ([0x201E], [slab(0, -DESC, T), slab(M, -DESC, T)]),
    "slash":         ([0x2F], [slab(0, 0, H, T, (2 * T + 2 * G) / H)]),
    "parenleft":     ([0x28], [bracket(6.6, 2.6)]),
    "parenright":    ([0x29], [[(6.6 - x, y) for x, y in bracket(6.6, 2.6)]]),
    "bracketleft":   ([0x5B], [bracket(7.2, 0)]),
    "bracketright":  ([0x5D], [[(7.2 - x, y) for x, y in bracket(7.2, 0)]]),
}

DIGIT_NAMES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]

# Variants that are not in the drawing but are assembled from drawn glyphs:
# (char, note, source char, source variant index, operation)
DERIVED = [
    ("რ", "NEW: your რ, curl redrawn as an even spiral", "რ", 0, lambda sk: round_curl(sk)),
    ("უ", "NEW: your უ, curl redrawn as an even spiral", "უ", 1, lambda sk: round_curl(sk)),
    ("ქ", "NEW: your ქ, curl redrawn as an even spiral", "ქ", 0, lambda sk: round_curl(sk)),
    ("ჟ", "NEW: your ჟ, curl redrawn as an even spiral", "ჟ", 0, lambda sk: round_curl(sk)),
    ("9", "NEW: your 6 turned upside down", "6", 0, rotated),
    ("9", "NEW: your 9, cut through the bowl", "9", 0, lambda sk: diagonal_cut(sk, 8.6)),
    ("9", "NEW: your 9, cut level with 0 and 6", "9", 0, diagonal_cut),
]

# Corrections applied to every drawn variant of a letter: char -> operation
ADJUST = {"ა": lambda sk: even_inner_gap(sk),
          "ჟ": lambda sk: without_nicks(sk)}                  # a 1-unit dent where the arm meets the top

ALPHABET = "აბგდევზთიკლმნოპჟრსტუფქღყშჩცძწჭხჯჰ"


def base_name(ch):
    if ch.isdigit():
        return DIGIT_NAMES[int(ch)]
    return "uni%04X" % ord(ch)


# ---------------------------------------------------------------- build

def build():
    shapes = load_shapes()
    sources = json.loads((ROOT / "glyph_sources.json").read_text(encoding="utf8"))
    sel_file = ROOT / "selection.json"
    selection = json.loads(sel_file.read_text(encoding="utf8")) if sel_file.exists() else {}

    # 1. union the shapes of every drawn variant, x origin at its left edge
    drawn = {}
    for entry in sources:
        variants = []
        for v in entry["variants"]:
            els = [shapes[i] for i in v["ids"]]
            x0 = min(e.bbox()[0] for e in els)
            base = v["baseline"]
            sk = union(shapes_to_sk(els, lambda x: (x - x0) * S, lambda y: (base - y) * S))
            sk = shifted(sk, -sk.bounds[0])
            if entry["char"] in ADJUST:
                sk = ADJUST[entry["char"]](sk)
            variants.append({"note": v["note"], "sk": sk, "origin": "drawn"})
        drawn[entry["char"]] = variants

    for ch, note, src, idx, how in DERIVED:
        drawn.setdefault(ch, []).append({"note": note, "sk": how(drawn[src][idx]["sk"]), "origin": "new"})

    # 2. drop variants that are identical to an earlier one of the same letter
    chars = {}
    for ch, variants in drawn.items():
        kept = []
        for v in variants:
            twin = next((k for k in kept if xor_ratio(k["sk"], v["sk"]) < 0.004), None)
            if twin is not None:
                twin["note"] += " = " + v["note"]
                continue
            kept.append(v)
        chars[ch] = kept

    # 3. glyph list: default variant first, the rest as .altN
    glyphs = {}          # name -> skia path
    cmap = {}
    alternates = {}      # base name -> [alt names]
    review = []
    order_chars = [c for c in ALPHABET if c in chars] + [str(d) for d in range(10)]
    for ch in order_chars:
        variants = chars[ch]
        default = selection.get(ch, 0)
        if not 0 <= default < len(variants):
            raise SystemExit(f"selection.json: {ch} has no variant {default}")
        name = base_name(ch)
        ordered = [variants[default]] + [v for i, v in enumerate(variants) if i != default]
        alts = []
        for n, v in enumerate(ordered):
            gname = name if n == 0 else f"{name}.alt{n}"
            glyphs[gname] = v["sk"]
            v["glyph"] = gname
            if n:
                alts.append(gname)
        if alts:
            alternates[name] = alts
        cmap[ord(ch)] = name
        if 0x10D0 <= ord(ch) <= 0x10FA:                  # Mtavruli capitals reuse the same shapes
            cmap[ord(ch) - 0x10D0 + 0x1C90] = name
        review.append({"char": ch, "name": name, "default": default, "variants": variants})

    for name, (cps, polys) in CONSTRUCTED.items():
        sk = union([poly_to_sk(p) for p in polys])
        glyphs[name] = shifted(sk, -sk.bounds[0])
        for cp in cps:
            cmap[cp] = name

    # 4. spacing, outlines, metrics
    cap = r(H * S)
    kernable = [v["glyph"] for e in review for v in e["variants"]]
    spacer = spacing.Spacer(glyphs, GAP, cap, KERN_POWER, KERN_MIN_CLEAR, KERN_STRENGTH)
    lsb, rsb, kern = spacer.solve(kernable, KERN_REF)

    # 4b. letters bitten by a following უ. A bitten letter is only ever followed by უ, so the overlap
    # is put into its advance width: the pair then fits wherever calt works, with or without kerning.
    whole = set(selection.get("no_bite", []))          # letters that are never bitten
    letters = [v["glyph"] for e in review if not e["char"].isdigit() and e["char"] not in whole
               for v in e["variants"]]
    lower = {v["glyph"] for e in review if e["char"] in BITE_LOWER for v in e["variants"]}
    bites = make_bites(glyphs, spacer, letters, cap, lower)
    bite_name = {n: n + ".bite" for n in bites}
    for (a, b), v in list(kern.items()):
        if b in bites:
            kern[(a, bite_name[b])] = v
    bite_dx = {n: r(dist) - rsb[n] - lsb[BITE_RIGHT] for n, (_, dist) in bites.items()}
    notdef = SkPath()
    notdef.addPath(poly_to_sk(rect(0, 0, 2 * T + G, H)))
    notdef.addPath(poly_to_sk(rect(BAR, BAR, 2 * T + G - BAR, H - BAR)))
    notdef.fillType = FillType.EVEN_ODD
    notdef.simplify(fix_winding=True, clockwise=True)

    tt, metrics = {}, {}

    def add(name, sk, advance=None, like=None, dx=0):
        """like: glyph whose bearings and width this one copies (its outline shares that origin).
        dx: change of the advance width."""
        pen = TTGlyphPen(None)
        if advance is None:
            x0, _, x1, _ = (glyphs[like] if like else sk).bounds
            left = lsb.get(like or name, GAP // 2)
            shifted(sk, left - x0).transform(FINE, 0, 0, FINE, 0, 0).draw(Cu2QuPen(pen, max_err=1.0))
            advance = left + r(x1 - x0) + rsb.get(like or name, GAP // 2) + dx
        tt[name] = pen.glyph()
        tt[name].recalcBounds(None)
        metrics[name] = (advance * FINE, getattr(tt[name], "xMin", 0))

    add(".notdef", notdef)
    add("space", SkPath(), SPACE)
    add("uni00A0", SkPath(), SPACE)
    cmap[0x20], cmap[0xA0] = "space", "uni00A0"
    for name, sk in glyphs.items():
        add(name, sk)
    for name, (sk, _) in bites.items():
        add(bite_name[name], sk, like=name, dx=bite_dx[name])

    order = list(tt)
    fb = FontBuilder(UPM * FINE, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(tt)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT * FINE, descent=DESCENT * FINE)
    fb.setupNameTable({
        "familyName": FAMILY,
        "styleName": STYLE,
        "uniqueFontIdentifier": f"{FAMILY} {STYLE} {VERSION}",
        "fullName": f"{FAMILY} {STYLE}",
        "psName": f"{FAMILY.replace(' ', '')}-{STYLE}",
        "version": f"Version {VERSION}",
        "copyright": COPYRIGHT,
        "manufacturer": AUTHOR,
        "designer": AUTHOR,
        "description": DESCRIPTION,
        "licenseDescription": LICENSE,
        "licenseInfoURL": LICENSE_URL,
        **({"vendorURL": URL} if URL else {}),
    })
    fb.setupOS2(sTypoAscender=ASCENT * FINE, sTypoDescender=DESCENT * FINE, sTypoLineGap=0,
                usWinAscent=ASCENT * FINE, usWinDescent=-DESCENT * FINE, sxHeight=cap * FINE, sCapHeight=cap * FINE,
                achVendID="MG  ", fsType=0)
    fb.setupPost(underlinePosition=-90 * FINE, underlineThickness=40 * FINE)
    fb.updateHead(fontRevision=float(VERSION))
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)

    # 5. OpenType features: alternates (salt / aalt list every alternate, ssNN picks the Nth) and kerning
    fea = ["languagesystem DFLT dflt;", "languagesystem geor dflt;"]
    if alternates:
        pick = "\n".join(f"  sub {b} from [{' '.join(a)}];" for b, a in alternates.items())
        fea += [f"feature aalt {{\n{pick}\n}} aalt;", f"feature salt {{\n{pick}\n}} salt;"]
        for n in range(max(len(a) for a in alternates.values())):
            subs = "\n".join(f"  sub {b} by {a[n]};" for b, a in alternates.items() if len(a) > n)
            fea.append(f"feature ss{n + 1:02d} {{\n{subs}\n}} ss{n + 1:02d};")
    if bites:
        # after the alternates, so a letter picked through salt / ssNN is bitten too
        fea.append("@bitable = [%s];\n@bitten = [%s];\nfeature calt {\n  sub @bitable' %s by @bitten;\n} calt;"
                   % (" ".join(bites), " ".join(bite_name[n] for n in bites), BITE_RIGHT))
    if kern:
        pairs = "\n".join(f"  pos {a} {b} {v * FINE};" for (a, b), v in kern.items())
        fea.append(f"feature kern {{\n{pairs}\n}} kern;")
    addOpenTypeFeaturesFromString(fb.font, "\n".join(fea))

    DIST.mkdir(exist_ok=True)
    FONTS.mkdir(exist_ok=True)
    out = FONTS / f"{FAMILY.replace(' ', '')}-{STYLE}.ttf"
    fb.save(out)

    # 6. data for the review page
    def svg_d(sk):
        pen = SVGPathPen(None, ntos=lambda v: f"{round(v * FINE) / FINE:g}")    # the precision of the font file
        sk.draw(pen)
        return pen.getCommands()

    data = {
        "metrics": {"upm": UPM, "cap": cap, "ascent": ASCENT, "descent": DESCENT, "gap": GAP, "space": SPACE},
        "kern": {f"{a} {b}": v for (a, b), v in kern.items()},
        "bite": {"right": BITE_RIGHT if bites else None,
                 "glyphs": {n: {"glyph": bite_name[n], "d": svg_d(sk), "dx": bite_dx[n]} for n, (sk, _) in bites.items()}},
        "letters": [{
            "char": e["char"], "default": e["default"],
            "variants": [{"note": v["note"], "origin": v["origin"], "glyph": v["glyph"], "d": svg_d(v["sk"]),
                          "lsb": lsb[v["glyph"]], "rsb": rsb[v["glyph"]],
                          "w": r(v["sk"].bounds[2]), "top": r(v["sk"].bounds[3]), "bottom": r(v["sk"].bounds[1])}
                         for v in e["variants"]],
        } for e in review],
        "punctuation": [{"name": n, "chars": "".join(chr(c) for c in cps), "glyph": n, "d": svg_d(glyphs[n]),
                         "lsb": lsb[n], "rsb": rsb[n],
                         "w": r(glyphs[n].bounds[2]), "top": r(glyphs[n].bounds[3]), "bottom": r(glyphs[n].bounds[1])}
                        for n, (cps, _) in CONSTRUCTED.items()],
    }
    (DIST / "review_data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")

    print(f"{out.name}: {len(order)} glyphs, {len(cmap)} code points, {len(kern)} kerning pairs, {len(bites)} bitten letters")
    for e in review:
        print(f"  {e['char']} {len(e['variants'])} variant(s): " + " | ".join(v["note"] for v in e["variants"]))


if __name__ == "__main__":
    build()
