# Converting the Blender buildings to printable STLs

The rule: a building is not finished until its STL is made from its Blender model (`docs/models/README.md`, *A Blender building's STL is made from its Blender model*). The **town hall is done** (approved, in place). These are the other **44** buildings that had a Blender model when this list was made, in the order they were done: easy first.

**One batch per fresh session** (`.claude/skills/art-pipeline/SKILL.md`). **Where it stands (29 Dec 2026): finished.** All seven batches and the town hall are approved and in place. Nothing has been test printed: try the market first (about 21 mm² of flat underside that may sag a little), then the shrine, the rail depot and the brickworks (11 to 14 mm² each). The notes below are kept as the record of the plan.

Per building: run `print_solid.py`, pass its checks, make the preview sheet (game model, old STL, new STL, close-ups), say whether it needs an `OVERRIDES` entry, then (on the designer's yes) move the STL into place and run `node tools/build-models.mjs --check`.

**Marks.** **OV** = likely needs its own `OVERRIDES` entry. **?** = look at the sheet first; may need one. Both are guesses read off each building's Blender script and size (nothing here was run), so the sheet has the last word.

**Cost.** One *unit* is a building that passes first time: one `print_solid.py` run (the town hall's took about 95 s), a sheet, a look, a commit. A building that needs an `OVERRIDES` entry costs about **2 to 3 units**, because the town hall took two rounds (groove, stair and lumps) before it was right. These are estimates in units, not money: no price was measured. A batch session is a few minutes of Blender per building plus the reading and looking.

| Batch | Buildings | Rough cost |
| --- | --- | --- |
| 1 | 8 | 8 to 10 units |
| 2 | 7 | 8 to 11 units |
| 3 | 8 | 10 to 14 units |
| 4 | 9 | 13 to 19 units |
| 5 | 6 | 11 to 16 units |
| 6 | 5 | 12 to 17 units |
| 7 | 1 | 4 to 6 units |

## Batch 1: small singles, plain roofs (easy)

hut, well, market, dairy, butcher, bakery, carpenter, tannery.

One hex or a small pair, a hall and a roof. Lean-to roofs (bakery, carpenter) already slope no more than 45 degrees. **?** carpenter and tannery: open work sheds and racks; thin posts get thickened to 0.6 mm, so check they still read. None expected to need an `OVERRIDES` entry. Do this batch first: it proves the routine on buildings that cannot go wrong in a new way.

## Batch 2: pits, camps and the farm (low and open)

lumber-camp, quarry, clay-pit, sand-pit, mine, charcoal-kiln, farm.

Low (about 12 to 13 mm tall) with props: carts and wheels (quarry, clay pit, sand pit), a pit head (mine), a stack (kiln), fences (farm). **?** the three pits and the quarry: wheels and spokes are thin (dropped or thickened, close-up the cart). **?** mine: the pit head frame may stand open over a shaft. No `OVERRIDES` entry is certain.

## Batch 3: houses and halls (two hexes, one hall each)

timber-house, brick-house, bank, inn, infirmary, embassy, alchemist, tailor.

Plain halls with chimneys. **OV?** tailor and alchemist: jettied upper floors stand out past the walls, and the tile is narrowest where its hexes meet, so they may need the town hall's `trim_across`. **?** infirmary and embassy: porches on thin columns (an open porch under a roof is an open undercroft in miniature). Timber-house and brick-house are the model for the rest of the batch; do them first.

## Batch 4: works and stores (chimneys, hoists, outside access)

smelter, brickworks, glassworks, blacksmith, weaver, brewery, winery, granary, warehouse.

Taller halls with lean-tos and chimneys. **OV** weaver: a stair up the outside wall, the same job as the town hall's stair. **OV?** granary: a ladder up the outside (thin; dropped or made a solid ramp), likely raised on posts. **OV?** warehouse: a hoist beam and a loading bay standing out over the yard. Brewery, winery, smelter, brickworks, glassworks and blacksmith are ordinary.

## Batch 5: mills, towers and big frames (hard geometry)

mill, sawmill, oil-derrick, steelworks, watchtower, barracks.

**OV?** mill and sawmill: a water wheel and a loading hoist over the race; the wheel must stand on its own wall (the built model's rule), and the mill's pier or race may be an open undercroft. **OV** oil-derrick: a tall lattice of thin legs over a four-hex tile (the built model needed a crown block to cap the legs); expect to merge the legs. **OV?** steelworks: 13 m tall on piers, four hexes. **OV** watchtower: the tallest at about 38 mm, with an outside stair. **OV?** barracks: piers and an outside stair.

## Batch 6: grand buildings (stairs, porches, canopies)

manor, guildhall, trading-house, rail-depot, shrine.

**OV** manor and guildhall: porch, columns and a stair each (and jettied floors on the guildhall), the town hall's problems again. **OV?** trading-house: the widest hall (about 14 m) with overhangs. **OV** rail-depot: crane, canopy over the platform and stairs; an open canopy is an open undercroft. **OV** shrine: a canopy on columns over nothing, one hex; the canopy has to be filled to a block with recesses, like the town hall's arcade.

## Batch 7: the cathedral (alone)

cathedral.

The hardest by far: four hexes, piers, buttresses and flying buttresses, a gallery. Flying buttresses are arches over nothing and cannot print as modelled. It needs its own `OVERRIDES` entry (**OV**) and probably two or three rounds with the designer on what to keep. Give it a session of its own, after the others, so the routine and the overrides are well worn by then.

**First try (29 Dec 2026):** drawn whole in `print_plain.py` (`cathedral-stone`, with `slot`, `spoke`, `spire` and `pinnacle`). All three spires, both round windows, the west door, chapels and pinnacles are kept; the flying buttresses are solid fins, windows are plain hollows (1 m of this model is under 1 mm in the print), spire tips are blunt. Approved as it is by the designer.
