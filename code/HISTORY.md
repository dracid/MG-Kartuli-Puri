# MG Kartuli Puri – project history

The font was called "MG Puri" until round 9.

What was done, how, why, and how it looked. Newest entries are at the bottom.
Pictures are in `history/`. How the font is built, and what each file is, is in [README.md](README.md)
in this folder.

File paths in the entries are as they were at the time. Since round 11 the scripts, the drawing and
this journal are in `code/`, the font is in `fonts/`, and `dist/` (now `code/dist/`) holds only
working output.

Giorgi Maghlakelidze drew the letters. The font was built from his drawing in December 2026 together
with Claude, an AI assistant, which wrote the scripts and kept this journal: "I" below is Claude, and
the quotes are Giorgi's remarks along the way.

The starting point: an Inkscape drawing from January 2024 (`puri_v5…svg`) with about 300 unlabeled
shapes, traced and extended from an old bakery sign, "ქართული პური".

![the sign](history/00_sign_inspiration.png)

The photograph of the sign is not Giorgi's and its author is not known to him. If it is yours and
you would like it credited or removed, please open an issue in the repository.

---

## 1. From the drawing to a first font (7–8 Dec 2026)

**Goal.** A .ttf for Georgian Unicode with digits and basic punctuation, decorative.

**What.**
- Read the SVG with `svgelements`, kept only the dark shapes (blue/cyan/orange/green rectangles are
  drawing helpers) and grouped them into 77 clusters.
- Matched clusters to letters by their position in the alphabet row (ა ბ გ … ჰ) and the digit row
  (drawn right to left: 0 9 8 … 1). Rows 2 and 3 of the drawing and the traced sign word became
  alternates. The mapping is `glyph_sources.json`.
- `build_font.py` unions the pieces of each glyph (skia-pathops), converts to TrueType curves and
  writes the font. Mkhedruli U+10D0–10F0 and Mtavruli U+1C90–1CB0 point to the same glyphs.
  Non-default versions stay in the font as stylistic alternates (`salt`, `aalt`, `ss01`…).
- Measured the drawing's own grid from the digits: stroke 3.9755 mm, thin gap 1.0361 mm, bar
  3.5166 mm, letter height 35.12 mm, slant of 2 and 7. Scale is 20 units per mm, so the letter height
  is 702 units in a 1000-unit em.
- Built 18 punctuation marks from that grid, because the drawing has none.
- Made a review page (`make_review.py`, published as an artifact) to compare versions of each letter,
  flag wrong ones and copy the picks as text.

**Problems found and fixed.**
- Shapes that were flipped in Inkscape (rectangles with a leftover mirror transform) landed thousands
  of units away, so კ, ფ, 3, two ვ versions and three ც versions lost a piece. Fixed by applying the
  shape's own transform. Giorgi spotted the ვ ones ("2. bar" and "4. notch" had elements missing).
  All 85 outlines were then compared pixel by pixel with the SVG.
- Hairline seams between pieces drawn a fraction apart: coordinates within 1.3 units are now snapped
  together before the union.
- I had filed the spiral-topped shape next to ბ as a ბ alternate and invented a გ. Giorgi: "გ is not
  missing, it's right next to ბ". Corrected.

## 2. The digit 9 (8 Dec)

Giorgi: "9 needs stylizing like other digits, (maybe) a diagonal cut?"
Measured the cut through 0 and 6 (30°, 0.744 mm thick) and offered three new 9s: the 6 turned upside
down, the drawn 9 cut through the bowl, and cut level with 0 and 6. **Picked: cut through the bowl.**

## 3. Picks and first kerning (8 Dec)

**Picks:** უ = sign-word version (with the spiral reaching left), ფ = alt A, 9 = cut through the bowl,
letter gap 68. Everything else = first version. Stored in `selection.json`.

**Kerning, version 1.** Giorgi: letter spacing should look "more or less uniform (some of these are
really jarring and killing the vibe)". With plain box spacing a flag or hook that sticks out pushed
the whole letter away. `spacing.py` reduces every glyph to a left and a right profile (where the ink
starts and ends at each height) and tightens each pair until the *average* white space equals the gap
between two flat letters, limited by a minimum distance between the shapes. Half of each letter's own
correction goes into its side bearings, the rest into pair kerning.

Giorgi: "some pairs still too open". Three presets for the minimum distance, 44 / 30 / 20 units:

![presets](history/03_spacing_presets_44_30_20.png)

**Picked: preset 2 (30).**

## 4. The bite before უ (8 Dec)

On the sign, უ's spiral reaches into თ and თ is cut away around it. Giorgi asked whether swapping
letter versions next to უ works in a TTF. It does: OpenType contextual alternates (`calt`).

**How.** For every letter, the pair is spaced as if the spiral were not there (უ's hook stays 52
units from the letter, as on the sign). Whatever the spiral then overlaps is cut out of the letter,
leaving a 21-unit white line (the grid's thin gap), and saved as `<glyph>.bite`. `calt` swaps it in
before უ. The overlap is part of the bitten glyph's advance width, so it also fits where kerning is
off. ა, პ, ს, ხ, ჰ are open at the top right and need no cut. The generated თ matches the one drawn on
the sign.

![all bitten pairs](history/05_bite_pairs.png)

## 5. Three issues after testing (8 Dec)

Giorgi tested "თუთიყუში ტუვუსუნუ" and "ცივი ცუდი".

**5.1 Spacing still uneven.** "Between თ and ი is huge, and ი and ყ is narrow." His direction: take
pairs with slightly protruding parts (ცი, ვი, უდ) as the reference and normalize the others to them.
Measured: reference pairs had stems 59–76 apart with a small part at 30–38; flat pairs sat at a rigid
68; ყ's long upper edge was pulled to 30 from ი. The plain average was the cause: it lets a long
edge come as close as a small tip. **Change:** the average is now a power mean with exponent −3, so
narrow stretches count far more than wide ones and count more the longer they are, and the flat gap
went from 68 to 60. Result: თი 60, იყ 52, ცი and ვი unchanged, feet and arms (ნი, ლი, კა) 43–48.
Constants: `GAP = 60`, `KERN_POWER = 3`, `KERN_MIN_CLEAR = 30`.

Red = before, black = after:

![spacing before and after](history/06_spacing_68_vs_60_weighted.png)

**5.2 ნ lost its cutout before უ.** My cleanup of crumbs left by the cut could not tell a small hole
from a small fragment (skia reports unsigned areas). Now uses the winding direction. მ and ბ had the
same problem.

**5.3 ც lost its curl before უ.** The round cut removed the curl on top of the right part. Giorgi:
"take ც's right part and lower (shorten) it". **Change:** for ც the curl is kept as drawn and moved
down until it clears the spiral, and the stem under it is shortened (`lowered` in `build_font.py`).
On the default ც the stem is shorter than the drop, so the curl ends up sitting on the diagonal flag.
Red = the letter alone, black = before უ:

![ც before უ](history/07_tsi_curl_lowered.png)

## 6. ა's inner gap and რ's curl (8 Dec)

Giorgi: "almost perfect!" Two more:

**6.1 ა.** The curved top part sat 10 units from the stem while the hook at the bottom sits 22 (the
thin gap that is common to almost all letters). **Change:** the top part is trimmed so both gaps are
22 (`even_inner_gap`, applied to every drawn ა).

**6.2 რ's curl.** Giorgi drew it by hand and noticed it is not that round. Measured: the white
channel inside it wanders between 4 and 19 units wide, and the outer edge has flat stretches.
**Offered as a new version, not a replacement:** the outer edge is refitted as a regular spiral
(radius = ball + k · angle^1.6 around a fitted centre, within 2.3 units of the drawing on average)
and the white channel is given one even width (16 units, the drawn median), closing to a point at the
tip. It is 6 units taller and 6 narrower than the drawn curl. `round_curl` in `build_font.py`.

Left: ა before (red) and after. Right: რ as drawn (red), the even spiral (black), both overlaid:

![ა gap and რ curl](history/08_a_gap_r_curl.png)

**Picked: the even spiral** ("Yes, use it"). `selection.json` now has `"რ": 4`; the hand-drawn რ
stays in the font as the first stylistic alternate.

State of the font before that pick:

![proof](history/09_proof_2026-12-08.png)

And with the even-spiral რ as the default:

![proof with the even-spiral რ](history/10_proof_even_spiral_ra.png)

Plain box spacing (red) against the font's spacing (black):

![box spacing against font spacing](history/09_box_spacing_vs_font_2026-12-08.png)

Asked whether to even out the other hand-drawn curls too: **"Leave them."** They stay as drawn.

## 7. Artwork set in the font (10 Dec)

Giorgi: "This version is decent." Next request: re-create the original sign as 2D vector art
("notice the suns, the wheat") and suggest two or three versions, one recreating the original and
others showing what the font can do, with references to Georgian life or literature.

**How.** `make_posters.py` shapes the text with HarfBuzz from the built font (so kerning and the bite
before უ are in) and writes it as outlines. The sign's ornaments were studied from enlarged crops of
the photo and redrawn as small functions: the whirl-petal sun on top of each pillar, the wheat ear
with its fluted awns, the leaf garland around a central knot, the ring bosses, the grooved mouldings
and the corner scrolls. All three pieces reuse them. Every part is a named group in the SVG.

**1. The sign redrawn.** Same layout and proportions as the photo: pillars with sun, ear and boss,
garland on top, fan of leaves at the bottom, tile joints in the panel. Flat clay tones; a darker copy
under the cream letters stands in for the relief.

![the sign redrawn](history/11_poster_sign_recreated.png)

**2. Georgian life: a wine label.** საფერავი, ქვევრის ღვინო, კახეთი – 2026, with a qvevri and grapes.
Shows the font at four sizes, with digits, a dash, a slash and a decimal point.

![wine label](history/11_poster_wine_label.png)

**3. Literature: Rustaveli.** ვეფხისტყაოსანი with a red initial as in manuscripts, and the line
„რასაცა გასცემ, შენია; რას არა, დაკარგულია“. Shows a long word, running text with quotes, comma and
semicolon, and the bite in "დაკარგულია". Punctuation of the line differs between editions.

![Rustaveli page](history/11_poster_rustaveli.png)

## 8. Curls of უ and ქ, a white wine label, a cleaner sign (10 Dec)

Giorgi on the three pieces: "These are all incredible!" Four requests.

**8.1 უ's curl.** Seen large on the sign, the curl of უ is askew ("you were right to suggest. I can
now easily see it's askew"). Measured on the picked უ: the white channel is 10 to 15 units wide and
the outer edge keeps the same radius for a quarter turn and then drops quickly. **Change:**
`round_curl`, written for რ, now finds the curl in any outline (the longest run of curves, whichever
way round it was drawn) and searches the centre in all directions. The new უ follows the drawing
within 2.3 units on average, has a 13-unit channel, and its black band thickens steadily from 14
units at the tip to 35 at the stroke. It is 5 units narrower and 3 taller. რ comes out the same as
before (0.06 % of its area differs).

**8.2 ქ's curl** ("Same for ქ if needed"). It was needed: channel 7 to 16 units wide. Same
treatment: channel 14, band 13 to 38. One thing is lost: the drawn ქ ended its channel in a small
hook inside the ball; the even spiral ends in a plain point, like რ and უ.

As drawn, even spiral, both overlaid (red = drawn only, blue = new only):

![უ and ქ curls](history/12_u_q_curls_drawn_even_overlay.png)

Both are new versions and the defaults (`selection.json`: `"უ": 2, "ქ": 2`); the drawn ones stay in
the font as stylistic alternates. The letters bitten by უ were rebuilt around the new spiral and
checked on a contact sheet of all pairs.

![proof with even უ and ქ](history/12_proof_even_u_q.png)

**8.3 A white wine label:** ვისმინო, ტვიში. Sister of the red label on a light
ground: the sign's sun and garland, a bunch of white grapes on the vine, leaves built as fans of the
sign's own leaf shape, tendrils. The lines "ლეჩხუმი – 2026" and "თეთრი ნახევრადტკბილი / 0.75 ლ" were
written from general knowledge of Tvishi, not from a bottle; Giorgi confirmed both ("Yes, both right").

![ვისმინო label](history/13_poster_vismino_label.png)

**8.4 The sign.** The vertical lines behind "ქართული პური" (the tile joints of the panel) are removed.
All four pieces were regenerated, so they carry the new უ and ქ.

![the sign without joints](history/13_poster_sign_no_joints.png)

## 9. ჟ, a finer grid, a new name: version 0.200 (11 Dec)

**9.1 ჟ's curl** ("please check ჟ"). It was the most uneven of all: the white channel ran from 7 to
19 units. Same treatment as რ, უ and ქ: channel 13, black band growing from 21 to 40 units. New
default (`selection.json`: `"ჟ": 3`); the drawn one and its two alternates stay in the font. Also
removed: a 1-unit dent at the top of ჟ's arm, where two drawn shapes did not quite meet
(`without_nicks`).

**9.2 A gentler tip for all four curls.** Enlarged, the white channel of the redrawn curls ended in
a small beak, because it closed over only 80 degrees. It now thins out over 150 (`CURL_TAPER`). This
also changes the tips of რ, უ and ქ slightly; nobody asked for that, it was done for consistency and
is one number to turn back.

**9.3 A finer grid.** Checking ჟ in the built font, enlarged, showed all the curls slightly lumpy,
although the outlines they are made from are smooth. Cause: a TrueType font stores whole-number
coordinates, and on a 1000-unit em the rounding bends a small curl a little at every joint of its
curves (this was the open point about the 1000-unit grid). **Change:** the font file is now written
on a grid four times finer, 4000 units per em (`FINE = 4`). Everything in `build_font.py` is still
measured on the 1000 grid; only the file is finer. Sizes, spacing and kerning are unchanged.

Top: ჟ as drawn, even spiral, both overlaid. Bottom: the same curl as it lands in the font file on
the 1000 grid (left) and on the 4000 grid (right):

![ჟ and the grid](history/14_zh_curl_and_grid_1000_vs_4000.png)

**9.4 The name.** Giorgi: "Perhaps shall we name it MG Kartuli Puri?" Done: family name
"MG Kartuli Puri", file `dist/MGKartuliPuri-Regular.ttf`, version 0.200. The old
`MGPuri-Regular.ttf` was removed from `dist/`. Earlier rounds in this file still say "MG Puri".

**9.5 Ready to install.** Giorgi will try it in Inkscape. Checked here without Inkscape (it is not
installed on this machine): fontconfig reads the family, style and Georgian coverage; FreeType and
HarfBuzz together (the engines Inkscape uses) render it with kerning and the bite. Underline
position and thickness were missing and are set now.

![rendered with FreeType and HarfBuzz](history/14_freetype_harfbuzz_render.png)

![proof of version 0.200](history/14_proof_v0200.png)

## 10. Publishing: version 1.000 (11 Dec)

Giorgi installed 0.200 and tried it in a design application: "Looks beautiful! I think it's time to
publish." Decisions, all his:

- **Where:** a public GitHub repository, <https://github.com/dracid/MG-Kartuli-Puri>, with everything in it: the font, the drawing, the scripts,
  the artwork and this journal.
- **License:** first a personal-use license written for the project; after talking it through,
  Giorgi chose the standard **CC BY-NC-ND 4.0** instead ("free for personal and educational use, but
  allow people who ask permission to use for commercial purposes"). `LICENSE.md` names that license
  and adds three permissions of his own: what people make with the font is theirs and needs no
  credit; educational use is welcome even where fees are charged; commercial licenses are granted
  on request. The font carries the copyright, author and license lines in its name table.
  The build scripts and page templates are under the MIT License instead (`LICENSE-MIT.txt`), since
  Creative Commons advises against its licenses for code.
- **The sign photo** is included although it is not his, with a notice that it will be credited or
  removed if its author asks.
- **Credit:** his full name.

Added for the release: a specimen sheet (`posters/00_specimen.svg`), a README for visitors,
`requirements.txt`. The font is otherwise the same as 0.200.

**A page to explore the font.** Giorgi asked for "an active HTML file, with the previews available,
just the same as your interactive glyph viewer ... for people to be able to explore". `docs/index.html`
is the review page turned around for visitors: type a text, change size, spacing and colours, switch
kerning and the bite on and off, press a drawn version of a letter to use it (with the OpenType
feature that selects it in an application), see all pairs with a bite and every glyph, download the
font. It is one self-contained file and loads nothing from the web. `docs/` is the folder GitHub
Pages serves.

**README.** By his direction it opens with the photo of the sign, the redrawn sign below it, then
the specimen sheet and the other artwork.

![specimen](history/15_specimen.png)

---

**Online.** Pushed to GitHub on 11 December 2026. Giorgi switched on GitHub Pages for the `docs/`
folder, and the explorer page is live at <https://dracid.github.io/MG-Kartuli-Puri/>: checked there
that it sets text, lists the alternates and serves the font for download.

## 11. A tidier repository (11 Dec)

Giorgi: "please move all the EXTRA stuff to a /code/ directory, with all the detailed explanations.
README should have very basic information. Very detailed explanation should be elsewhere."

- The top of the repository now has only what a visitor needs: `README.md`, the two license files,
  `fonts/` (the font; it was in `dist/`), `posters/` and `docs/` (the explorer page).
- Everything else moved to `code/`: the drawing, the photo of the sign, the scripts and templates,
  `glyph_sources.json`, `selection.json`, `requirements.txt`, the working output (`code/dist/`),
  this journal and its pictures.
- The scripts are run inside `code/` and write the font to `../fonts/`, the explorer to `../docs/`
  and the artwork to `../posters/`.
- `README.md` is cut down to the pictures, the explorer link, the download, the license in three
  lines and a pointer to `code/`. The long explanation is now `code/README.md`: what the font
  contains, how to use the features in applications, and the way from drawing to font step by step.
- `fonts/` instead of `dist/` for the font was my choice of name, so that the folder says what is
  in it.

## 12. A picture for links to the page (11 Dec)

Giorgi: "Success! I will post this on my Facebook. Five years in the making!"

The explorer page had no preview picture, so a link to it would have appeared as a bare title.
`make_posters.py` now also writes `docs/preview.png` (1200 x 630: the redrawn sign with the alphabet
under it), and the page names it in its Open Graph tags together with a title and a description.

![preview picture](history/16_link_preview.png)

## 13. The front page in Georgian (11 Dec)

Giorgi: "Please make a Readme_en.md (our current readme), then translate main Readme.md page to
Georgian, let me check, and then push."

`README.md` is now in Georgian and `README_en.md` holds the English text; each links to the other
at the top. The detailed write-up in `code/`, the license and the explorer page stay in English,
and the Georgian page says so where it links to them.

## Open points

- Tried by Giorgi in a design application on 11 Dec ("looks beautiful"). Before that everything was
  checked in rendered proofs, with HarfBuzz and with FreeType.
- The blue cross inside the bowl of მ in the drawing: does it mark intended cuts? Helpers are ignored,
  so the bowl is solid with one small opening.
- The curls of რ, უ, ქ and ჟ are even spirals now. The other hand-drawn curls (გ, ც, ზ, ღ …) stay as
  drawn, by decision ("Leave them", round 6).
- The font has no % or · (middle dot); the wine label avoids them.
