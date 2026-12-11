# How MG Kartuli Puri is made

This folder holds everything behind the font: the drawing, the scripts that turn the drawing into
a font file, the pages and artwork generated from it, and the history of the project.

The letters were drawn by hand in Inkscape. Nothing here draws letters; the scripts assemble,
space and package what was drawn. The one exception is a handful of curls that were redrawn as even
spirals, described under [Corrections](#corrections-to-the-drawn-letters).

- [What the font contains](#what-the-font-contains)
- [Using the features in an application](#using-the-features-in-an-application)
- [Rebuilding](#rebuilding)
- [From drawing to font, step by step](#from-drawing-to-font-step-by-step)
- [Files in this folder](#files-in-this-folder)
- [Numbers you can tune](#numbers-you-can-tune)
- [History](#history)
- [Licenses](#licenses)

## What the font contains

| | |
|---|---|
| Letters | The 33 letters of the modern Georgian alphabet (Mkhedruli, U+10D0–U+10F0). Mtavruli capitals (U+1C90–U+1CB0) are mapped to the same shapes. |
| Digits | 0–9 |
| Punctuation | `. , : ; ! ? - – — ( ) [ ] / ' " ‘ ’ ‚ “ ” „ …` and the word space |
| Alternates | 42 further drawn versions of 17 letters and digits |
| Bitten letters | 65 versions of letters with a cut for the spiral of უ |
| Kerning | 10,332 pairs |
| Not included | Latin letters, `%`, `·` and other symbols. Applications substitute another font for them. |

In total 171 glyphs for 103 code points, in one style (Regular), as a TrueType file.

OpenType features:

| Feature | What it does |
|---|---|
| `kern` | Evens out the space between each pair of letters. |
| `calt` | The bite: before უ, a letter is replaced by its version with a cut for the spiral. |
| `ss01` … `ss06` | Stylistic sets. `ss01` switches every letter that has a first alternate to it, `ss02` to the second, and so on. |
| `salt`, `aalt` | The same alternates, offered one letter at a time by applications that have a glyph palette. |

## Using the features in an application

Kerning and the bite are on by default almost everywhere. The alternates have to be asked for:

- **Inkscape:** Text and Font → Variants → Feature settings, for example `ss01`.
- **CSS:** `font-feature-settings: "ss01";`
- **Adobe applications, Affinity:** the Stylistic Sets menu, or the Glyphs panel to pick one letter.
- **LibreOffice:** add the feature to the font name, for example `MG Kartuli Puri:ss01`.

The [font explorer](https://dracid.github.io/MG-Kartuli-Puri/) shows each alternate with the set
that selects it.

A stylistic set changes every letter that has that alternate. To change a single letter, apply the
set to that letter only.

## Rebuilding

Python 3 is needed. Run everything in this folder (`code/`).

Set up once:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt

Then:

    .venv/bin/python build_font.py     # -> ../fonts/MGKartuliPuri-Regular.ttf, dist/review_data.json
    .venv/bin/python make_explorer.py  # -> ../docs/index.html (the public page to try the font)
    .venv/bin/python make_posters.py   # -> ../posters/*.svg and .png (specimen and artwork), ../docs/preview.png
    .venv/bin/python make_proof.py     # -> dist/proof.png, dist/spacing_compare.png
    .venv/bin/python make_review.py    # -> dist/review/index.html (page for choosing letter versions)

`build_font.py` comes first; the others read what it writes.

Where things go:

| Folder | Contents |
|---|---|
| `../fonts/` | The finished font. |
| `../docs/` | The explorer page, a copy of the font, and `preview.png`, the picture social media show for a link to the page. GitHub Pages serves this folder. |
| `../posters/` | The specimen sheet and the artwork. |
| `dist/` | Working output: outline data for the pages, proofs, the review page. |

## From drawing to font, step by step

### 1. The drawing

`puri_v5.svg.2024_01_09_22_36_32.0.svg` is the Inkscape drawing. The build only reads it. Each
letter is made of several dark shapes (strokes, bars, curls); many letters were drawn in more than
one version. Coloured helper rectangles in the drawing (blue, cyan, orange) are guides and are
ignored.

`glyph_sources.json` lists, for every version of every letter, the ids of the shapes that make it
up and the height of its baseline in the drawing (in mm).

### 2. Scale and grid

The drawing is in millimetres. One millimetre becomes 20 font units, so the letter height of
35.12 mm becomes 702 units on a 1000-unit em. The letters stand on a strict grid, measured from the
drawing: stroke width 3.98 mm, thin gap 1.04 mm, bar thickness 3.52 mm. Coordinates that are almost
equal in the drawing are snapped to the same value, so stems and bars come out with identical
widths.

### 3. One outline per letter

The shapes of a letter are joined into a single outline with a boolean union (skia-pathops), which
removes overlaps between strokes.

### 4. Corrections to the drawn letters

Two tables in `build_font.py` change drawn letters:

- `ADJUST` corrects a letter in place. ა has its inner gap evened out; ჟ has a tiny dent between two
  strokes removed.
- `DERIVED` adds new versions made from drawn ones:
  - **Even spirals.** The curls of რ, უ, ქ and ჟ were slightly lopsided when measured. `round_curl`
    fits a spiral to the drawn curl: the outer edge follows radius = ball + k·angle^p around a
    fitted centre, the inner edge is the same curve one turn further in, which keeps the white
    channel at a constant width, and the channel thins to its tip over the last 150°
    (`CURL_TAPER`). The redrawn version is the default; the drawn one stays as an alternate. Other
    curls (გ, ც, ზ, ღ and so on) are as drawn.
  - **Cut 9s.** Versions of 9 with a diagonal cut.

Punctuation is not in the drawing. It is constructed in `build_font.py` from the same grid: the
same stroke width, bar thickness and the slant of the diagonal in 2 and 7.

### 5. Which version is the default

By default the first version listed for a letter is used. `selection.json` overrides that with the
zero-based index of the version to use:

    {"უ": 2, "ფ": 1, "9": 2, "რ": 4, "ქ": 2, "ჟ": 3}

The other versions stay in the font as alternates. `"no_bite": ["ბ"]` in the same file would keep
those letters whole before უ.

### 6. Spacing and kerning

`spacing.py` sets the space between letters by measuring white space instead of bounding boxes.

Every glyph is reduced to two profiles: how far its ink is from the left and from the right edge of
its box, row by row (rows are 2 units high). For a pair of glyphs the white space between them is
then known in every row. The pair is set so that the average white space equals `GAP` (60 units),
the distance between two flat-sided letters such as ი ი.

The average is a power mean with a negative exponent (`KERN_POWER` = 3), so narrow stretches count
far more than wide ones:

- two flat sides end up exactly `GAP` apart;
- a small part that sticks out may come close, while the stems behind it stay near `GAP`;
- a long part that sticks out stays almost `GAP` away;
- a wide open area adds next to nothing and cannot pull letters together.

Two letters never come closer than `KERN_MIN_CLEAR` (30 units) anywhere.

Half of the correction that depends on one letter alone goes into its side bearings, so the font
still looks reasonable where kerning is ignored. The rest becomes pair kerning in the `kern`
feature.

### 7. The bite before უ

On the sign, the spiral of უ reaches to the left over the letter before it, and that letter is cut
away around the spiral. `make_bites` does this for every letter:

1. The letter is spaced against უ as if the spiral were not there. The hook of უ stays
   `BITE_BODY_CLEAR` (52 units, as on the sign) from the letter.
2. Whatever the spiral then overlaps is cut out of the letter, leaving a white line of `BITE_CLEAR`
   (21 units, the thin gap of the grid) around the spiral.
3. The result is stored as a separate glyph, `<name>.bite`. The overlap is part of that glyph's
   width, so the pair fits even where kerning is off.
4. The `calt` feature swaps the bitten glyph in before უ.

Letters that are open at the top right (ა, ს and others) need no cut and get no bitten glyph. ც is
not cut either (`BITE_LOWER`): the head of its stroke under the spiral is moved down and its stem
shortened. The bite applies only when the chosen version of უ has the overhanging spiral.

### 8. Writing the font file

Everything above is measured on a 1000-unit em. The font file is written on a grid four times finer
(`FINE` = 4, so 4000 units per em). Font coordinates are whole numbers, and on the 1000 grid the
rounding visibly bent the small curls where their curve segments join. Larger values were avoided
because some applications have trouble above about 5000 units per em.

The outlines are converted from cubic to quadratic curves for TrueType (maximum error 1 unit on
the fine grid, a quarter of a design unit). fontTools then writes the tables: outlines, metrics,
the character map, the features above, and the names (family, version, author, copyright, license
and its address, project address).

Vertical metrics: ascent 850, descent −150 (on the 1000 grid). Word space: 180.

### 9. Pages

`build_font.py` also writes `dist/review_data.json`: the outline of every version of every glyph,
the side bearings, all kerning pairs and the bitten glyphs. Two pages are generated from it. Both
draw text themselves as SVG in the browser, applying side bearings, kerning and the bite the same
way the font does, so they work without the font installed and load nothing from the web.

- `make_explorer.py` + `explorer_template.html` → `../docs/index.html`, the public page.
- `make_review.py` + `review_template.html` → `dist/review/index.html`, the working page that was
  used to compare versions of letters and choose the defaults. It carries notes on every version
  and remembers picks in the browser.

### 10. Proofs and artwork

`make_proof.py` and `make_posters.py` read the finished font file and shape text with HarfBuzz,
the engine most applications use, so kerning and the bite appear exactly as they would in an
application.

- `make_proof.py` → `dist/proof.png` (test words) and `dist/spacing_compare.png`.
- `make_posters.py` → the specimen sheet and four pieces of artwork in `../posters/`: the sign
  redrawn, a red and a white wine label, and a page for Rustaveli. The lettering is written as
  outlines, so the SVGs open without the font installed, and every part is a named group for
  editing in Inkscape. The ornaments (sun, wheat ear, spray, spiral, vine fan, boss) are functions at the
  top of the script and are shared by all pieces.

## Files in this folder

| File | What it is |
|---|---|
| `puri_v5.svg.2024_01_09_22_36_32.0.svg` | The Inkscape drawing. Read only. |
| `inspiration_ქართული პური.png` | The photograph of the sign. Not the author's; see the license. |
| `glyph_sources.json` | Which shapes of the drawing make up each version of each letter. |
| `selection.json` | Which version of a letter is the default. |
| `build_font.py` | Builds the font and the outline data. |
| `spacing.py` | Optical spacing and kerning. |
| `make_explorer.py`, `explorer_template.html` | The public explorer page. |
| `make_review.py`, `review_template.html` | The working review page. |
| `make_proof.py` | Proof images. |
| `make_posters.py` | Specimen sheet and artwork. |
| `requirements.txt` | The Python packages, with the versions used. |
| `dist/` | Working output of the scripts. |
| `HISTORY.md`, `history/` | The project journal and its pictures. |

## Numbers you can tune

All of these are constants at the top of `build_font.py`, in units of the 1000 grid.

| Constant | Value | Meaning |
|---|---|---|
| `GAP` | 60 | White space between two flat-sided letters. |
| `SPACE` | 180 | Width of the word space. |
| `KERN_POWER` | 3 | How strongly narrow stretches of white outweigh wide ones. Higher: the closest stretch alone decides. |
| `KERN_MIN_CLEAR` | 30 | The closest two letters may come. |
| `KERN_STRENGTH` | 1.0 | 0 = spacing by bounding box only, 1 = fully evened out. |
| `BITE_CLEAR` | 21 | White line left around the spiral of უ. |
| `BITE_BODY_CLEAR` | 52 | Distance of the hook of უ from the bitten letter. |
| `BITE_MIN_AREA` | 400 | A cut smaller than this (square units) gets no separate glyph. |
| `CURL_TAPER` | 150 | Degrees over which the white channel of a redrawn curl thins to its tip. |
| `FINE` | 4 | How many times finer the font file's grid is than the design grid. |
| `ASCENT`, `DESCENT` | 850, −150 | Vertical metrics. |

## History

[HISTORY.md](HISTORY.md) is the journal of the project: what was done in each round, how and why,
with the decisions in the author's words and pictures of how things looked, in `history/`.

## Licenses

- The font, the drawing, the artwork and the texts: CC BY-NC-ND 4.0 with additional permissions,
  see [../LICENSE.md](../LICENSE.md).
- The scripts and page templates in this folder: MIT, see [../LICENSE-MIT.txt](../LICENSE-MIT.txt).
  That covers the code only. A font built with it from this drawing stays under CC BY-NC-ND 4.0.
- The photograph of the sign is not the author's and is not covered by either.
