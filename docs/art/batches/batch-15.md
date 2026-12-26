# batch-15: lighthouse, observatory, stables, theatre

Kind: building. Started 26 Dec 2026. Four new buildings, picked by the designer (*Mixed lot*).
All four are approved and in the game.

![The four look sheets](batch-15-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets and rules | 26 Dec 2026 | Drawn and written. *Make telescope shorter and fatter*: the observatory is redrawn. Then *Build all four, brass*: all four approved, with the rules as proposed, a brass telescope, and the look at the event card once a round. |
| B - cards, models, print files | 26 Dec 2026 | Made and shown. *Brilliant. Put all four in.* |
| Wired in | 26 Dec 2026 | In `data/`, the Law (6.6) and the live game. |

## The rules, in a line each

| Building | What it does | Tile |
| --- | --- | --- |
| [Lighthouse](../sheets/lighthouse.md) | Boats within 3 hexes sail on at night with no lantern and lose no cargo in a storm. | 2 hexes |
| [Observatory](../sheets/observatory.md) | Once a round, look at the top event card and put it back. | 2 hexes |
| [Stables](../sheets/stables.md) | Holds four horses or donkeys; once a round gives one cart or rider 1 more pace. | 3 hexes |
| [Theatre](../sheets/theatre.md) | Once a round, 1 cloth puts on a play that clears unrest. | 3 hexes |

Settled when they were wired in: each job is 1 hour, a play 2. One tending of the lamp burns through that night and the
Events phase after it, and the night leg is at full pace. Fresh horses need a horse or a donkey in the town. A play leaves
the unrest that an enslaved monster holds up. The table plays all of it but a rider's or a hero's own change of horses.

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
| Lighthouse | [contact sheet](../../world/models/buildings/previews/lighthouse-contact-sheet.png) | 9,574 | 768 KB | [32 x 19 x 30](../../models/buildings/blender/lighthouse-sheet.jpg) | 0.46 mm² |
| Observatory | [contact sheet](../../world/models/buildings/previews/observatory-contact-sheet.png) | 8,718 | 710 KB | [32 x 19 x 19](../../models/buildings/blender/observatory-sheet.jpg) | 1.39 mm² |
| Stables | [contact sheet](../../world/models/buildings/previews/stables-contact-sheet.png) | 9,617 | 980 KB | [32 x 32 x 14](../../models/buildings/blender/stables-sheet.jpg) | 2.63 mm² |
| Theatre | [contact sheet](../../world/models/buildings/previews/theatre-contact-sheet.png) | 9,764 | 942 KB | [32 x 32 x 17](../../models/buildings/blender/theatre-sheet.jpg) | 0.05 mm² |

All four prints are one watertight piece with nothing in mid-air. All four have an `OVERRIDES` entry in
`print_solid.py`. The models are in
`docs/world/models/buildings/`, the prints in `docs/models/buildings/`.

The first four print files had a sheet of no thickness across the whole box around the model, 0.35 mm under the base's top and out past
the tile. `print_solid.py` marked the whole bottom layer as solid, not only the part under the building, and its tile check looked only above
the base. All four are rebuilt without it. The check now reads the written file: anything past the base at any height, any sheet, any edge
not shared by two triangles. **Nine older files made by the same script have the same sheet** and are not rebuilt yet: hut, carpenter, tannery,
butcher, dairy and town hall in `docs/models/buildings/`, and bakery, market and well in `docs/models/buildings/blender/`.

## Notes

- One drawing each, and one redraw, the observatory's telescope. The slips are in each spec and the spec wins.
- Krea draws slate too blue, will not make an eight-sided ring, and turns a long side view to a three-quarter angle.
- The cards are in `docs/art/renders/`; the prompts and slips are in [batch-15-cards.md](batch-15-cards.md).
