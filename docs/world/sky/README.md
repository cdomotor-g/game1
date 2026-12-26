# The real sky

What the Observatory's telescope shows (`docs/js/nightsky.js`, `docs/js/skydraw.js`, `docs/js/stargaze.js`). The words are `data/nightsky.json`, each with its source.

| File | What | Where from | Licence |
|---|---|---|---|
| `stars.js` | every star to magnitude 6, the names, the 88 constellations' lines, the Milky Way | [d3-celestial](https://github.com/ofrohn/d3-celestial) data, Olaf Frohn (XHIP stars, IAU constellations), packed by `tools/build-sky.mjs` | BSD-3-Clause, `LICENSE-d3-celestial.txt` |
| `faint.js` | 36,367 fainter stars, magnitude 6 to 8, fetched only when a telescope eyepiece is used | the same | the same |
| `../vendor/astronomy.min.js` | the sums: Sun, Moon, planets, Jupiter's moons, Saturn's rings, eclipses | [Astronomy Engine](https://github.com/cosinekitty/astronomy) 2.1.19, Don Cross | MIT, `../vendor/ASTRONOMY-LICENSE.txt` |

## How right it is

`node tools/check-nightsky.mjs` compares it with published figures every time. On 26 December 2026:

| What | Published | Ours |
|---|---|---|
| Bright stars' places (IAU, Hipparcos) | | within 4 arcseconds |
| Eclipse of 13 July 2037, Brisbane: how long it is dark | 64 s (timeanddate.com), 72 s (Astronomical Association of Queensland) | 71 s |
| The same, Gold Coast | 3 min 0 s | 3 min 5 s |
| Eclipse of 14 November 2012, Cairns | 2 min 1 s | 2 min 0 s |
| Eclipse of 29 May 1919, Principe | 5 min 2 s | 5 min 6 s |
| Eclipse of the Moon, 1 March 1504, all in shadow | | begins 119 s off, deepest 90 s off |
| Eclipse of the Moon, 3 March 2026 | 58.3 min all in shadow | 59.4 min, 3 s off at the middle |
| Sunset in Brisbane, 26 December 2026 | | to the minute |
| Saturn, 26 December 2026: size, tilt of its rings | 18", 6 degrees | 17.9", 6.3 degrees |
| Galileo's nights, 7 to 13 January 1610: moons each side of Jupiter | his notes | the same |

Brisbane's 2037 length is the one to be careful with: the city stands at the edge of the shadow, where a few kilometres, or the hills on the
edge of the Moon, change it by many seconds. The two published figures differ by eight seconds, and ours lies between them. The game says "about a minute".

## What is a drawing

Not measured, and never to be read as if it were: the small craters on the Moon (the dark seas are in their places), the cloud bands of Jupiter
and where the Red Spot is on a given night, the markings on Mars, the wisps in the nebulae and galaxies, and the hills on the skyline. Stars look
bigger the brighter they are, as an eye sees them; real ones are all points. The air's bending of light near the ground (half a degree at the
horizon) is left out of where things are drawn.
