# The Wheel of 24

An original UHD (3840 × 2160) poster of the mod-24 prime wheel. It was built from the mathematics alone, not traced from any existing poster.

| File | What it is |
|---|---|
| `wheel-of-24-uhd.png` | 3840 × 2160 render |
| `wheel-of-24.svg` | Vector master, fonts embedded, scales to any size |
| `generate.py` | Builds the SVG from the number theory (primes, factors and twins are all computed) |
| `render.js` | SVG → PNG via Chromium. `node render.js 2` renders 8K (7680 × 4320) |
| `wheel-of-24-uhd.psd` | Layered 3840 × 2160 file with 24 named layers (background, spokes, primes, each story step…). Opens in Pixelmator Pro; *File → Save* there makes the `.pxd` |
| `render_layers.js`, `build_psd.py` | Render each SVG group as a transparent layer, then stack them into the PSD |

Rebuild: `pip install fonttools pillow && python3 generate.py && node render.js`
Layered file: `node render_layers.js && python3 build_psd.py`

## The story it tells
1. Wind 1–144 onto 24 spokes (one lap = 24).
2. 2 and 3 rule out two thirds of all numbers: ½ + ⅓ − ⅙ = ⅔.
3. Every prime after 3 sits on one of 8 bright spokes: 1, 5, 7, 11, 13, 17, 19, 23.
4. Composites on those spokes are products of bright spokes. The 8 × 8 table is closed.
5. p² = 24k + 1 for every prime p > 3. 24 is the largest wheel where this holds.
6. Diminishing returns: each extra prime p keeps only (1 − 1/p) of what's left.

The script checks every claim with `assert` statements, so a wrong number can't make it into the poster.
