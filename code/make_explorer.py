#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Giorgi Maghlakelidze. See ../LICENSE-MIT.txt.
"""Fill explorer_template.html with dist/review_data.json -> ../docs/index.html, the public page where
visitors type their own text and look at every glyph (run after build_font.py).

../docs/ is what GitHub Pages serves, so the font file is copied next to the page for the download button.
"""
import json
import pathlib
import shutil
from build_font import FAMILY, PAGE, STYLE, URL, VERSION

ROOT = pathlib.Path(__file__).parent
font = ROOT.parent / "fonts" / f"{FAMILY.replace(' ', '')}-{STYLE}.ttf"
data = json.loads((ROOT / "dist" / "review_data.json").read_text(encoding="utf8"))
for letter in data["letters"]:                      # the working notes of the review page stay out of the public page
    for v in letter["variants"]:
        del v["note"], v["origin"]

links = f'<a href="{URL}/blob/main/LICENSE.md">License details</a> · <a href="{URL}">Source and history on GitHub</a>' if URL else "The details are in LICENSE.md."
foot = f'<a href="{URL}/tree/main/code">How the font was made</a>.' if URL else ""
html = (ROOT / "explorer_template.html").read_text(encoding="utf8")
for mark, value in (("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":"))), ("/*FONTFILE*/", font.name),
                    ("/*LINKS*/", links), ("/*FOOTLINKS*/", foot), ("/*VERSION*/", VERSION), ("/*PAGE*/", PAGE)):
    assert html.count(mark) >= 1, mark
    html = html.replace(mark, value)
out = ROOT.parent / "docs" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf8")
shutil.copy2(font, out.parent / font.name)
print(out.relative_to(ROOT.parent), f"{len(html) // 1024} KB")
