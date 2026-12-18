# KIPG_Charts
Constellation and beyond

## Fortune as Ascendant

`fortune_chart.py` takes a natal chart, finds the Part of Fortune, and re-casts the
chart so the Fortune is the Ascendant, in the tropical, sidereal and draconic
zodiacs. It prints the result, and can also write it
as JSON and as a page with the wheel, the tables and the pattern behind them.

```
python3 fortune_chart.py examples/sample_chart.json -o fortune.json --html fortune.html
```

No install is needed. With `pip install pyswisseph` the script also re-casts the
houses in the Krusinski-Pisa-Goelzer system.

### The method

1. **Find the Fortune.**
   Day chart (Sun above the horizon): `Fortune = Ascendant + Moon - Sun`
   Night chart: `Fortune = Ascendant + Sun - Moon`
2. **Bring it to the Ascendant.** A chart is three rings: the houses, the signs
   and the planets. Moving any one of them against the other two brings the
   Fortune and the Ascendant together. With `arc = Fortune - Ascendant`:

   | Move | Degree | House | Result |
   | --- | --- | --- | --- |
   | Turn the houses | stays | `(longitude - Fortune) // 30 + 1` | the Fortune sits on the Ascendant |
   | Slide the signs | `+ arc` | stays | the Ascendant reads the Fortune's degree |
   | Carry the planets | `- arc` | follows the planet | the Fortune reads the Ascendant's degree |
   | Slide the signs and the stars | planets `+ arc`, stars stay | planets stay, stars change | each planet meets new stars |

   Aspects are the same in all of them, because every planet moves by the same amount.

   The fixed stars are a fourth ring. In the first three moves they ride with the
   planets. In the last they ride with the signs, and a star meets a planet when
   `star - planet = arc`, which is the Fortune formula with the planet in the
   Ascendant's place. The output lists those meetings (within 2°) beside the ones
   the chart was born with.
3. **Read the new degrees and houses.** The output gives, for each body, its natal
   degree, the degree after each move, and its natal and turned house. Turned
   houses are counted three ways:
   - `equal`: each house is 30°, counted from the Fortune degree
   - `whole`: each sign is one house, and the Fortune's sign is the 1st
   - `krusinski`: the Krusinski houses for the moment the Fortune degree rises
     at the birthplace (needs `latitude` in the chart file)

### Zodiacs

A zodiac only decides where 0° Aries sits, so each one is a single subtraction:

```
sidereal = tropical - ayanamsa
draconic = tropical - North Node
```

The script lists the tropical zodiac, one sidereal zodiac for each ayanamsa in the
chart file, and one draconic zodiac for each North Node among the bodies. `-z`
picks the zodiac of the printed table; the page has a switch for all of them.

```
python3 fortune_chart.py examples/sample_chart.json -z sidereal_lahiri
```

Houses counted from the Fortune degree do not change with the zodiac, because the
zero cancels: `(longitude - zero) - (Fortune - zero) = longitude - Fortune`. Only
whole-sign houses move, since they follow the sign boundaries.

### The pattern

The re-cast is one subtraction. A body's distance from the new Ascendant is
`longitude - Fortune`, and its equal house is `distance // 30 + 1`.

It works because of what the formula says when it is turned around:

```
Moon - Fortune = Sun - Ascendant        (day chart)
```

In the Fortune chart the Moon stands exactly where the Sun stood at birth. Run in
reverse, `Ascendant + Sun - Moon` gives the Part of Spirit, the mirror image of
the Fortune across the Ascendant.

The same reversal shows in the degrees. Slide the signs and the Sun reads the
Moon's natal degree; carry the planets and the Moon reads the Sun's.

### Chart file

See `examples/sample_chart.json` (the sky over Greenwich at 0h UT on 1 January
2000, not a person's chart). Positions are written as `"Gem 10 27 22"`: sign,
degrees, minutes, seconds. Cusps 2, 3, 11 and 12 are enough; the rest are filled
in from the opposite cusp. All arithmetic is done in whole arcseconds, so nothing
is lost to rounding.

For sidereal positions, give the ayanamsa of the birth moment as
`"ayanamsa": {"Lahiri": "23 51 12"}`, one entry for each you want. Without it,
and with pyswisseph installed, the script works out Fagan-Bradley and Lahiri from
`meta.utc`.

A fixed star can be listed by name alone, as `{"name": "Algol"}`. The script then
looks it up for the moment in `meta.utc`, in the Swiss Ephemeris star list. This
needs pyswisseph and `--ephe DIR`, the folder that holds `sefstars.txt` (it ships
with the Swiss Ephemeris and with the pyswisseph source):

```
python3 fortune_chart.py chart.json --ephe path/to/ephe
```

The positions it finds are printed in chart-file form, ready to paste in, and the
page marks those stars as added.

A body may carry `"mark": "1181"`, a short text the wheel draws where it has no
glyph, `"computed": true` if it was added to the chart rather than read from it,
and a `"note"` saying where its position came from.

### Asteroids

Swiss Ephemeris needs one data file for each numbered asteroid.
`asteroid_position.py` reaches the same position without it, from the orbital
elements that JPL publishes: it carries the orbit from the elements' epoch to the
moment wanted, under the pull of the Sun, the planets, the Moon and the three
heaviest asteroids, then looks at it from the Earth.

```
python3 asteroid_position.py examples/asteroid_elements.json --utc "2000-01-01 00:00" --ephe path/to/ephe
```

`examples/asteroid_elements.json` holds 1181 Lilith and six bodies that Swiss
Ephemeris also knows (Ceres, Pallas, Juno, Vesta, Chiron, Pholus). Those six are
the test: carried back 22 to 28 years, each lands within 1″ of Swiss Ephemeris,
and most within 0.25″.

Personal charts go in `private/`, which git ignores.
