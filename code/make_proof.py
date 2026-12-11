#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Giorgi Maghlakelidze. See ../LICENSE-MIT.txt.
"""Render proofs of the font, shaped with HarfBuzz so kerning is applied.

    .venv/bin/python make_proof.py            -> dist/proof.png, dist/spacing_compare.png
"""
import pathlib
import cairosvg
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = pathlib.Path(__file__).parent
FONT = ROOT.parent / "fonts" / "MGKartuliPuri-Regular.ttf"
BOX_GAP = 68        # letter gap used for the "box" (no optical spacing) comparison


class Proof:
    def __init__(self, font=FONT):
        self.tt = TTFont(font)
        self.gs = self.tt.getGlyphSet()
        self.glyf = self.tt["glyf"]
        self.order = self.tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(pathlib.Path(font).read_bytes()))
        self.cache = {}
        self.fine = self.tt["head"].unitsPerEm / 1000      # the file's grid is finer than the 1000-unit design grid

    def outline(self, name):
        if name not in self.cache:
            pen = SVGPathPen(self.gs)
            self.gs[name].draw(pen)
            self.cache[name] = pen.getCommands()
        return self.cache[name]

    def line(self, text, mode="font"):
        """mode: 'font' = as the font sets it, 'nokern' = side bearings only, 'box' = bounding boxes + BOX_GAP.
        Returns (svg paths, width)."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": mode == "font", "calt": mode != "box"})
        x, parts, k = 0, [], self.fine                   # x and the returned width are in design units
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            name = self.order[info.codepoint]
            g = self.glyf[name]
            if mode == "box" and g.numberOfContours:
                parts.append(f'<path transform="translate({x + BOX_GAP / 2 - g.xMin / k} 0) scale({1 / k})" d="{self.outline(name)}"/>')
                x += (g.xMax - g.xMin) / k + BOX_GAP
            else:
                if g.numberOfContours:
                    parts.append(f'<path transform="translate({x + pos.x_offset / k} 0) scale({1 / k})" d="{self.outline(name)}"/>')
                x += pos.x_advance / k
        return "".join(parts), x


def sheet(rows, out, width=2400, pitch=1000):
    """rows: [(Proof, text, mode, colour)]"""
    body, wmax = [], 1
    for i, (proof, text, mode, colour) in enumerate(rows):
        paths, w = proof.line(text, mode)
        wmax = max(wmax, w)
        body.append(f'<g fill="{colour}" transform="translate(60 {i * pitch + 850}) scale(1 -1)">{paths}</g>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wmax + 120} {len(rows) * pitch + 60}">{"".join(body)}</svg>'
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(out), output_width=width, background_color="white")
    print(out.relative_to(ROOT))


if __name__ == "__main__":
    p = Proof()
    sheet([(p, t, "font", "#000") for t in [
        "ქართული პური", "აბგდევზთიკლმნოპჟრ", "სტუფქღყშჩცძწჭხჯჰ", "0123456789",
        "გამარჯობა, საქართველო!", "„თბილისი“ (1958) - რა? ა.ბ: გ; დ/ე… [ვ]",
        "თუთა გული ბუ რუკა მუხა", "კუ ზუ წუთი ჩუმი შუა ჭუჭყი"]], ROOT / "dist" / "proof.png")
    words = ["ქართული პური", "საქართველო კაკალი", "ხაჭაპური ღვინო ყველი", "წყალი ჭიქა ძროხა ჯიხვი",
             "შოთა რუსთაველი", "ჟურნალი ფანჯარა ცისფერი", "მჭადი ზღვა ჰაერი 1974"]
    rows = []
    for w in words:
        rows += [(p, w, "box", "#b33"), (p, w, "font", "#000")]
    sheet(rows, ROOT / "dist" / "spacing_compare.png", width=2600)
