#!/usr/bin/env python3
"""The Wheel of 24 — an original UHD poster of the mod-24 prime wheel.

Built from the mathematics alone (no tracing): numbers 1..144 wound onto a
spiral of 24 spokes, primes lit, composites on the bright spokes labelled with
their factors, divisor polygons and the 8-point prime star at the hub.

Output: wheel-of-24.svg (self-contained, fonts subset + embedded).
Render to PNG with render.js.
"""
import base64
import io
import math
from html import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import ImageFont

W, H = 3840, 2160
CX, CY = 1920, 1080
R0, LAP, N = 360, 80, 144          # spiral: n=1 at R0, +LAP per lap of 24

# ---- palette (accents validated: CVD dE 24, contrast >= 3:1 on navy) --------
BG, BG_EDGE = "#0B2A4A", "#061629"
AMBER, AMBER_HI = "#D08A2A", "#F2B65A"     # mark fill / thin-line glow
BLUE = "#4597DD"
INK, INK2, INK3 = "#EAF4FF", "#A9C7E6", "#6F93B8"
LINE = "#8CC8FF"

FONTS = {
    "display": "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
    "sans": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "sans-md": "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
    "sans-sb": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
    "mono-b": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf",
}
_pil = {}
used_chars = {k: set() for k in FONTS}


def measure(text, face, size):
    key = (face, size)
    if key not in _pil:
        _pil[key] = ImageFont.truetype(FONTS[face], size)
    return _pil[key].getlength(text)


def wrap(text, face, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if measure(trial, face, size) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


out = []
LAYERS = []          # named groups -> separate layers in the PSD
_open = [False]


def layer(name):
    """Close the current <g> layer (if any) and open a new named one."""
    if _open[0]:
        out.append("</g>")
        _open[0] = False
    if name:
        LAYERS.append(name)
        out.append(f'<g id="layer-{len(LAYERS):02d}" data-name="{escape(name)}">')
        _open[0] = True



def T(x, y, s, face="sans", size=28, fill=INK, anchor="start", extra=""):
    used_chars[face].update(s)
    out.append(
        f'<text x="{x:.1f}" y="{y:.1f}" class="f-{face}" font-size="{size}" '
        f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def para(x, y, text, face, size, width, fill, lh):
    for line in wrap(text, face, size, width):
        T(x, y, line, face, size, fill)
        y += lh
    return y


def pol(r, a_deg):
    a = math.radians(a_deg)
    return CX + r * math.sin(a), CY - r * math.cos(a)


def radius(n):
    return R0 + LAP * (n - 1) / 24


def angle(n):
    return (n % 24) * 15


# ---- number theory -----------------------------------------------------------
sieve = [True] * (N + 1)
sieve[0] = sieve[1] = False
for i in range(2, int(N ** .5) + 1):
    if sieve[i]:
        for j in range(i * i, N + 1, i):
            sieve[j] = False
PRIMES = [n for n in range(N + 1) if sieve[n]]
BRIGHT = [1, 5, 7, 11, 13, 17, 19, 23]               # units mod 24
candidates = [n for n in range(1, N + 1) if n % 24 in BRIGHT]
cand_primes = [n for n in candidates if sieve[n]]
cand_comps = [n for n in candidates if n > 1 and not sieve[n]]
assert len(candidates) == 48 and len(PRIMES) == 34
assert len(cand_primes) == 32 and len(cand_comps) == 15
assert all(p * p % 24 == 1 for p in PRIMES if p > 3)
assert all(a * b % 24 in BRIGHT for a in BRIGHT for b in BRIGHT)
TWINS = [p for p in PRIMES if p > 3 and p + 2 <= N and sieve[p + 2]]
assert all((p + 1) % 6 == 0 for p in TWINS)

FACTOR = {}
for n in cand_comps:
    f = next(d for d in range(5, n) if n % d == 0)
    FACTOR[n] = f"{f}×{n // f}"


def kind(n):
    if sieve[n]:
        return "prime"
    if n == 1:
        return "unit"
    if n % 24 in BRIGHT:
        return "hidden"
    return "out"


# ---- background, grid, frame -------------------------------------------------
out.append(f'''<defs>
<radialGradient id="bg" cx="50%" cy="50%" r="75%">
  <stop offset="0" stop-color="#103A63"/><stop offset=".55" stop-color="{BG}"/>
  <stop offset="1" stop-color="{BG_EDGE}"/></radialGradient>
<pattern id="gMinor" width="40" height="40" patternUnits="userSpaceOnUse">
  <path d="M40 0H0V40" fill="none" stroke="{LINE}" stroke-opacity=".05" stroke-width="1"/></pattern>
<pattern id="gMajor" width="200" height="200" patternUnits="userSpaceOnUse">
  <path d="M200 0H0V200" fill="none" stroke="{LINE}" stroke-opacity=".09" stroke-width="1.2"/></pattern>
<radialGradient id="hubGlow" cx="50%" cy="50%" r="50%">
  <stop offset="0" stop-color="{BLUE}" stop-opacity=".22"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>''')
layer("Background")
out.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
layer("Blueprint grid")
out.append(f'<rect width="{W}" height="{H}" fill="url(#gMinor)"/><rect width="{W}" height="{H}" fill="url(#gMajor)"/>')

# frame with ruler ticks
layer("Frame & ruler ticks")
out.append(f'<rect x="40" y="40" width="{W-80}" height="{H-80}" fill="none" stroke="{LINE}" stroke-opacity=".45" stroke-width="2"/>')
out.append(f'<rect x="54" y="54" width="{W-108}" height="{H-108}" fill="none" stroke="{LINE}" stroke-opacity=".25" stroke-width="1"/>')
ticks = []
for x in range(80, W - 40, 40):
    L = 10 if x % 200 == 0 else 5
    ticks += [f"M{x} 40v{L}", f"M{x} {H-40}v-{L}"]
for y in range(80, H - 40, 40):
    L = 10 if y % 200 == 0 else 5
    ticks += [f"M40 {y}h{L}", f"M{W-40} {y}h-{L}"]
out.append(f'<path d="{" ".join(ticks)}" stroke="{LINE}" stroke-opacity=".4" stroke-width="1.2"/>')

# ---- the wheel ---------------------------------------------------------------
layer("Wheel rings & degree ticks")
out.append(f'<circle cx="{CX}" cy="{CY}" r="330" fill="url(#hubGlow)"/>')
for r, w, o in [(950, 1, .35), (940, 2, .55), (868, 1.2, .5), (300, 1.4, .45)]:
    out.append(f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="none" stroke="{LINE}" stroke-width="{w}" stroke-opacity="{o}"/>')

# degree ticks
tk = []
for i in range(144):
    a = i * 2.5
    if i % 6 == 0:
        continue
    L = 10 if i % 2 == 0 else 5
    x1, y1 = pol(868, a)
    x2, y2 = pol(868 + L, a)
    tk.append(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}")
out.append(f'<path d="{" ".join(tk)}" stroke="{LINE}" stroke-opacity=".45" stroke-width="1.2"/>')

# spokes
layer("Spokes")
for k in range(24):
    a = k * 15
    x1, y1 = pol(310, a)
    x2, y2 = pol(884, a)
    if k in BRIGHT:
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{AMBER_HI}" stroke-opacity=".55" stroke-width="2.2"/>')
    else:
        out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE}" stroke-opacity=".16" stroke-width="1.4"/>')

# spoke labels
layer("Spoke labels")
for k in range(24):
    lab = 24 if k == 0 else k
    x, y = pol(908, k * 15)
    if k in BRIGHT:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="25" fill="{BG}" stroke="{AMBER_HI}" stroke-width="2"/>')
        T(x, y + 10, str(lab), "mono-b", 27, INK, "middle")
    else:
        T(x, y + 8, str(lab), "mono", 23, INK3, "middle")

# inner geometry: divisor polygons (composite structure) + 8-point prime star
RP = 288
layer("Hub - divisor polygons & prime star")
for d, o in [(2, .22), (3, .32), (4, .38), (6, .5), (8, .62)]:
    pts = " ".join("%.1f,%.1f" % pol(RP, k * 15) for k in range(0, 24, d))
    out.append(f'<polygon points="{pts}" fill="none" stroke="{LINE}" stroke-opacity="{o}" stroke-width="1.5"/>')
x1, y1 = pol(RP, 0)
x2, y2 = pol(RP, 180)
out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE}" stroke-opacity=".5" stroke-width="1.5"/>')
star = []
for i, a in enumerate(BRIGHT):
    for b in BRIGHT[i + 1:]:
        xa, ya = pol(RP, a * 15)
        xb, yb = pol(RP, b * 15)
        star.append(f"M{xa:.1f} {ya:.1f}L{xb:.1f} {yb:.1f}")
out.append(f'<path d="{" ".join(star)}" stroke="{AMBER_HI}" stroke-opacity=".42" stroke-width="1.6" fill="none"/>')
for k in range(24):
    x, y = pol(RP, k * 15)
    if k in BRIGHT:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{AMBER}" stroke="{BG}" stroke-width="2"/>')
    else:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{LINE}" fill-opacity=".6"/>')
out.append(f'<circle cx="{CX}" cy="{CY}" r="56" fill="{BG}" stroke="{LINE}" stroke-opacity=".6" stroke-width="1.6"/>')
T(CX, CY - 4, "24", "display", 40, INK, "middle")
T(CX, CY + 24, "SPOKES", "mono", 13, INK3, "middle", 'letter-spacing="2"')


# spiral (counting order) + twin-prime arcs
def spiral_path(t0, t1, step=0.08):
    pts, t = [], t0
    while t < t1:
        pts.append(pol(radius(t), (t % 24) * 15))
        t += step
    pts.append(pol(radius(t1), (t1 % 24) * 15))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


layer("Counting spiral")
out.append(f'<path d="{spiral_path(1, N)}" fill="none" stroke="{LINE}" stroke-opacity=".28" stroke-width="1.6"/>')
layer("Twin-prime arcs")
for p in TWINS:
    out.append(f'<path d="{spiral_path(p, p + 2)}" fill="none" stroke="{AMBER_HI}" stroke-opacity=".9" stroke-width="4" stroke-linecap="round"/>')

# number nodes
NODE_R = 23
layer(None)
main_out, buckets = out, {"out": [], "hidden": [], "prime": []}
for n in range(1, N + 1):
    x, y = pol(radius(n), angle(n))
    k = kind(n)
    out = buckets["hidden" if k == "unit" else k]
    s = str(n)
    fs = 22 if n < 100 else 19
    if k == "prime":
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{NODE_R}" fill="{AMBER}" stroke="{BG}" stroke-width="3"/>')
        T(x, y + fs * .36, s, "sans-sb", fs, "#1A1206", "middle")
    elif k in ("hidden", "unit"):
        dash = 'stroke-dasharray="5 4"' if k == "hidden" else ""
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{NODE_R}" fill="{BG}" stroke="{AMBER_HI}" stroke-width="2" {dash}/>')
        T(x, y + fs * .36, s, "sans-sb", fs, INK, "middle")
        if k == "hidden":
            lab = FACTOR[n]
            a = math.radians(angle(n))
            tx, ty = math.cos(a), math.sin(a)          # clockwise tangent
            w = measure(lab, "mono", 17)
            off = NODE_R + 8 + abs(tx) * w / 2 + abs(ty) * 7
            lx, ly = x + tx * off, y + ty * off
            T(lx, ly + 6, lab, "mono", 17, AMBER_HI, "middle")
    else:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="14" fill="{BG}" fill-opacity=".85"/>')
        T(x, y + 7, s, "sans", 19, INK3, "middle")

out = main_out
for _name, _key in [("Numbers - ruled out by 2 or 3", "out"),
                    ("Numbers - composites on bright spokes", "hidden"),
                    ("Numbers - primes", "prime")]:
    layer(_name)
    out.extend(buckets[_key])

# ---- left column: how the wheel is built --------------------------------------
LX, LW = 120, 780


def badge(x, y, n):
    out.append(f'<circle cx="{x+24}" cy="{y-12}" r="24" fill="none" stroke="{AMBER_HI}" stroke-width="2"/>')
    T(x + 24, y - 2, str(n), "mono-b", 26, INK, "middle")


def heading(x, y, text, width):
    return para(x + 70, y, text, "sans-sb", 36, width - 70, INK, 46)


layer("Title")
T(LX, 168, "NUMBER GEOMETRY · MODULO 24", "mono", 24, BLUE, extra='letter-spacing="5"')
T(LX, 280, "The Wheel of 24", "display", 104, INK)
y = para(LX, 346, "How two primes organise every other prime — and why the composites follow the same map.", "sans", 31, LW, INK2, 44)

# step 1
layer("Step 1 - wind the numbers")
y += 52
badge(LX, y, 1)
y = heading(LX, y, "Wind the numbers onto 24 spokes", LW)
y = para(LX + 70, y + 4, "Count clockwise around the spiral. One lap holds 24 numbers, so every number on a spoke shares the same remainder after dividing by 24.", "sans", 27, LW - 70, INK2, 39)
y += 30
chips = [1, 25, 49, 73, 97, 121]
gap = (LW - 70) / (len(chips) - 1)
cy0 = y + 26
for i, n in enumerate(chips):
    cx0 = LX + 70 + 6 + i * (gap - 3)
    k = kind(n)
    if k == "prime":
        out.append(f'<circle cx="{cx0:.1f}" cy="{cy0}" r="28" fill="{AMBER}" stroke="{BG}" stroke-width="3"/>')
        T(cx0, cy0 + 8, str(n), "sans-sb", 22, "#1A1206", "middle")
    else:
        dash = 'stroke-dasharray="5 4"' if k == "hidden" else ""
        out.append(f'<circle cx="{cx0:.1f}" cy="{cy0}" r="28" fill="{BG}" stroke="{AMBER_HI}" stroke-width="2" {dash}/>')
        T(cx0, cy0 + 8, str(n), "sans-sb", 22, INK, "middle")
    if i < len(chips) - 1:
        mx = cx0 + (gap - 3) / 2
        T(mx, cy0 - 8, "+24", "mono", 18, INK3, "middle")
        out.append(f'<path d="M{mx-26:.1f} {cy0+6}h48m-7 -5l7 5l-7 5" fill="none" stroke="{INK3}" stroke-width="1.6"/>')
y = cy0 + 66
T(LX + 70, y, "Spoke 1, read outward", "mono", 19, INK3)

# step 2
layer("Step 2 - two thirds ruled out")
y += 78
badge(LX, y, 2)
y = heading(LX, y, "2 and 3 sweep away two thirds", LW)
y = para(LX + 70, y + 4, "Half of all numbers are even; a third are multiples of 3. Strike both and 16 of the 24 spokes go dark.", "sans", 27, LW - 70, INK2, 39)
y += 26
cw, cg = 24, 3
sx = LX + 70 + 56
rows = [("÷2", lambda k: k % 2 == 0), ("÷3", lambda k: k % 3 == 0)]
for ri, (lab, f) in enumerate(rows):
    ry = y + ri * 30
    T(LX + 70, ry + 7, lab, "mono", 19, INK3)
    for k in range(1, 25):
        if f(k):
            out.append(f'<circle cx="{sx + (k-1)*(cw+cg) + cw/2:.1f}" cy="{ry:.1f}" r="5.5" fill="{BLUE}"/>')
ry = y + 2 * 30 - 4
for k in range(1, 25):
    x0 = sx + (k - 1) * (cw + cg)
    if k in BRIGHT:
        out.append(f'<rect x="{x0:.1f}" y="{ry}" width="{cw}" height="38" rx="4" fill="{AMBER}"/>')
        T(x0 + cw / 2, ry + 25, str(k), "sans-sb", 13, "#1A1206", "middle")
    else:
        out.append(f'<rect x="{x0:.1f}" y="{ry}" width="{cw}" height="38" rx="4" fill="none" stroke="{LINE}" stroke-opacity=".3"/>')
        T(x0 + cw / 2, ry + 25, str(k), "sans", 13, INK3, "middle")
y = ry + 100
T(LX + 70, y, "½ + ⅓ − ⅙ = ⅔", "sans-md", 52, INK)
T(LX + 70 + measure("½ + ⅓ − ⅙ = ⅔", "sans-md", 52) + 22, y - 4, "ruled out", "sans", 27, INK2)
y += 40
T(LX + 70, y, "−⅙: spokes 6, 12, 18, 24 were counted twice", "mono", 19, INK3)

# step 3
layer("Step 3 - bright spokes")
y += 80
badge(LX, y, 3)
y = heading(LX, y, "Every prime after 3 is on a bright spoke", LW)
y = para(LX + 70, y + 4, "1, 5, 7, 11, 13, 17, 19, 23 are the only remainders that share no factor with 24. A prime anywhere else would be divisible by 2 or 3.", "sans", 27, LW - 70, INK2, 39)
y += 50
stats = [("48", "numbers on bright spokes, 1 → 144"), ("32", "of them are prime"), ("15", "are composite")]
sw = (LW - 70) / 3
for i, (big, lab) in enumerate(stats):
    x0 = LX + 70 + i * sw
    T(x0, y + 30, big, "display", 72, AMBER_HI if i == 1 else INK)
    para(x0, y + 72, lab, "sans", 23, sw - 24, INK2, 31)

layer("Note - why 24")
# why 24: the bridge from "how it's built" to "what it reveals"
y += 190
bx0, bw = LX + 70, LW - 70
note = ("It is the largest wheel on which every prime past 3, squared, returns to spoke 1. "
        "Wheels of 2, 3, 4, 6, 8 and 12 share the trick, because they divide 24; no bigger wheel does.")
lines = wrap(note, "sans", 26, bw - 56)
bh_ = 70 + len(lines) * 37 + 22
out.append(f'<rect x="{bx0}" y="{y}" width="{bw}" height="{bh_}" rx="10" fill="{LINE}" fill-opacity=".05" stroke="{LINE}" stroke-opacity=".28" stroke-dasharray="6 6"/>')
T(bx0 + 28, y + 48, "WHY 24, AND NOT 6 OR 30?", "mono", 19, BLUE, extra='letter-spacing="3"')
para(bx0 + 28, y + 92, note, "sans", 26, bw - 56, INK2, 37)
LEFT_END = y + bh_

# ---- right column: what the wheel reveals ---------------------------------------
RX, RW = 2940, 780
y = 168
layer("Step 4 - multiplication table")
badge(RX, y, 4)
y = heading(RX, y, "Composites on bright spokes are built from bright spokes", RW)
y = para(RX + 70, y + 4, "25 = 5×5, 35 = 5×7, 91 = 7×13. Multiply any two bright spokes and you land on a bright spoke again — the table below never leaves the set.", "sans", 27, RW - 70, INK2, 39)
y += 24
c = 56
tx0 = RX + 70 + (RW - 70 - 9 * c) / 2
T(tx0 + c / 2, y + c / 2 + 9, "×", "mono-b", 26, INK3, "middle")
for i, a in enumerate(BRIGHT):
    T(tx0 + (i + 1.5) * c, y + c / 2 + 9, str(a), "mono-b", 24, AMBER_HI, "middle")
    T(tx0 + c / 2, y + (i + 1.5) * c + 9, str(a), "mono-b", 24, AMBER_HI, "middle")
    for j, b in enumerate(BRIGHT):
        v = a * b % 24
        x0, y0 = tx0 + (j + 1) * c, y + (i + 1) * c
        if i == j:
            out.append(f'<rect x="{x0+2}" y="{y0+2}" width="{c-4}" height="{c-4}" rx="4" fill="{AMBER}"/>')
            T(x0 + c / 2, y0 + c / 2 + 9, str(v), "mono-b", 24, "#1A1206", "middle")
        else:
            out.append(f'<rect x="{x0+2}" y="{y0+2}" width="{c-4}" height="{c-4}" rx="4" fill="{LINE}" fill-opacity=".05" stroke="{LINE}" stroke-opacity=".22"/>')
            T(x0 + c / 2, y0 + c / 2 + 9, str(v), "mono", 24, INK, "middle")
y += 9 * c + 30
T(RX + 70, y, "cell = a × b, remainder after ÷ 24", "mono", 19, INK3)

# step 5
layer("Step 5 - squares land on spoke 1")
y += 70
badge(RX, y, 5)
y = heading(RX, y, "Primes past 3, squared, land on spoke 1", RW)
y += 40
T(RX + 70, y, "p² = 24k + 1", "mono-b", 52, INK)
y += 52
ex = [(5, 1), (7, 2), (11, 5), (13, 7), (17, 12), (19, 15)]
for i, (p, k) in enumerate(ex):
    col, row = i % 2, i // 2
    T(RX + 70 + col * 360, y + row * 38, f"{p}² = {p*p} = 24×{k} + 1", "mono", 23, INK2)
y += 3 * 38 + 12
y = para(RX + 70, y, "p − 1 and p + 1 are neighbouring even numbers, so their product holds 8. One of p − 1, p, p + 1 is a multiple of 3. 8 × 3 = 24. That is the table's diagonal of 1s.", "sans", 27, RW - 70, INK2, 39)

# step 6: diminishing returns of wheel sieves
layer("Step 6 - diminishing returns")
y += 40
badge(RX, y, 6)
y = heading(RX, y, "The first two primes do most of the work", RW)
y = para(RX + 70, y + 4, "Share of all numbers a wheel rules out, by the primes it is built from:", "sans", 27, RW - 70, INK2, 39)
y += 16
ps = [2, 3, 5, 7, 11, 13]
keep, rows = 1.0, []
for i, p in enumerate(ps):
    keep *= (1 - 1 / p)
    rows.append(("·".join(map(str, ps[:i + 1])), 1 - keep))
lab_w, bar_w, bh, bg_ = 150, 470, 24, 14
bx = RX + 70 + lab_w
for gx in (0, .5, 1):
    xx = bx + gx * bar_w
    out.append(f'<line x1="{xx:.1f}" y1="{y-4}" x2="{xx:.1f}" y2="{y + len(rows)*(bh+bg_)}" stroke="{LINE}" stroke-opacity="{.35 if gx == 0 else .14}" stroke-width="1"/>')
xx = bx + (2 / 3) * bar_w
out.append(f'<line x1="{xx:.1f}" y1="{y-4}" x2="{xx:.1f}" y2="{y + len(rows)*(bh+bg_)}" stroke="{AMBER_HI}" stroke-opacity=".6" stroke-dasharray="4 5" stroke-width="1.4"/>')
for i, (lab, v) in enumerate(rows):
    yy = y + i * (bh + bg_)
    T(bx - 16, yy + bh - 5, lab, "mono", 19, INK2, "end")
    wv = v * bar_w
    fill = AMBER if lab == "2·3" else BLUE
    out.append(f'<path d="M{bx} {yy}h{wv-4:.1f}a4 4 0 0 1 4 4v{bh-8}a4 4 0 0 1 -4 4h-{wv-4:.1f}z" fill="{fill}"/>')
    T(bx + wv + 10, yy + bh - 5, f"{v*100:.1f}%", "mono", 19, INK, "start")
y += len(rows) * (bh + bg_) + 20
T(bx, y, "0", "mono", 16, INK3, "middle")
T(bx + bar_w / 2, y, "50%", "mono", 16, INK3, "middle")
T(bx + bar_w, y, "100%", "mono", 16, INK3, "middle")
y += 46
y = para(RX + 70, y, "Each new prime p only keeps (1 − 1/p) of what is left: +16.7, then +6.7, +3.8, +2.1 points. Two thirds is the big win; after that, returns diminish.", "sans", 27, RW - 70, INK2, 39)
RIGHT_END = y

# ---- callouts in the wheel's corners ---------------------------------------------
# top-right: spoke 1 collects squares
layer("Callout - spoke 1")
sx1, sy1 = pol(908, 15)
out.append(f'<path d="M{sx1+30:.1f} {sy1:.1f}H2412" stroke="{INK3}" stroke-width="1.4" fill="none"/>')
out.append(f'<circle cx="{sx1+30:.1f}" cy="{sy1:.1f}" r="3.5" fill="{INK3}"/>')
para(2424, sy1 + 9, "Spoke 1 collects the squares of primes: 25, 49, 121 here; 169, 289, 361 further out.", "sans", 25, 430, INK2, 35)

# top-left: twin primes
layer("Callout - twin primes")
T(1000, 168, "TWIN PRIMES", "mono", 19, AMBER_HI, extra='letter-spacing="3"')
para(1000, 206, "Amber arcs join primes two apart. They always straddle a multiple of 6.", "sans", 25, 380, INK2, 35)
t = 138.7
ax, ay = pol(radius(t), (t % 24) * 15)
out.append(f'<path d="M1190 320L{ax:.1f} {ay:.1f}" stroke="{INK3}" stroke-width="1.4" fill="none"/>')
out.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="5" fill="{AMBER_HI}" stroke="{BG}" stroke-width="2"/>')

# bottom-left: how to read the spiral
layer("Callout - reading the spiral")
T(1000, 1900, "READING THE SPIRAL", "mono", 19, BLUE, extra='letter-spacing="3"')
para(1000, 1938, "1, 2, 3 … clockwise from the top. Six laps of 24 reach 144.", "sans", 25, 400, INK2, 35)

# bottom-right: legend
layer("Legend")
lx, ly = 2470, 1838
T(lx, ly, "LEGEND", "mono", 19, INK3, extra='letter-spacing="3"')
items = [("prime", "prime"), ("hidden", "composite on a bright spoke"), ("out", "ruled out by 2 or 3")]
for i, (k, lab) in enumerate(items):
    yy = ly + 44 + i * 50
    xx = lx + 22
    if k == "prime":
        out.append(f'<circle cx="{xx}" cy="{yy}" r="18" fill="{AMBER}"/>')
    elif k == "hidden":
        out.append(f'<circle cx="{xx}" cy="{yy}" r="18" fill="{BG}" stroke="{AMBER_HI}" stroke-width="2" stroke-dasharray="5 4"/>')
    else:
        T(xx, yy + 7, "18", "sans", 18, INK3, "middle")
    T(lx + 58, yy + 8, lab, "sans", 23, INK2)

layer(None)

# ---- fonts: subset + embed so the SVG renders identically anywhere -------------
faces = []
for name, path in FONTS.items():
    chars = used_chars[name] | set(" 0123456789")
    font = TTFont(path)
    opts = subset.Options()
    opts.layout_features = ["kern", "liga", "tnum", "frac"]
    opts.name_IDs = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(chars))
    sub.subset(font)
    buf = io.BytesIO()
    font.save(buf)
    fmt = "opentype" if path.endswith(".otf") else "truetype"
    b64 = base64.b64encode(buf.getvalue()).decode()
    faces.append(f"@font-face{{font-family:'w-{name}';src:url(data:font/{'otf' if fmt=='opentype' else 'ttf'};base64,{b64}) format('{fmt}');}}")
css = "\n".join(faces) + "\n" + "\n".join(
    f".f-{n}{{font-family:'w-{n}',sans-serif;font-feature-settings:'tnum' 1;}}" for n in FONTS)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<title>The Wheel of 24</title><style>{css}</style>' + "\n".join(out) + "</svg>")
with open("wheel-of-24.svg", "w") as f:
    f.write(svg)
print("wrote wheel-of-24.svg", len(svg) // 1024, "KB; left ends", round(LEFT_END), "right ends", round(RIGHT_END))
import json
with open("layers.json", "w") as f:
    json.dump(LAYERS, f, indent=1)
print(len(LAYERS), "layers")
