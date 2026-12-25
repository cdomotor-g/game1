# plants-1: five plants, to get the process right

Kind: plants. Started 26 Dec 2026, on the designer's words: *take the learnings, methods and instructions
we've developed for the people and apply it all to the botanical aspects of the game. The plants in
the game look very polygony*, then *start plants with the small sample to get the process right*.

One real species already in `data/flora.json` for each of the commonest shapes.

| Oak | Pine | Gum | Shrub | Grass |
| --- | --- | --- | --- | --- |
| [![English oak](../sheets/plant-english-oak.png)](../sheets/plant-english-oak.md) | [![Scots pine](../sheets/plant-scots-pine.png)](../sheets/plant-scots-pine.md) | [![River red gum](../sheets/plant-river-red-gum.png)](../sheets/plant-river-red-gum.md) | [![Mastic bush](../sheets/plant-lentisk.png)](../sheets/plant-lentisk.md) | [![Wild oat](../sheets/plant-wild-oat.png)](../sheets/plant-wild-oat.md) |

## Why they look polygony today

`docs/js/flora.js` builds every plant from six-sided trunks, 20-sided lumps of leaves and flat strips,
with no picture on any of them, and lights each flat face by itself.

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 26 Dec 2026 | approved, with the changes offered: oak wider and splitting lower, pine grey-green, gum half the lean, mastic lower and wilder, oats as drawn |
| B - models, in the game's light beside today's | 26 Dec 2026 | "Fantastic. Please put these in and continue with others." In the game |

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Five sheets (Krea 3, 16:9 1K, one reference), 302 each | 1,510 | 27 |

## Notes

- One drawing each, none redrawn. Slips are written into each spec.
- A plant looks much the same from every side, so its sheet has no front, side and back: it shows the plant
  in leaf, the same plant bare, one twig (what a leaf card is made from) and the bark.
- Built by `tools/plants/build.py`, not Blender. The guide, the lessons and the weights are in `tools/plants/README.md`.
- 39 of the 128 species wear one of the five.
