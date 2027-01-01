# Building models

Every building in the game as a solid. The model is used in two places:

- **On screen.** The 3D world (`docs/world/`) stands each building up as this model, painted in the house washes and outlined in soot. A building may instead wear a more realistic sculpted model on screen (a free CC0 model, painted with the game's own surfaces), the way the animals do; it keeps this model's tile, size and door. What prints is the building's **Blender model made printable** (below); a building with no Blender model prints as this built model.
- **On the table.** A 3D printer prints the `.stl` in `buildings/` to stand on the building's own tile. The base is the tile's own hexes, so the model sits exactly on the tile.

**To download the files, open `index.html`** (on the site: `models/index.html`, also in the explorer's page list): one tap per building. `proof.html` shows them all drawn on one page.

## Where a model comes from

Nothing here is drawn by hand. Each building lists its **parts** in its own record (`data/buildings.json`, the `model` field): a hall with a roof, a tower, a round kiln, a heap, a tree, a wheel, a fence, rows of vines. How each part is made is `data/components.json buildingModel`: the storey height, the roof pitch, the door and window shapes, and the materials. `docs/js/buildingform.js` turns the parts into solids, and `node tools/build-models.mjs` writes the files.

How big a model is comes from the building's tile, never from the building. The footprint is the tile's cells (`tools/lib/tiles.mjs`), and one cell is `buildingModel.cellM` stage metres on screen and one world hex (16.7 mm) when printed. That is about 2 mm to the metre: a hut stands about 12 mm tall and the town hall about 31 mm.

## The base

Every model stands on a base that is its tile's own hexes: one for a hut, two for a smithy, three or four for the big works. It is 3 mm thick. The bottom 0.6 mm stands straight up, which hides the little squash of the first layers; above that each outside edge leans in a touch (0.35 mm), so the top of the base is slightly smaller than the bottom. Where two hexes meet the edge does not lean, so the hexes join flush. The base's top is where the building stands, and its bottom still stops short of the printed tile's edge. All the numbers are `data/components.json buildingModel.print`.

**The building's name is cut into the underside**, so a piece says what it is when you turn it over. It is cut in, never raised (raised letters would hold the base off the bed), and it reads the right way round from beneath. Cut letters on the bed face print cleanly: each letter is a gap in the first layers and its roof is a bridge one stroke wide, the shortest span a printer makes. The name is set as large as the base holds, up to 4.5 mm a letter: the full name where it fits, else the short word the tile prints; on one line or two, and a long word broken with a hyphen only when that sets it much larger. The letters are a plain stroke font in `tools/lib/stroke-font.mjs`. `build-models` fails a name that will not set at 2.4 mm.

## A Blender building's STL is made from its Blender model

**An STL is a required part of every Blender building job.** A building is not finished until `docs/models/buildings/<id>.stl` has been made from its Blender model by `tools/blender/print_solid.py`, has passed that script's own checks, and has been looked at on a **preview sheet**. The script turns the hero model into one simplified solid (thin sheets dropped, thin parts thickened to 0.6 mm, every overhang leaning no more than 45 degrees, the name cut under the base) standing on the tile's own base, and it reads every number from the repository. Its notes, at the top of the file, say what it does in order.

```bash
blender --background --python tools/blender/print_solid.py -- <id> --report docs/models/buildings/blender/<id>.report.json
```

- **It passes** when the printed `PRINT_REPORT` says `ok`: one watertight piece, nothing off the tile, no sheet of no thickness, nothing in mid-air, standing on the bed. A report with `ok` false is a failed building, not a note to write; change the model or its `OVERRIDES` entry and run it again.
- **The preview sheet** (`tools/blender/print_sheet.py`, joined by `print_sheet_compose.py`) goes to `docs/models/buildings/blender/<id>-sheet.jpg`: the game model, the old STL, the new STL, and a close-up of anything special (a stair, an arcade, a roof edge, the name underneath).
- **Needs its own `OVERRIDES` entry** (in `print_solid.py`, keyed by the hero model's id) any building the general rules cannot read off the mesh: a **long outside stair** (a stair up the outside wall is rebuilt as a solid ramp with its parapet), an **open undercroft or arcade** (a floor hung over nothing cannot print, so it becomes one block with arch recesses cut back in), eaves or galleries that stand out past the walls over the tile's notch, a building on stilts or piers. Look at the sheet; if a part of the model is missing, floating or lumpy, that is the sign. The town hall's entry is the worked example.
- **Lumpy or crumbly?** Draw it: give the building an entry in `tools/blender/print_plain.py` (`"leave": ALL` leaves the whole game model out, and `solids` draws walls, roof courses, doors, windows and chimneys from that file's helpers at the model's own sizes). Nothing thinner than about 0.3 m (0.6 mm printed), and nothing past the tile's waist (about 2.1 m either side of the middle where two hexes meet), or it is sliced off. This is the normal way from batch 2 on.
- **Approved** by the designer from the sheet, the new STL is moved over today's `docs/models/buildings/<id>.stl`. `node tools/build-models.mjs` **keeps** it: an STL whose header carries the `print_solid.py` mark is never overwritten, `--check` never calls it stale, and `buildings/index.js` reports its own height and triangles. The built model still stands for the interior and the fallback on screen, and `build-models` still checks it.
- **Not converted yet** means `build-models` still writes the STL it builds from the parts, exactly as before.

The print and the screen are no longer kept apart for a Blender building: its screen model and its print come from the same Blender model. All 45 of the first Blender buildings are converted (29 Dec 2026), and nobody has printed one yet; how each batch went: `stl-batches.md`.

## The railway pieces

`railway/` holds the prints of the station, the railway signal (a post that lies on its back, and a base its peg goes into) and the buffer stop, and of the five carriages and wagons (the goods truck empty, with its four loads as pieces that lie in it). They are scenery, so they have no tile and no card, and `build-models` does not make them: they come from the Blender models in `tools/blender/railway/` (`print/`, with a report each). The station is at the town's scale (2.0875 mm to the metre); all the others are at twice that (4.175), being too thin to print at the town's. Each file here is a copy of the one in `print/`, and `node tools/check-vehicles.mjs` fails when the two differ.

## The airships and their field

`airfield/` holds the prints of both airships, the mooring mast and the hangar, all four at the town's own scale (4.175 mm to the metre), so either ship goes in through the hangar's open doors. They are made by `tools/blender/airships/` and copied from its `print/` folder; `node tools/check-airfield.mjs` fails a copy that has gone stale. The thinnest rigging is left off, and nobody has printed them yet.

## The ships and boats

`ships/` holds the prints of Gullwing, the Saltreach Pride, the Ember Coast Trader, the Red Lantern, the Carrion Queen (thin rigging: print her with care) and the river barge, at the airships' scale (4.175 mm to the metre). Each floats in a slab of water, sails are slabs braced to their masts, and ropes and ladders are left off. They are made by `tools/blender/ships/ship_print.py` and copied from its `print/` folder; `node tools/check-vehicles.mjs` fails a copy that has gone stale. Nobody has printed them yet.

`boats/` holds the print of the fishing boat, Old Tunny, at the same scale: 29 mm long, afloat in her slab of water, open as she is on the water, with thin webs under her sail; the rod, oars and ropes are left off. It is made by `tools/blender/boats/boat_print.py`.

## Printing with no supports

Every model prints straight off the bed with no supports. This is checked, not hoped for: `build-models` fails a building that breaks any of these rules.

- **Nothing leans out more than 45 degrees over nothing.** Roofs are pitched at 45 degrees and have no eaves. Doors have pointed heads. Windows are diamonds. A water wheel is an octagon standing on a flat side. A tree's crown slopes out of its trunk at 45 degrees.
- **Nothing starts in mid-air.** Every part rests on the bed or on another part. A chimney stands inside its roof, and a bollard stands on its quay.
- **Nothing is thinner than 0.6 mm** once scaled, so fences, posts and crenels survive the nozzle.
- **Nothing leaves the tile**, nor hangs over the notch where two of its hexes meet: a wall whose corners stand on two hexes can still span the gap between them, and that is checked too.
- **A post's top is never loose.** Where legs or posts meet at the top (a derrick, a well, a crane, a headframe) a **crown** block caps them. It is sunk into the leg tops, its underside tapering down inside the legs, and barely wider than the legs, so on a filament printer it hangs out by under a tenth of a millimetre. A water wheel stands against its own wall, not on its own.

Each part is a convex solid. A model is several solids that overlap, and every slicer (PrusaSlicer, Cura, Bambu Studio, Orca) prints them as one piece. A resin printer prints them as they are.

If a building fails, change its parts. Never add supports.

## Inside

On screen you can walk into a building through its door. The room is **the building's own body made hollow**: its first hall or tower with a door, at its own size, in its own wall material, under its own roof (or the floor above, if it has storeys), with its own windows letting light in on the inside. Nothing about a room is drawn by hand.

What stands in the room is read off what the building **holds**, the same holdings that decide how big its tile is (`data/buildingtiles.json`, the ground model):

- a **bed** for each housed worker, a **bunk** for every two of a garrison,
- a **bench** for each worker slot,
- a **pen** for every two animals,
- a stack of **crates** for every 300 kg of storage.

The pieces, their sizes and the clear floor kept in front of a door are `data/components.json buildingModel.interior`. Pieces go against the walls first and then in the middle of the room, with room to walk round them.

At a building whose yard is `yard` or `works` (the trade needs open ground), a bench or a pen the room cannot take stands out in the yard. At a `walls` building everything must go in, and a bed, a bunk or a crate never goes outside. `build-models` fails a room that cannot hold what its building holds, and `validate-data` fails a holding that no piece of furniture stands for.

**The printed model stays solid, a Blender building's included.** An interior never goes into an STL. The interior is on screen only: `build-models` checks it and lists each room in `buildings/index.js`, and never writes it into an STL. `proof.html` shows every room from above with its roof off.

## Surfaces on screen

On screen every material carries a texture: brick courses, dressed stone, boards with their grain, plaster, thatch, roof tiles, slates, earth, leaves, sheet iron, water and cloth. Nothing is downloaded for it. `docs/js/surfaces.js` draws each one in the page as the world loads, in the plates' own manner (a soot pen line on every joint, a thin blooming wash, hatching where it turns dark), and lays a relief from the same drawing so joints catch the sun. Each is wrapped round every face at its true size, so a brick is a brick's size on every building.

What each material's surface is, and how big one brick, board or slate is, is `data/components.json buildingModel.surfaces`. How much the screen draws is `buildingModel.detail`: three levels (low, normal, high) and an **auto** that starts at normal and steps down on a slow machine. The reader picks one from the world's top bar, and the pick is kept in their browser. Far off, a surface is drawn from its own average, which `surfaces.js` holds to the material's wash, so a town keeps its colours as you walk away from it; `tools/check-world.mjs` checks that.

The printed model has no texture: a player paints it, or does not.

## The University and the Library

Both prints are in `buildings/` with the others, each on its three-hex tile (32 by 32 mm; 20 and 22 mm tall). `tools/blender/print_plain.py` draws them in plain shapes: weathervanes, glazing bars and louvres are left out, clock hands become a pin, and the open book on the dome is thickened. Nobody has printed them yet.

![The University's print](buildings/blender/university-sheet.jpg)
![The Library's print](buildings/blender/library-sheet.jpg)

## The middle castle

`castle/` holds the print of the middle castle (P-121), at the town's scale (2.0875 mm to the metre): 103 mm square with its ditch and bank, and 54 mm to the top of its tall tower. It is scenery, so it has no tile. The flags, the portcullis and the drawbridge's chains are left off, being too thin, and the ditch is crossed by solid ground. It is made by `tools/blender/castle_print.py`. The rooms are not in it. Nobody has printed it yet.

## The ruined castle

`ruin/` holds the print of the ruined castle (P-128), at the town's scale (2.0875 mm to the metre): 78 mm square and 36 mm to the top of its broken stair tower. It is scenery, so it has no tile. The ivy, the grass and the thinnest rafters are left off, being too thin, the broken floors are filled so that nothing hangs in the air, and the cellar is solid. It is made by `tools/blender/ruin_print.py`. Nobody has printed it yet.

![The ruined castle's print](ruin/ruin-sheet.jpg)

## The Labyrinth

`labyrinth/` holds the gate in its hill and the seven room tiles (P-120), all at twice the town's scale (4.175 mm to the metre) so that they go together. The gate is 102 by 71 mm and 34 mm tall. A room is 21 mm square and 12 mm tall. The round chamber is 63 mm square, three rooms by three.

![Printed pieces laid as a maze](labyrinth/labyrinth-sheet.jpg)

- **The rooms are the exception to "an interior never goes into an STL"**: here the rooms are the thing. They have no ceilings, their walls are two metres high instead of three, and every doorway is in the middle of its side, so any side meets any other. The stair stays level.
- **For the fifteen tiles of the rule**, print 5 turns, 4 three-ways, 3 passages (one plain, one with the fallen wall, one stair), 2 dead ends and the chamber.
- **Draw them from a bag.** Each has its name under it, so a pile face down would give the maze away. The chamber will not go in a bag: a coin among the last four stands for it.
- **Left off the gate**: the bronze door leaves (the doorway is a recess with a line down it) and what is thinner than 0.6 mm.

They are made by `tools/blender/labyrinth_print.py`. For bigger rooms, scale every piece by the same amount in the printer's own program. Nobody has printed them yet, and nobody has laid the chamber on a table to see how often it finds no room.

## The medals

`medals/` holds a print for each of the 24 medals (P-126) in each metal it comes in, 60 in all: the metal is told by the border, beads for bronze, rope for silver, a wreath for gold. Each is 46 mm across, 53 mm with its loop, and under 6 mm thick.

- **Print it flat on its back.** Its sides are upright and nothing hangs over, so it needs no supports. Thin layers (0.12 mm) show the picture best.
- **Colour it** by the plastic you print it in, and thread a ribbon through the loop, which has a hole 4.6 mm across.
- What stands highest is pressed down a little from the picture in the game, and the finest lines are made wider, so that a printer can lay them and a pocket cannot snap them.

They are made by `tools/medals/prints.py`, which needs Python with numpy and Pillow and the two small C files beside it. `tools/check-medals.mjs` proves every one is a closed solid. Nobody has printed one yet.
