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

A chart is three rings laid on one another: houses, signs and planets. Moving
any one of them against the other two brings Fortune and Ascendant together:

    turn the houses    degree stays          house = (longitude - Fortune) // 30 + 1
    slide the signs    degree + arc          house stays
    carry the planets  degree - arc          house follows the planet

where  arc = Fortune - Ascendant  (the same arc as from Sun to Moon by day).

The fixed stars are a fourth ring. In those three moves they ride with the
planets. Let them ride with the signs instead and they keep their degrees while
the planets read  degree + arc,  so a star meets a planet when

    star - planet = arc = Moon - Sun      (day chart)

A zodiac is one more subtraction, the same for every body:

    sidereal = tropical - ayanamsa
    draconic = tropical - North Node

The houses do not notice it: (longitude - zero) - (Fortune - zero) is still
longitude - Fortune. Only whole-sign houses move, with the sign boundaries.

A fixed star listed by name alone is looked up for the birth moment (meta.utc)
in the Swiss Ephemeris star list, with  --ephe DIR  naming the folder that
holds sefstars.txt.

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
STAR_ORB = 2 * 3600  # a star "meets" a planet or angle within 2 degrees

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


def parse_angle(text):
    """'24 39 58' -> arcseconds."""
    deg, minute, sec = ([int(n) for n in re.findall(r"\d+", str(text))] + [0, 0, 0])[:3]
    return deg * 3600 + minute * 60 + sec


def fmt_pos(arcsec):
    """arcseconds -> 'Gem 10 27 22', the way a chart file writes a position."""
    a = arcsec % CIRCLE
    return f"{SIGNS[a // SIGN]} {a % SIGN // 3600} {a % 3600 // 60:02d} {a % 60:02d}"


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


def whole_sign_cusps(asc, zero=0):
    """Sign boundaries as houses. `zero` is where the zodiac in use puts 0 Aries."""
    first = (asc - zero) % CIRCLE // SIGN * SIGN + zero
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


def star_meetings(points, stars, shift=0, orb=STAR_ORB):
    """Stars within `orb` of a planet or angle, closest first.

    `shift` is how far the planets' degrees have moved on while the stars kept
    theirs: 0 as born, `arc` when the stars slide with the signs. `gap` is the
    star's degree less the planet's, in arcseconds.
    """
    out = []
    for s in stars:
        for p in points:
            gap = (s["lon"] - p["lon"] - shift + CIRCLE // 2) % CIRCLE - CIRCLE // 2
            if abs(gap) <= orb:
                out.append({"star": s["name"], "body": p["id"], "gap": gap})
    return sorted(out, key=lambda m: abs(m["gap"]))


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


# ---------------------------------------------------------------- zodiacs

SIDEREAL = {"Fagan-Bradley": "SIDM_FAGAN_BRADLEY", "Lahiri": "SIDM_LAHIRI"}
DRACONIC = {"node_true": "True node", "node_mean": "Mean node", "node": "North Node"}


def julian_day(swe, utc):
    """'2000-01-01 00:00' (Universal Time) -> Julian day."""
    y, mo, d, h, mi, sec = ([int(n) for n in re.findall(r"\d+", utc)] + [0, 0, 0])[:6]
    return swe.julday(y, mo, d, h + mi / 60 + sec / 3600)


def find_stars(chart, ephe):
    """Give a position to every star the chart lists by name alone.

    The star is looked up in sefstars.txt, the Swiss Ephemeris star list, for
    the moment in meta.utc. Returns the stars it filled in. Needs `pyswisseph`.
    """
    todo = [s for s in chart.get("stars", []) if "pos" not in s]
    if not todo:
        return []
    utc = chart.get("meta", {}).get("utc")
    if not utc or not ephe:
        raise SystemExit("a star without a position needs meta.utc in the chart and --ephe DIR (the folder with sefstars.txt)")
    try:
        import swisseph as swe
    except ImportError:
        raise SystemExit("looking up a star needs pyswisseph: pip install pyswisseph")
    swe.set_ephe_path(str(ephe))
    jd = julian_day(swe, utc)
    for s in todo:
        try:
            xx, found, _ = swe.fixstar2_ut(s["name"], jd, swe.FLG_MOSEPH)
        except swe.Error as err:
            raise SystemExit(f"star {s['name']!r} not found: {err}")
        s["pos"] = fmt_pos(round(xx[0] * 3600))
        s["computed"] = True
        s["catalogue"] = found
    return todo


def ayanamsas(chart):
    """Sidereal offsets in arcseconds: read from the chart, or worked out for meta.utc.

    Working them out needs the optional `pyswisseph` package.
    """
    if chart.get("ayanamsa"):
        return {name: parse_angle(value) for name, value in chart["ayanamsa"].items()}
    utc = chart.get("meta", {}).get("utc")
    if not utc:
        return {}
    try:
        import swisseph as swe
    except ImportError:
        return {}
    jd = julian_day(swe, utc)
    out = {}
    for name, mode in SIDEREAL.items():
        swe.set_sid_mode(getattr(swe, mode))
        out[name] = round(swe.get_ayanamsa_ex_ut(jd, swe.FLG_MOSEPH)[1] * 3600)
    return out


def zodiac_list(chart, lons):
    """Every zodiac is the same sky with a different zero.

    `zero` is the tropical longitude that the zodiac calls 0 Aries, so a
    position in that zodiac is simply  longitude - zero.
    """
    out = [{"id": "tropical", "group": "Tropical", "name": "", "zero": 0}]
    for name, value in ayanamsas(chart).items():
        slug = re.sub(r"\W+", "_", name.lower())
        out.append({"id": "sidereal_" + slug, "group": "Sidereal", "name": name, "zero": value})
    for key, name in DRACONIC.items():
        if key in lons:
            out.append({"id": "draconic_" + key, "group": "Draconic", "name": name, "zero": lons[key]})
    return out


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

    zodiacs = zodiac_list(chart, lons)
    for z in zodiacs:
        z["asc"] = (asc - z["zero"]) % CIRCLE
        z["fortune"] = (fortune - z["zero"]) % CIRCLE
    whole = {z["id"]: whole_sign_cusps(fortune, z["zero"]) for z in zodiacs}

    arc = (fortune - asc) % CIRCLE

    def place(lon):
        houses = {name: house_of(lon, cusps) for name, cusps in systems.items() if name != "whole"}
        houses["whole"] = {zid: house_of(lon, cusps) for zid, cusps in whole.items()}
        carried = (lon - arc) % CIRCLE
        return {
            "lon": lon,
            "natal_house": house_of(lon, natal_cusps),
            "fortune_house": houses,  # turn the houses: the degree stays
            "slid": (lon + arc) % CIRCLE,  # slide the signs: the house stays
            "carried": carried,  # carry the planets: degree and house both change
            "carried_house": house_of(carried, natal_cusps),
        }

    def extras(b):
        # mark: short text drawn in place of a glyph; note: where an added body's position came from
        return {"computed": bool(b.get("computed")), **{k: b[k] for k in ("mark", "note") if b.get(k)}}

    out_bodies = [
        {"id": b["id"], "name": b["name"], "retro": bool(b.get("retro")), **extras(b), **place(b["lon"])}
        for b in bodies
    ]
    if "fortune" not in lons:
        out_bodies.append({"id": "fortune", "name": "Part of Fortune", "retro": False, **place(fortune)})
    points = [
        {"id": "natal_asc", "name": "Natal Ascendant", **place(asc)},
        {"id": "natal_mc", "name": "Natal Midheaven", **place(mc)},
    ]
    stars = [
        {"name": s["name"], "computed": bool(s.get("computed")), **place(parse_pos(s["pos"]))}
        for s in chart.get("stars", [])
    ]

    # The pattern: how far did each body's house number move?
    shifts = {b["id"]: (b["fortune_house"]["equal"] - b["natal_house"]) % 12 for b in out_bodies}
    common = max(set(shifts.values()), key=list(shifts.values()).count)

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
        "zodiacs": zodiacs,
        "natal": {"asc": asc, "mc": mc, "cusps": natal_cusps},
        "fortune": {"asc": fortune, "systems": systems, "krusinski_mc": krus_mc},
        "bodies": out_bodies,
        "points": points,
        "stars": stars,
        "star_meetings": {
            "orb": STAR_ORB,
            "natal": star_meetings(out_bodies + points, stars),  # stars ride with the planets
            "slid": star_meetings(out_bodies + points, stars, arc),  # stars ride with the signs
        },
        "aspects": find_aspects(lons),
        "law": {
            "plus_from_fortune": (lons[plus] - fortune) % CIRCLE,
            "minus_from_asc": (lons[minus] - asc) % CIRCLE,
            "house_shift": common,
            "house_shift_exceptions": [i for i, s in shifts.items() if s != common],
        },
    }


# ---------------------------------------------------------------- output

def zodiac_label(z):
    return f"{z['group']} {z['name']}".strip()


def report(r, zodiac="tropical"):
    zs = {z["id"]: z for z in r["zodiacs"]}
    if zodiac not in zs:
        raise SystemExit(f"unknown zodiac {zodiac!r}; this chart has: {', '.join(zs)}")
    zero = zs[zodiac]["zero"]
    f = r["formula"]
    names = {b["id"]: b["name"] for b in r["bodies"]}

    def both(lon):
        return f"{fmt(lon - zero, False):>14}", fmt(lon - zero)

    lines = [f"{r['sect'].title()} chart: Fortune = Ascendant + {names[f['plus']]} - {names[f['minus']]}"]
    if zero:
        lines.append(f"Zodiac: {zodiac_label(zs[zodiac])} (every position less {fmt(zero, False)})")
    for sign, label, lon in (
        (" ", "Ascendant", f["asc"]),
        ("+", names[f["plus"]], f["plus_lon"]),
        ("-", names[f["minus"]], f["minus_lon"]),
        ("=", "Fortune", f["fortune"]),
    ):
        plain, zod = both(lon)
        lines.append(f"  {sign} {plain}  {label:<9}  {zod}")
    if f["matches_stated"] is not None and not zero:
        verdict = "matches" if f["matches_stated"] else "DOES NOT MATCH"
        lines.append(f"  {verdict} the value printed on the source chart ({fmt(f['stated_fortune'])})")
    lines += ["", f"Fortune chart: Ascendant {fmt(f['fortune'] - zero)}, a turn of {fmt(r['arc'], False)}", ""]

    def house(b, system):
        h = b["fortune_house"][system]
        return h[zodiac] if system == "whole" else h

    systems = list(r["fortune"]["systems"])
    rows = sorted(r["bodies"] + r["points"], key=lambda b: (b["lon"] - f["fortune"]) % CIRCLE)
    w = max(len(b["name"]) for b in rows) + 2
    lines.append("  Houses turned: the degree stays, the house changes")
    lines.append(f"  {'body':<{w}}{'position':<17}{'natal':>6}" + "".join(f"{name:>10}" for name in systems))
    for b in rows:
        mark = " R" if b.get("retro") else ""
        lines.append(
            f"  {b['name']:<{w}}{fmt(b['lon'] - zero) + mark:<17}{b['natal_house']:>6}"
            + "".join(f"{house(b, name):>10}" for name in systems)
        )
    back = (CIRCLE - r["arc"]) % CIRCLE
    lines += [
        "",
        "  Degrees translated: where each body reads once the Fortune and the Ascendant meet",
        f"  {'body':<{w}}{'natal':<17}{'signs slide':<17}{'planets carried':<17}",
        f"  {'':<{w}}{'':<17}{'+ ' + fmt(r['arc'], False):<17}{'+ ' + fmt(back, False):<17}",
    ]
    for b in rows:
        lines.append(f"  {b['name']:<{w}}{fmt(b['lon'] - zero):<17}{fmt(b['slid'] - zero):<17}{fmt(b['carried'] - zero):<17}")
    if r["stars"]:
        label = {"natal_asc": "Ascendant", "natal_mc": "Midheaven", **names}
        where = {b["id"]: b["lon"] for b in r["bodies"] + r["points"]}
        star_lon = {s["name"]: s["lon"] for s in r["stars"]}
        meet = r["star_meetings"]
        for title, key, shift in (
            ("Fixed stars riding with the planets (as born, and in the three moves above)", "natal", 0),
            (f"Fixed stars riding with the signs: stars keep their degree, planets read + {fmt(r['arc'], False)}", "slid", r["arc"]),
        ):
            lines += ["", f"  {title}",
                      f"  {'star':<14}{'star degree':<17}{'meets':<{w}}{'its degree':<17}apart (within {meet['orb'] // 3600} deg)"]
            for m in meet[key]:
                lines.append(
                    f"  {m['star']:<14}{fmt(star_lon[m['star']] - zero):<17}{label[m['body']]:<{w}}"
                    f"{fmt(where[m['body']] + shift - zero):<17}{fmt(abs(m['gap']), False)}"
                )
            if not meet[key]:
                lines.append("  none")
    law = r["law"]
    lines += [
        "",
        f"Law: {names[f['plus']]} - Fortune = {names[f['minus']]} - Ascendant = {fmt(law['plus_from_fortune'], False)}",
        f"Reverse (Part of Spirit): {fmt(r['spirit'] - zero)}",
    ]
    if len(zs) > 1:
        lines += ["", "Zodiacs: the same sky with a different zero",
                  f"  {'id':<26}{'zodiac':<24}{'0 Aries at':<16}{'Ascendant':<16}Fortune"]
        for z in r["zodiacs"]:
            lines.append(f"  {z['id']:<26}{zodiac_label(z):<24}{fmt(z['zero']):<16}{fmt(z['asc']):<16}{fmt(z['fortune'])}")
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
    ap.add_argument("-z", "--zodiac", default="tropical", help="zodiac for the printed table, by id (default: tropical)")
    ap.add_argument("--ephe", help="folder with sefstars.txt, to look up stars the chart lists by name alone")
    args = ap.parse_args()

    chart = json.loads(Path(args.chart).read_text(encoding="utf-8"))
    found = find_stars(chart, args.ephe)
    result = recast(chart)
    print(report(result, args.zodiac))
    if found:
        print(f"\nStars looked up for {chart['meta']['utc']} UT (ready to paste into the chart file):")
        for s in found:
            print(f'  {{"name": "{s["name"]}", "pos": "{s["pos"]}", "computed": true}}    {s["catalogue"]}')
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.html:
        build_html(result, args.html)


if __name__ == "__main__":
    main()
