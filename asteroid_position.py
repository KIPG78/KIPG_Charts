#!/usr/bin/env python3
"""Where an asteroid stood at a given moment, worked out from its orbit.

    python3 asteroid_position.py examples/asteroid_elements.json \\
        --utc "2000-01-01 00:00" --ephe path/to/ephe

Swiss Ephemeris needs one data file for each numbered asteroid. When that file
is not to hand, the same answer can be reached from the asteroid's orbital
elements, which JPL and the Minor Planet Center publish:

1. Turn the elements into a position and a velocity at the elements' epoch.
2. Carry that forward or back to the moment wanted, one half-day step at a
   time, under the pull of the Sun, the planets, the Moon and the three
   heaviest asteroids (plus the small correction from general relativity).
3. Look at it from the Earth: allow for the time the light took, the Earth's
   own motion (aberration), and the turn from the J2000 frame to the ecliptic
   of the date (precession and nutation).

The pattern is the same one subtraction as everywhere else in this folder:

    what we see = where the asteroid was - where the Earth is

Elements file: a list of bodies, each with  name, epoch_mjd, a, e, i, node,
peri, M  (heliocentric, ecliptic J2000, degrees and AU, as JPL gives them).
A body with  "check": "ceres"  is also asked of Swiss Ephemeris itself, and the
difference is printed. That is how the method is tested: Ceres, Pallas, Juno,
Vesta, Chiron and Pholus are in the standard files.

Needs pyswisseph and the standard Swiss Ephemeris files (sepl_18.se1,
semo_18.se1, seas_18.se1, sefstars.txt) in the --ephe folder.
"""

import argparse
import json
import math
import re
from pathlib import Path

import swisseph as swe

K2 = 0.01720209895 ** 2  # the Sun's pull (GM), in AU^3 / day^2
LIGHT = 173.1446326846693  # speed of light, AU / day
STEP = 0.5  # days

# How many times heavier the Sun is than each body that pulls on the asteroid.
SUN_OVER = {
    "mercury": 6023600.0, "venus": 408523.71, "earth": 332946.0487, "moon": 27068703.2,
    "mars": 3098703.59, "jupiter": 1047.348644, "saturn": 3497.9018, "uranus": 22902.98,
    "neptune": 19412.26, "pluto": 136566000.0, "ceres": 2.119e9, "pallas": 9.7e9, "vesta": 7.69e9,
}
SE_ID = {name: getattr(swe, name.upper()) for name in SUN_OVER}
SE_ID.update(juno=swe.JUNO, chiron=swe.CHIRON, pholus=swe.PHOLUS)
FRAME = swe.FLG_SWIEPH | swe.FLG_J2000 | swe.FLG_XYZ | swe.FLG_TRUEPOS | swe.FLG_SPEED
SIGNS = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def norm(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def sun_centred(name, jd):
    """Position and velocity from the Sun, ecliptic J2000, AU and AU/day."""
    if name == "moon":
        earth = swe.calc(jd, swe.EARTH, FRAME | swe.FLG_HELCTR)[0]
        moon = swe.calc(jd, swe.MOON, FRAME)[0]
        return tuple(e + m for e, m in zip(earth, moon))
    return swe.calc(jd, SE_ID[name], FRAME | swe.FLG_HELCTR)[0]


def state_from_elements(el):
    """Orbital elements -> position and velocity at the elements' epoch."""
    a, e = el["a"], el["e"]
    inc, node, peri, mean = (math.radians(el[k]) for k in ("i", "node", "peri", "M"))
    ecc = mean
    for _ in range(60):  # Kepler's equation, by Newton's method
        ecc -= (ecc - e * math.sin(ecc) - mean) / (1 - e * math.cos(ecc))
    r = a * (1 - e * math.cos(ecc))
    x, y = a * (math.cos(ecc) - e), a * math.sqrt(1 - e * e) * math.sin(ecc)
    speed = math.sqrt(K2 * a) / r
    vx, vy = -speed * math.sin(ecc), speed * math.sqrt(1 - e * e) * math.cos(ecc)
    cw, sw, cn, sn, ci, si = math.cos(peri), math.sin(peri), math.cos(node), math.sin(node), math.cos(inc), math.sin(inc)
    px, py, pz = cw * cn - sw * sn * ci, cw * sn + sw * cn * ci, sw * si
    qx, qy, qz = -sw * cn - cw * sn * ci, -sw * sn + cw * cn * ci, cw * si
    return (x * px + y * qx, x * py + y * qy, x * pz + y * qz), (vx * px + vy * qx, vx * py + vy * qy, vx * pz + vy * qz)


def pull(r, v, others):
    """Acceleration on the asteroid: the Sun, each other body, and relativity."""
    d = norm(r)
    k = -K2 / d ** 3
    ax, ay, az = k * r[0], k * r[1], k * r[2]
    for mu, p, p3 in others:  # direct pull, less the pull the same body has on the Sun
        dx, dy, dz = p[0] - r[0], p[1] - r[1], p[2] - r[2]
        s3 = (dx * dx + dy * dy + dz * dz) ** 1.5
        ax += mu * (dx / s3 - p[0] / p3)
        ay += mu * (dy / s3 - p[1] / p3)
        az += mu * (dz / s3 - p[2] / p3)
    rv = r[0] * v[0] + r[1] * v[1] + r[2] * v[2]
    g, h = K2 / (LIGHT ** 2 * d ** 3) * (4 * K2 / d - (v[0] ** 2 + v[1] ** 2 + v[2] ** 2)), K2 / (LIGHT ** 2 * d ** 3) * 4 * rv
    return (ax + g * r[0] + h * v[0], ay + g * r[1] + h * v[1], az + g * r[2] + h * v[2])


def carry(el, jd_to, skip=()):
    """Step the asteroid from its elements' epoch to jd_to. Returns (jd, r, v) at the last two steps."""
    jd0 = el["epoch_mjd"] + 2400000.5
    steps = max(1, math.ceil(abs(jd_to - jd0) / STEP))
    h = (jd_to - jd0) / steps
    names = [n for n in SUN_OVER if n not in skip]
    cache = {}

    def others(half):  # the pulling bodies at  jd0 + half * h / 2
        if half not in cache:
            out = []
            for n in names:
                p = sun_centred(n, jd0 + half * h / 2)[:3]
                out.append((K2 / SUN_OVER[n], p, norm(p) ** 3))
            cache.clear()
            cache[half] = out
        return cache[half]

    r, v = state_from_elements(el)
    before = None
    for n in range(steps):  # fourth-order Runge-Kutta
        o0, o1, o2 = others(2 * n), None, None
        a1 = pull(r, v, o0)
        o1 = others(2 * n + 1)
        r2 = tuple(r[i] + h / 2 * v[i] for i in range(3)); v2 = tuple(v[i] + h / 2 * a1[i] for i in range(3))
        a2 = pull(r2, v2, o1)
        r3 = tuple(r[i] + h / 2 * v2[i] for i in range(3)); v3 = tuple(v[i] + h / 2 * a2[i] for i in range(3))
        a3 = pull(r3, v3, o1)
        o2 = others(2 * n + 2)
        r4 = tuple(r[i] + h * v3[i] for i in range(3)); v4 = tuple(v[i] + h * a3[i] for i in range(3))
        a4 = pull(r4, v4, o2)
        before = (jd0 + n * h, r, v)
        r = tuple(r[i] + h / 6 * (v[i] + 2 * v2[i] + 2 * v3[i] + v4[i]) for i in range(3))
        v = tuple(v[i] + h / 6 * (a1[i] + 2 * a2[i] + 2 * a3[i] + a4[i]) for i in range(3))
    return before, (jd_to, r, v)


def turn_to_date(jd_tt):
    """The 3 x 3 turn from J2000 to the ecliptic of the date (precession and nutation).

    Read off Swiss Ephemeris itself: three stars, each asked for in both frames.
    """
    flags = swe.FLG_SWIEPH | swe.FLG_XYZ | swe.FLG_NOABERR | swe.FLG_NOGDEFL
    old = [swe.fixstar2(s, jd_tt, flags | swe.FLG_J2000)[0][:3] for s in ("Polaris", "Sirius", "Vega")]
    new = [swe.fixstar2(s, jd_tt, flags)[0][:3] for s in ("Polaris", "Sirius", "Vega")]
    (a, b, c), (d, e, f), (g, h, i) = old  # rows are the three stars
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    inv = [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
           [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
           [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]
    # each row of the turn solves  old . row = one coordinate of new
    return [[sum(inv[k][j] * new[j][axis] for j in range(3)) for k in range(3)] for axis in range(3)]


def seen_from_earth(jd_tt, r, v):
    """Apparent ecliptic longitude and latitude of date, in degrees, of a body at r moving at v."""
    earth = swe.calc(jd_tt, swe.EARTH, FRAME | swe.FLG_HELCTR)[0]
    sun = swe.calc(jd_tt, swe.SUN, FRAME | swe.FLG_BARYCTR)[0]
    wait = 0.0
    for _ in range(4):  # we see the asteroid where it was when the light left it
        acc = -K2 / norm(r) ** 3
        then = tuple(r[i] - wait * v[i] + wait * wait / 2 * acc * r[i] for i in range(3))
        line = sub(then, earth[:3])
        wait = norm(line) / LIGHT
    dist = norm(line)
    aimed = tuple(line[i] / dist + (earth[3 + i] + sun[3 + i]) / LIGHT for i in range(3))  # aberration
    turn = turn_to_date(jd_tt)
    x, y, z = (sum(turn[axis][k] * aimed[k] for k in range(3)) for axis in range(3))
    return math.degrees(math.atan2(y, x)) % 360, math.degrees(math.atan2(z, math.hypot(x, y)))


def julian_day(utc):
    y, mo, d, h, mi, sec = ([int(n) for n in re.findall(r"\d+", utc)] + [0, 0, 0])[:6]
    return swe.julday(y, mo, d, h + mi / 60 + sec / 3600)


def fmt(deg):
    a = round(deg * 3600) % 1296000
    return f"{SIGNS[a // 108000]} {a % 108000 // 3600} {a % 3600 // 60:02d} {a % 60:02d}"


def locate(el, jd_ut):
    """Longitude (degrees), latitude, and whether the body is retrograde, at jd_ut."""
    jd_tt = jd_ut + swe.deltat(jd_ut)
    before, (_, r, v) = carry(el, jd_tt, skip=(el.get("check"),))
    lon, lat = seen_from_earth(jd_tt, r, v)
    lon_before = seen_from_earth(before[0], before[1], before[2])[0]
    moved = ((lon - lon_before + 180) % 360 - 180) / (jd_tt - before[0])
    return lon, lat, moved < 0


def main():
    ap = argparse.ArgumentParser(description="Position of an asteroid from its orbital elements.")
    ap.add_argument("elements", help="JSON list of bodies (see examples/asteroid_elements.json)")
    ap.add_argument("--utc", required=True, help='the moment, in Universal Time: "2000-01-01 00:00"')
    ap.add_argument("--ephe", required=True, help="folder with the Swiss Ephemeris files")
    args = ap.parse_args()

    swe.set_ephe_path(args.ephe)
    jd_ut = julian_day(args.utc)
    for el in json.loads(Path(args.elements).read_text(encoding="utf-8")):
        lon, lat, retro = locate(el, jd_ut)
        line = f'{el["name"]:<16} {fmt(lon)}{" R" if retro else "  "}   latitude {lat:+.4f}'
        if el.get("check"):
            flags = swe.FLG_SWIEPH | swe.FLG_SPEED
            xx, used = swe.calc_ut(jd_ut, SE_ID[el["check"]], flags)
            if not used & swe.FLG_SWIEPH:
                raise SystemExit("the Swiss Ephemeris files were not found in --ephe")
            off = ((lon - xx[0] + 180) % 360 - 180) * 3600
            line += f'   Swiss Ephemeris {fmt(xx[0])}   difference {off:+.2f}"'
        print(line)


if __name__ == "__main__":
    main()
