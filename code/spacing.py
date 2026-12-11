# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Giorgi Maghlakelidze. See ../LICENSE-MIT.txt.
"""Optical spacing for MG Kartuli Puri.

Every glyph is reduced to two profiles: how far its ink is from the left and from the
right edge of its box at each height. For a pair of glyphs the white space between them
is then known row by row. A pair is set so that the white space, averaged over the letter
height, equals the gap between two flat-sided letters, but never so close that the two
shapes come nearer than `min_clear` anywhere.

The average is a power mean with a negative exponent (-`power`), so narrow stretches count
for much more than wide ones, and a narrow stretch counts for more the longer it is:
  - two flat sides                      -> exactly `gap` apart
  - a small part sticking out           -> it may come close (down to `min_clear`), the
                                           stems behind it stay near `gap`
  - a long part sticking out            -> it stays well clear, almost at `gap`
  - a wide open area                    -> adds next to nothing, it cannot pull letters together
power 1 is the harmonic mean; the larger it is, the more the closest stretch alone decides.

Half of the correction that depends on one glyph only goes into its side bearings, which
is as far as bearings can go without two open letters crowding each other where kerning
is ignored; the remainder becomes pair kerning.
"""
import numpy as np
from fontTools.pens.basePen import decomposeQuadraticSegment

STEP = 2                 # row height in font units
YLO, YHI = -120, 840     # rows cover descenders and the flags above the letter height
ROWS = np.arange(YLO + STEP / 2, YHI, STEP)


def flatten(sk, n=8):
    """Skia path -> list of polygons (curves sampled)."""
    ts = np.linspace(0, 1, n + 1)[1:]
    contours, cur = [], None
    for op, pts in sk.segments:
        if op == "moveTo":
            cur = [pts[0]]
            contours.append(cur)
        elif op == "lineTo":
            cur.append(pts[0])
        elif op == "curveTo":
            p0, (p1, p2, p3) = cur[-1], pts
            for t in ts:
                u = 1 - t
                cur.append(tuple(u**3 * p0[i] + 3 * u * u * t * p1[i] + 3 * u * t * t * p2[i] + t**3 * p3[i] for i in (0, 1)))
        elif op == "qCurveTo":
            for c, e in decomposeQuadraticSegment(pts):
                p0 = cur[-1]
                for t in ts:
                    u = 1 - t
                    cur.append(tuple(u * u * p0[i] + 2 * u * t * c[i] + t * t * e[i] for i in (0, 1)))
    return contours


def profile(sk, ys=ROWS):
    """Leftmost and rightmost ink x at each row (inf / -inf where the row is empty)."""
    left = np.full(len(ys), np.inf)
    right = np.full(len(ys), -np.inf)
    for contour in flatten(sk):
        for (x1, y1), (x2, y2) in zip(contour, contour[1:] + contour[:1]):
            if y1 == y2:
                continue
            lo, hi = sorted((y1, y2))
            i0, i1 = np.searchsorted(ys, lo), np.searchsorted(ys, hi)
            if i0 == i1:
                continue
            xs = x1 + (ys[i0:i1] - y1) * (x2 - x1) / (y2 - y1)
            left[i0:i1] = np.minimum(left[i0:i1], xs)
            right[i0:i1] = np.maximum(right[i0:i1], xs)
    return left, right


def _shifts(a, h):
    """Rows shifted by -h..+h: row y of result[i] is a[y + i - h] (inf outside)."""
    pad = np.pad(a, h, constant_values=np.inf)
    return np.stack([pad[i:i + len(a)] for i in range(2 * h + 1)])


class Spacer:
    """paths: {glyph name: skia path with its left edge at x=0}."""

    def __init__(self, paths, gap, cap_height, power, min_clear, strength=1.0):
        self.gap, self.power, self.min_clear, self.strength = gap, power, min_clear, strength
        self.band = (ROWS > 0) & (ROWS < cap_height)
        self.reach = int(round(min_clear / STEP))
        # horizontal distance two points must keep when they are (i - reach) rows apart, so that
        # their real (diagonal) distance is at least min_clear
        self.need = np.sqrt(np.maximum(min_clear**2 - (np.arange(-self.reach, self.reach + 1) * STEP) ** 2, 0))
        self.left, self.right = {}, {}      # distance of the ink from the left / right box edge, per row
        for name, sk in paths.items():
            if list(sk.contours):
                lo, hi = profile(sk)
                self.left[name], self.right[name] = lo, sk.bounds[2] - hi
        self._shifted = {}

    def _left_shifts(self, name, left):
        if left is not None:
            return _shifts(left, self.reach)
        if name not in self._shifted:
            self._shifted[name] = _shifts(self.left[name], self.reach)
        return self._shifted[name]

    def box_gap_needed(self, a, b, left=None):
        """Smallest distance between the two boxes that keeps the shapes min_clear apart."""
        nearest = (self.right[a][None, :] + self._left_shifts(b, left)).min(axis=1)     # per vertical offset
        return float(np.max(self.need - nearest))

    def box_distance(self, a, b, left=None):
        """Ideal distance between the box of a and the box of b. `left` replaces b's left profile."""
        dl = self.left[b] if left is None else left
        g = self.right[a][self.band] + dl[self.band]        # white space per row when the boxes touch
        g = g[np.isfinite(g)]
        lo, hi = -600.0, float(self.gap)                    # the boxes are never further apart than gap
        for _ in range(24):
            mid = (lo + hi) / 2
            if np.mean(np.maximum(g + mid, 1.0) ** -self.power) ** (-1 / self.power) > self.gap:
                hi = mid
            else:
                lo = mid
        return max(self.gap + self.strength * (hi - self.gap), self.box_gap_needed(a, b, left))

    def solve(self, kernable, ref, threshold=4):
        """kernable: names that get optical spacing (letters, digits); the rest keep gap/2 bearings.
        ref: a flat-sided glyph that defines "no correction".
        Returns (lsb, rsb, kern) with kern = {(left name, right name): units}."""
        dist = {(a, b): self.box_distance(a, b) for a in kernable for b in kernable}
        half = self.gap / 2
        lsb = {n: half for n in self.left}
        rsb = {n: half for n in self.left}
        for n in kernable:
            # Only half of a glyph's own correction goes into its bearing. Two open sides that meet
            # then still keep `min_clear` between them where kerning is not applied.
            lsb[n] = half + (dist[(ref, n)] - self.gap) / 2
            rsb[n] = half + (dist[(n, ref)] - self.gap) / 2
        lsb = {n: int(round(v)) for n, v in lsb.items()}
        rsb = {n: int(round(v)) for n, v in rsb.items()}

        kern, kset = {}, set(kernable)
        for a in self.left:
            for b in self.left:
                if a in kset and b in kset:
                    v = dist[(a, b)] - rsb[a] - lsb[b]
                else:                                    # punctuation: only push apart on collision
                    v = max(0.0, self.box_gap_needed(a, b) - (rsb[a] + lsb[b]))
                v = int(round(v))
                if abs(v) >= threshold:
                    kern[(a, b)] = v
        return lsb, rsb, kern
