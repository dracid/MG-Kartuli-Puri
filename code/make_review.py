#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Giorgi Maghlakelidze. See ../LICENSE-MIT.txt.
"""Fill review_template.html with dist/review_data.json -> dist/review/index.html (run after build_font.py)."""
import datetime
import pathlib
ROOT = pathlib.Path(__file__).parent
data = (ROOT / "dist" / "review_data.json").read_text(encoding="utf8")
html = (ROOT / "review_template.html").read_text(encoding="utf8").replace("/*DATA*/", data, 1).replace("/*STAMP*/", "build " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), 1)
out = ROOT / "dist" / "review" / "index.html"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html, encoding="utf8")
print(out.relative_to(ROOT), f"{len(html) // 1024} KB")
