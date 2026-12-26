# batch-15: lighthouse, observatory, stables, theatre

Kind: building. Started 26 Dec 2026. Four new buildings, picked by the designer (*Mixed lot*).
The sheets and rules are approved. None is in `data/buildings.json` yet: that waits for the designer's
word on the models.

![The four look sheets](batch-15-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets and rules | 26 Dec 2026 | Drawn and written. *Make telescope shorter and fatter*: the observatory is redrawn. Then *Build all four, brass*: all four approved, with the rules as proposed, a brass telescope, and the look at the event card once a round. |
| B - cards, models, print files | 26 Dec 2026 | Made and shown. Waiting for the designer's word on the models. |
| Wired in | | Only on the designer's yes. |

## Proposed rules, in a line each

| Building | What it does | Tile |
| --- | --- | --- |
| [Lighthouse](../sheets/lighthouse.md) | Boats within 3 hexes sail on at night with no lantern and lose no cargo in a storm. | 2 hexes |
| [Observatory](../sheets/observatory.md) | Once a round, look at the top event card and put it back. | 2 hexes |
| [Stables](../sheets/stables.md) | Holds four horses or donkeys; once a round gives one cart or rider 1 more pace. | 3 hexes |
| [Theatre](../sheets/theatre.md) | Once a round, 1 cloth puts on a play that clears unrest. | 3 hexes |

Tile sizes are worked out by hand from each building's build points, workers and yard. `tools/tile-envelope.mjs`
checks them once the buildings are in the data.

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Sheets: all four (Krea 3, 21:9 1K, one reference each) | 4 x 294 | 21.4 |
| Redraw: observatory (Krea 3, its first sheet as the reference) | 294 | 5.3 |
| Cards: lighthouse, observatory (Krea 3, 3:2 2K, sheet and a finished card as references) | 2 x 897 | 32.6 |
| Cards: stables, theatre (Krea 3, 1:1 2K, the same) | 2 x 903 | 32.8 |
| **Total** | 5,070 | 92.1 |

## Models and print files

| Building | Model | Triangles | Size | Print (mm) | Leaning out past 45 degrees |
| --- | --- | --- | --- | --- | --- |
| Lighthouse | [contact sheet](../../../tools/blender/staged/previews/lighthouse-contact-sheet.png) | 9,574 | 768 KB | [33 x 20 x 30](../../../tools/blender/staged/prints/lighthouse-sheet.jpg) | 0.46 mm² |
| Observatory | [contact sheet](../../../tools/blender/staged/previews/observatory-contact-sheet.png) | 8,718 | 710 KB | [33 x 20 x 19](../../../tools/blender/staged/prints/observatory-sheet.jpg) | 1.38 mm² |
| Stables | [contact sheet](../../../tools/blender/staged/previews/stables-contact-sheet.png) | 9,617 | 980 KB | [33 x 33 x 14](../../../tools/blender/staged/prints/stables-sheet.jpg) | 2.63 mm² |
| Theatre | [contact sheet](../../../tools/blender/staged/previews/theatre-contact-sheet.png) | 9,764 | 942 KB | [33 x 33 x 17](../../../tools/blender/staged/prints/theatre-sheet.jpg) | 0.05 mm² |

All four prints are one watertight piece with nothing in mid-air. All four have an `OVERRIDES` entry in
`print_solid.py`. The models, their pictures and the prints wait in `tools/blender/staged/`.

## Notes

- One drawing each, and one redraw, the observatory's telescope. The slips are in each spec and the spec wins.
- Krea draws slate too blue, will not make an eight-sided ring, and turns a long side view to a three-quarter angle.
- The cards wait in `docs/art/staged/`; the prompts and slips are in [batch-15-cards.md](batch-15-cards.md).
