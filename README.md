# MG Kartuli Puri

A decorative Georgian display font, drawn after the lettering of an old bakery sign:
"ქართული პური", Georgian bread.

The sign that started it:

![photograph of the old bakery sign](history/00_sign_inspiration.png)

The same sign redrawn as vector art, with the lettering set in the font:

![the sign redrawn](posters/01_sign_recreated.png)

## Specimen

![specimen sheet](posters/00_specimen.png)

## Try it

**[Open the font explorer](https://dracid.github.io/MG-Kartuli-Puri/)**: type your own text, switch between the drawn versions of
each letter and look at every glyph. The same page is in this repository as `docs/index.html` and
needs nothing but a browser.

## What is in the font

- The 33 letters of the modern Georgian alphabet (Mkhedruli). Mtavruli capitals show the same shapes.
- Digits 0–9 and basic punctuation: `. , : ; ! ? - – — ( ) [ ] / ' " „ “ …`
- No Latin letters. Applications substitute another font for them.
- **Kerning** worked out optically for every pair of letters.
- **The bite before უ.** As on the sign, the spiral of უ reaches into the letter before it, and that
  letter is cut away around the spiral. This happens by itself wherever contextual alternates are on,
  which is the default almost everywhere.
- **Alternates.** Several letters come in more than one drawn version (`salt`, `ss01` … `ss06`).

## Download and install

Take [`dist/MGKartuliPuri-Regular.ttf`](https://github.com/dracid/MG-Kartuli-Puri/raw/main/dist/MGKartuliPuri-Regular.ttf) and install it the usual way for your system (on Linux: copy it
to `~/.local/share/fonts/` and run `fc-cache -f`).

## Made with it

Two wine labels and a page for Rustaveli, besides the sign above. All of them are in `posters/` as
SVG, with the lettering as outlines, so they open without the font installed.

![საფერავი: a red wine label](posters/02_wine_label.png)

![ვისმინო: a white wine label](posters/04_vismino_label.png)

![ვეფხისტყაოსანი: a page for Rustaveli](posters/03_rustaveli.png)

## License

[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/): free for personal and
educational use. You may share the font unchanged, with credit. What you make with it is yours and
needs no credit line. For commercial use, ask: the author grants commercial licenses on request.
The details are in [LICENSE.md](LICENSE.md).

The build scripts are under the [MIT License](LICENSE-MIT.txt), so the code can be reused freely.

© 2024–2026 Giorgi Maghlakelidze

The photograph of the sign in this repository is not the author's and is not covered by the
license; its author is not known. If it is yours and you would like it credited or removed, please
open an issue.

## How it was made

The letters were drawn in Inkscape; the scripts here turn that drawing into the font. The story of
the project, with pictures of every step, is in [HISTORY.md](HISTORY.md).

## Rebuild

    .venv/bin/python build_font.py     # -> dist/MGKartuliPuri-Regular.ttf, dist/review_data.json
    .venv/bin/python make_review.py    # -> dist/review/index.html (variant review page)
    .venv/bin/python make_proof.py     # -> dist/proof.png, dist/spacing_compare.png (shaped with HarfBuzz)
    .venv/bin/python make_posters.py   # -> posters/*.svg and .png (artwork set in the font)
    .venv/bin/python make_explorer.py  # -> docs/index.html (the public page to try the font)

Set up once with `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Files

- `puri_v5*.svg` – the Inkscape drawing; the build only reads it.
- `glyph_sources.json` – which SVG shape ids make up each variant of each letter, and its baseline (mm).
  Only dark-filled shapes are used; the blue/cyan/orange helper rectangles are ignored.
- `selection.json` (optional) – `{"ბ": 1, "8": 1}`: zero-based index of the variant to use as the default.
  The remaining variants stay in the font as alternates (`salt`, `aalt`, `ss01`…).
  `"no_bite": ["ბ"]` keeps those letters whole before უ (see the bite below).
- `build_font.py` – unions the shapes, adds the constructed punctuation, writes the TTF.
  Spacing, scale and vertical metrics are the constants at the top.
- `spacing.py` – optical spacing. Measures the white space between every pair of letters row by row
  and sets the pair so that its average equals `GAP`, the distance between two flat-sided letters.
  The average weights narrow stretches far more than wide ones (`KERN_POWER`), so a small part that
  sticks out may come close while a long one stays almost `GAP` away, and open areas do not pull
  letters together. Half of each letter's own correction is in its side bearings, the rest is pair
  kerning (`kern` feature). Tune it with the constants at the top of `build_font.py`:
  `GAP`, `SPACE`, `KERN_POWER` (higher = the closest stretch alone decides), `KERN_STRENGTH` 0..1 =
  how much to even out, `KERN_MIN_CLEAR` = closest two letters may come.
- The bite (`calt` feature) – on the sign the spiral of უ reaches into the letter before it, and that
  letter is cut away around the spiral. `make_bites` in `build_font.py` spaces each letter against უ as
  if the spiral were not there, cuts whatever the spiral then overlaps out of the letter (leaving a
  `BITE_CLEAR` white line) and stores the result as `<glyph>.bite`. `calt` swaps it in before უ. The
  overlap is part of the bitten glyph's advance width, so the pair fits even where kerning is off.
  Letters that are open at the top right get no bite glyph. `BITE_BODY_CLEAR` = distance of უ's hook
  from the bitten letter. Letters in `BITE_LOWER` (ც) are not cut: the head of the stroke under the
  spiral (the curl) is moved down and its stem shortened (`lowered`).
- `ADJUST` and `DERIVED` in `build_font.py` – corrections to drawn letters (ა: inner gap evened out)
  and extra versions made from drawn ones (the cut 9s; რ, უ, ქ and ჟ with their curls redrawn as even spirals by `round_curl`).
- Grid – everything in `build_font.py` is measured on a 1000-unit em, but the font file is written
  on a grid `FINE` = 4 times finer (4000 units per em), so that rounding to whole units does not bend
  the small curls. `make_proof.py` and `make_posters.py` read the file's grid from the font.
- `make_explorer.py` and `explorer_template.html` – the public page in `docs/`. It draws the text
  itself from the outlines, kerning and bite data in `dist/review_data.json`, the same way as the
  review page (`make_review.py`, used while choosing the letter versions).
- `make_posters.py` – a specimen sheet and four pieces of vector artwork set in the font: the sign
  redrawn, a red and a white wine label and a Rustaveli page. The lettering is written as outlines, so the SVGs need no font installed, and
  every part is a named group for editing in Inkscape. The ornaments (sun, wheat ear, garland, boss)
  are functions at the top and are shared by all of them.
