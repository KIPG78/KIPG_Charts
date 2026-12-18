#!/usr/bin/env python3
"""Re-cast a chart so the Part of Fortune becomes the Ascendant.

    python3 fortune_chart.py chart.json -o fortune.json --html fortune.html

The whole method is one subtraction.

    Fortune = Ascendant + Moon - Sun      (day chart: Sun above the horizon)
    Fortune = Ascendant + Sun - Moon      (night chart)

No planet moves. Only the horizon moves, from the natal Ascendant to the
Fortune, so a body's distance from the new Ascendant is

    distance = longitude - Fortune

and its house is  distance // 30 + 1  (equal houses from the Fortune degree).

The law behind it, for a day chart:

    Moon - Fortune = Sun - Ascendant

so in the Fortune chart the Moon stands exactly where the Sun stood at birth.

All angles are kept as whole arcseconds (integers), so nothing is lost to
rounding: 360 degrees = 1,296,000 arcseconds.
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

CIRCLE = 360 * 3600  # arcseconds in the full circle
SIGN = 30 * 3600  # arcseconds in one sign
SIGNS = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]

# Major aspects drawn in the wheel: name -> (exact angle, orb), in degrees.
ASPECTS = {
    "conjunction": (0, 10),
    "sextile": (60, 6),
    "square": (90, 10),
    "trine": (120, 10),
    "opposition": (180, 10),
}
ASPECT_BODIES = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]


# ---------------------------------------------------------------- angles

def parse_pos(text):
    """'Gem 10 27 22' or 'Gem 10°27\\'22"' -> arcseconds from 0 Aries."""
    sign = text.strip()[:3].title()
    if sign not in SIGNS:
        raise ValueError(f"unknown sign in {text!r}")
    nums = [int(n) for n in re.findall(r"\d+", text)]
    deg, minute, sec = (nums + [0, 0, 0])[:3]
    return SIGNS.index(sign) * SIGN + deg * 3600 + minute * 60 + sec


def fmt(arcsec, zodiac=True):
    """arcseconds -> 'Ari 16°47'02"' (zodiac) or '16°47'02"' (plain)."""
    a = arcsec % CIRCLE
    deg, rem = divmod(a, 3600)
    minute, sec = divmod(rem, 60)
    if zodiac:
        return f"{SIGNS[deg // 30]} {deg % 30}°{minute:02d}'{sec:02d}\""
    return f"{deg}°{minute:02d}'{sec:02d}\""


# ---------------------------------------------------------------- the method

def is_day_chart(asc, sun):
    """Day when the Sun is above the Ascendant-Descendant line (houses 7-12)."""
    return (sun - asc) % CIRCLE >= CIRCLE // 2


def part_of_fortune(asc, sun, moon, day):
    return (asc + moon - sun) % CIRCLE if day else (asc + sun - moon) % CIRCLE


def part_of_spirit(asc, sun, moon, day):
    """The same formula run in reverse: Fortune mirrored across the Ascendant."""
    return part_of_fortune(asc, sun, moon, not day)


def house_of(lon, cusps):
    """House 1-12 of a longitude, for any list of twelve cusps."""
    for i in range(12):
        start, end = cusps[i], cusps[(i + 1) % 12]
        if (lon - start) % CIRCLE < (end - start) % CIRCLE:
            return i + 1
    return 12


def equal_cusps(asc):
    return [(asc + i * SIGN) % CIRCLE for i in range(12)]


def whole_sign_cusps(asc):
    first = asc // SIGN * SIGN
    return [(first + i * SIGN) % CIRCLE for i in range(12)]


def krusinski_cusps(asc, latitude, obliquity):
    """Krusinski-Pisa-Goelzer cusps for the moment `asc` rises at `latitude`.

    Needs the optional `pyswisseph` package. Returns None without it.
    """
    try:
        import swisseph as swe
    except ImportError:
        return None
    lam = math.radians(asc / 3600)
    eps, phi = math.radians(obliquity), math.radians(latitude)
    right_asc = math.atan2(math.sin(lam) * math.cos(eps), math.cos(lam))
    decl = math.asin(math.sin(eps) * math.sin(lam))
    asc_diff = math.asin(math.tan(phi) * math.tan(decl))
    armc = (math.degrees(right_asc - asc_diff) - 90) % 360
    cusps, ascmc = swe.houses_armc(armc, latitude, obliquity, b"U")
    if abs((ascmc[0] * 3600 - asc + CIRCLE // 2) % CIRCLE - CIRCLE // 2) > 1:
        raise RuntimeError("Krusinski re-cast did not reproduce the Ascendant")
    out = [round(c * 3600) % CIRCLE for c in cusps]
    out[0], out[6] = asc, (asc + CIRCLE // 2) % CIRCLE
    return out


def find_aspects(lons):
    found = []
    ids = [b for b in ASPECT_BODIES if b in lons]
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sep = abs(lons[a] - lons[b]) % CIRCLE
            sep = min(sep, CIRCLE - sep)
            for kind, (angle, orb) in ASPECTS.items():
                off = abs(sep - angle * 3600)
                if off <= orb * 3600:
                    found.append({"a": a, "b": b, "kind": kind, "orb": off})
    return found


# ---------------------------------------------------------------- re-cast

def recast(chart):
    asc = parse_pos(chart["angles"]["asc"])
    mc = parse_pos(chart["angles"]["mc"])
    bodies = [dict(b, lon=parse_pos(b["pos"])) for b in chart["bodies"]]
    lons = {b["id"]: b["lon"] for b in bodies}
    sun, moon = lons["sun"], lons["moon"]

    day = is_day_chart(asc, sun)
    stated_sect = chart.get("sect")
    if stated_sect and (stated_sect == "day") != day:
        print(f"warning: chart says {stated_sect}, but the Sun's place says otherwise", file=sys.stderr)
        day = stated_sect == "day"

    fortune = part_of_fortune(asc, sun, moon, day)
    plus, minus = ("moon", "sun") if day else ("sun", "moon")
    stated = chart.get("stated", {}).get("fortune")
    stated = parse_pos(stated) if stated else None

    # Natal cusps: take what the chart gives, fill the rest from the opposite cusp.
    given = {int(k): parse_pos(v) for k, v in chart.get("cusps", {}).items()}
    given.update({1: asc, 10: mc})
    for n in list(given):
        given.setdefault((n + 5) % 12 + 1, (given[n] + CIRCLE // 2) % CIRCLE)
    natal_cusps = [given[n] for n in range(1, 13)] if len(given) == 12 else equal_cusps(asc)

    systems = {"equal": equal_cusps(fortune), "whole": whole_sign_cusps(fortune)}
    meta = chart.get("meta", {})
    krus_mc = None
    if "latitude" in meta:
        krus = krusinski_cusps(fortune, meta["latitude"], meta.get("obliquity", 23.4393))
        if krus:
            systems["krusinski"] = krus
            krus_mc = krus[9]

    def place(lon):
        return {
            "lon": lon,
            "natal_house": house_of(lon, natal_cusps),
            "fortune_house": {name: house_of(lon, cusps) for name, cusps in systems.items()},
        }

    out_bodies = [
        {"id": b["id"], "name": b["name"], "retro": bool(b.get("retro")), **place(b["lon"])}
        for b in bodies
    ]
    if "fortune" not in lons:
        out_bodies.append({"id": "fortune", "name": "Part of Fortune", "retro": False, **place(fortune)})
    points = [
        {"id": "natal_asc", "name": "Natal Ascendant", **place(asc)},
        {"id": "natal_mc", "name": "Natal Midheaven", **place(mc)},
    ]
    stars = [{"name": s["name"], **place(parse_pos(s["pos"]))} for s in chart.get("stars", [])]

    # The pattern: how far did each body's house number move?
    shifts = {b["id"]: (b["fortune_house"]["equal"] - b["natal_house"]) % 12 for b in out_bodies}
    common = max(set(shifts.values()), key=list(shifts.values()).count)
    arc = (fortune - asc) % CIRCLE

    return {
        "meta": {k: v for k, v in meta.items() if k in ("label", "source", "natal_house_system")},
        "sect": "day" if day else "night",
        "formula": {
            "plus": plus,
            "minus": minus,
            "asc": asc,
            "plus_lon": lons[plus],
            "minus_lon": lons[minus],
            "raw_sum": asc + lons[plus] - lons[minus],
            "fortune": fortune,
            "stated_fortune": stated,
            "matches_stated": None if stated is None else stated == fortune,
        },
        "arc": arc,
        "spirit": part_of_spirit(asc, sun, moon, day),
        "natal": {"asc": asc, "mc": mc, "cusps": natal_cusps},
        "fortune": {"asc": fortune, "systems": systems, "krusinski_mc": krus_mc},
        "bodies": out_bodies,
        "points": points,
        "stars": stars,
        "aspects": find_aspects(lons),
        "law": {
            "plus_from_fortune": (lons[plus] - fortune) % CIRCLE,
            "minus_from_asc": (lons[minus] - asc) % CIRCLE,
            "house_shift": common,
            "house_shift_exceptions": [i for i, s in shifts.items() if s != common],
        },
    }


# ---------------------------------------------------------------- output

def report(r):
    f = r["formula"]
    names = {b["id"]: b["name"] for b in r["bodies"]}
    lines = [
        f"{r['sect'].title()} chart: Fortune = Ascendant + {names[f['plus']]} - {names[f['minus']]}",
        f"    {fmt(f['asc'], False):>14}  Ascendant  {fmt(f['asc'])}",
        f"  + {fmt(f['plus_lon'], False):>14}  {names[f['plus']]:<9}  {fmt(f['plus_lon'])}",
        f"  - {fmt(f['minus_lon'], False):>14}  {names[f['minus']]:<9}  {fmt(f['minus_lon'])}",
        f"  = {fmt(f['fortune'], False):>14}  Fortune    {fmt(f['fortune'])}",
    ]
    if f["matches_stated"] is not None:
        verdict = "matches" if f["matches_stated"] else "DOES NOT MATCH"
        lines.append(f"  {verdict} the value printed on the source chart ({fmt(f['stated_fortune'])})")
    lines += ["", f"Fortune chart: Ascendant {fmt(f['fortune'])}, a turn of {fmt(r['arc'], False)}", ""]
    systems = list(r["fortune"]["systems"])
    lines.append(f"  {'body':<20}{'position':<17}{'natal':>6}" + "".join(f"{s:>10}" for s in systems))
    rows = r["bodies"] + r["points"]
    for b in sorted(rows, key=lambda b: (b["lon"] - f["fortune"]) % CIRCLE):
        mark = " R" if b.get("retro") else ""
        lines.append(
            f"  {b['name']:<20}{fmt(b['lon']) + mark:<17}{b['natal_house']:>6}"
            + "".join(f"{b['fortune_house'][s]:>10}" for s in systems)
        )
    law = r["law"]
    lines += [
        "",
        f"Law: {names[f['plus']]} - Fortune = {names[f['minus']]} - Ascendant = {fmt(law['plus_from_fortune'], False)}",
        f"Reverse (Part of Spirit): {fmt(r['spirit'])}",
    ]
    return "\n".join(lines)


def build_html(result, out_path):
    template = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")
    data = json.dumps(result, ensure_ascii=False).replace("</", "<\\/")
    Path(out_path).write_text(template.replace("/*__CHART_DATA__*/null", data), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Re-cast a chart with the Part of Fortune as Ascendant.")
    ap.add_argument("chart", help="chart JSON (see examples/sample_chart.json)")
    ap.add_argument("-o", "--out", help="write the re-cast chart as JSON")
    ap.add_argument("--html", help="write a page with the wheel and the tables")
    args = ap.parse_args()

    result = recast(json.loads(Path(args.chart).read_text(encoding="utf-8")))
    print(report(result))
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.html:
        build_html(result, args.html)


if __name__ == "__main__":
    main()
