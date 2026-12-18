# KIPG_Charts
Constellation and beyond

## Fortune as Ascendant

`fortune_chart.py` takes a natal chart, finds the Part of Fortune, and re-casts the
chart so the Fortune is the Ascendant. It prints the result, and can also write it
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
2. **Turn the wheel.** The Fortune becomes the Ascendant. No planet moves: every
   sign, degree and aspect stays as it was. Only the horizon moves.
3. **Read the new houses.** Three ways of counting them are given:
   - `equal`: each house is 30°, counted from the Fortune degree
   - `whole`: each sign is one house, and the Fortune's sign is the 1st
   - `krusinski`: the Krusinski houses for the moment the Fortune degree rises
     at the birthplace (needs `latitude` in the chart file)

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

### Chart file

See `examples/sample_chart.json` (the sky over Greenwich at 0h UT on 1 January
2000, not a person's chart). Positions are written as `"Gem 10 27 22"`: sign,
degrees, minutes, seconds. Cusps 2, 3, 11 and 12 are enough; the rest are filled
in from the opposite cusp. All arithmetic is done in whole arcseconds, so nothing
is lost to rounding.

Personal charts go in `private/`, which git ignores.
