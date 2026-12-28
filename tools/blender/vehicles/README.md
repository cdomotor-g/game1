# Making a vehicle in Blender

How a vehicle gets its own textured model for the 3D world. The covered wagon is the first
(`../briefs/vehicle-1-wagon.md`), made by hand on 20 Dec 2026 so this page could be written
from what a vehicle needs. Follow it again for the next one (the cart, the sled, a ship).

A vehicle is a building that moves. Everything in `../GUIDE.md` holds (the look, the atlas,
the swatches, the palette, the previews) **except "one mesh"**: a vehicle is a few named
pieces, because the game turns some of them.

**Choose its age before you paint it**: a vehicle in daily use looks used, never factory new (`../WEATHERING.md`).

## The order, every time

1. **Spec and sheet.** `docs/art/sheets/<id>.md` and `.png`: front, side and back, drawn
   from the vehicle's own approved card plate. The designer approves the sheet first. No
   approved sheet, no model. The spec wins where the picture slips.
2. **Swatches.** Every material has a tiling swatch in `docs/art/swatches/` before modelling
   starts; if none fits, draw it first.
3. **Palette.** Boxes in `docs/art/palettes/regions.json`, then
   `python3 tools/blender/sheet_palette.py <id>`.
4. **One vehicle.** Build it, render the previews, send the contact sheet, and stop.
5. **Wire in** only after the designer approves the previews (below).

## Which way it faces

The game builds every vehicle facing +z with **the front of its bed at z = 0** and the body
running back to z = -length (`docs/js/vehicleform.js`, `wagonBody`). The team stands in
front of z = 0. So in Blender:

- metres, true size from the spec;
- the wheels standing on Z = 0, the body centred on X;
- facing Blender -Y (glTF +Z), **the front edge of the bed at Y = 0** and the back at
  Y = +length. The pole or shafts reach forward into -Y.

## The named pieces

Separate objects, each with its **origin on its pivot**, so the game can turn them in
place. Names are exact; the game finds them by name.

| Name | What it is | Pivot (its origin) | How the game moves it |
| --- | --- | --- | --- |
| `body` | Everything that does not move: bed, sides, tilt, bench, barrel, tailgate, lantern | anywhere (leave it at the world origin) | never on its own |
| `wheel_FL`, `wheel_FR`, `wheel_RL`, `wheel_RR` | One whole wheel each: hub, spokes, felloe, tyre | **the centre of the hub, on the axle line** | spins about its own X axis (Blender X = glTF X), forward roll positive |
| `front_axle` | The front axle, its bolster and the hounds | **the kingpin**: straight above the front axle's centre | turns about Z (glTF Y) to steer; `wheel_FL`, `wheel_FR` and `pole` are its **children** |
| `pole` (or `shafts`) | The pole and its crossbar | **its root**, where it pins to the front axle | swings up and down about X: down to rest on the ground, level when hitched |

Give each wheel a custom property `r`: its radius in metres. It goes out as glTF `extras`
(export with `export_extras=True`), and the game uses it to roll the wheel at the right
speed (`VehicleForm.animate` reads `userData.r`). A cart or anything with two wheels has
`wheel_L` and `wheel_R`.

**Empty nodes** (plain axes, no mesh) mark where things go. The game reads their positions;
the model never holds the things themselves.

| Empty | Where | What the game puts there |
| --- | --- | --- |
| `hitch` | the middle of the crossbar, at the height of a horse's chest when the pole is level | the team's traces |
| `hitch_L`, `hitch_R` | the two ends of the crossbar | one horse each side of the pole |
| `seat` | the middle of the driver's bench, on its top face | the driver, sitting |
| `cargo` | the middle of the bed floor, on its top face | the load (sacks, crates) |
| `light` | inside the lantern | a small warm light at night |

A steam engine is a vehicle with more of them (`train_kit.py`; in `docs/world/models/vehicles/`):

| Piece or empty | What it is | How the game moves it |
| --- | --- | --- |
| `rod_side_L/R` | The bar joining the big wheels | goes round with the crank pin, always level |
| `rod_main_L/R`, `piston_L/R` | The connecting rod; the piston rod and its crosshead | the piston slides, the rod joins it to the pin (`docs/js/steam.js`); the right side runs a quarter turn after the left |
| `smoke`, `steam_L/R`, `whistle` | Empties: the chimney, the cylinder cocks, the whistle | the puffs, four to a turn of the wheels |
| `backhead`, `eye`, `lean` | Empties: the boiler's back, where the driver looks from, and where they lean out | the cab fittings (`cab-fittings.glb`, one set for every engine: dials, levers, fire door, water glass) and the driver's views (`docs/js/drive.js`) |

Empties have no size in the file and cost nothing. Add one wherever the game might later
want a person or a thing; a missing empty is a later round trip.

## The file

- **One 1024 px atlas** (JPEG, quality 74) for every piece, built from the painted swatches,
  tinted to the vehicle's palette (`docs/art/swatches/README.md`). Two materials at most:
  the atlas, and a cutout (`MASK`, cutoff 0.5) only if something needs ragged edges.
  Never a blended material.
- The spokes, felloes and tyres are real geometry, not a picture on a disc: a wheel is seen
  from every side and turning.
- **Budget: under 10,000 triangles and under 1 MB.** Four wheels of twelve spokes are most
  of it; keep spokes to 6 sides and the tyre to 32 segments.
- No skeleton and no clips: the game turns the named pieces itself.
- The script is plain Python (`bpy` + `numpy`): `tools/blender/vehicles/build_<id>.py`,
  writing `docs/world/models/vehicles/<id>.glb` itself, so the model is a diff, not a
  binary.
- Check after export: every name in the tables above is in the file, each wheel's origin is
  on its axle (within 1 cm), each wheel has `r` within 2 cm of its true radius, the front
  wheels and the pole are children of `front_axle`, and the file is under budget. Print it
  in the report. (A check tool joins `tools/` when the first vehicle is wired in.)

## Previews (send them back with the report)

Render `tools/blender/vehicles/previews/<id>-*.png` and put them in one contact sheet
(`python3 tools/blender/contact_sheet.py`):

1. front, right side, back and front three-quarter, at rest, beside the look sheet;
2. **the moving pieces moved**: the wheels each turned 15 degrees from rest, the front axle
   steered 25 degrees left, the pole lifted level;
3. **the empties shown**: a small bright marker at each one (red for the hitch points, blue
   for the seat, green for the cargo, yellow for the light), labelled;
4. a close-up of one wheel and of whatever the spec cares most about (the wagon's laced
   tilt and its brake);
5. a person (`assets/models/quaternius-universal-people/peasant-man.glb`, 1.75 m) standing
   beside it, so the size can be judged.

Copy the sheet to `/mnt/project-files/game1-look-mockups/vehicles/` if that folder is there,
and report the triangle count and file size.

## Wire it in (only after the designer approves the previews)

The game does not yet swap a sculpted vehicle in for the built one: `vehicleform.js` swaps
only the team animals. Wiring in the first vehicle is its own piece of work, done once:

1. `data/components.json`: a `vehicleModel.heroes` block like `buildingModel.heroes`, naming
   the file and the look it is worn by (`townLife.traffic.looks.caravan`).
2. `docs/js/vehicleform.js`: build the built vehicle as now, fetch the file, and when it
   arrives swap it in, mapping the named wheels into `wheels` (with `userData.r` from
   `extras`), turning `front_axle` on curves, levelling `pole` when a team is hitched and
   placing the team, driver and load at the empties. `?sculpt=off` keeps the built one.
3. A check in `tools/` (the list under *The file*), run in CI.
4. `node tools/vehicle-proof.mjs` and look at it. Push straight to `main`, no pull request.
