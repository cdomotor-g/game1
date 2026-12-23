# Blender brief: vehicles 2. Three locomotives (Reach Flyer, Steppe Hauler, Old Smoke)

Batch log `docs/art/batches/vehicles-2.md`. Look sheets approved by the designer, 24 Dec 2026 (Status line of each spec). One locomotive at a time.

## Read first

1. `tools/blender/vehicles/README.md` (the method; a train adapts the wagon's pieces below).
2. `tools/blender/GUIDE.md`, `tools/blender/vehicles/build_wagon.py` (the working example).
3. Each spec and sheet: `docs/art/sheets/{reach-flyer,steppe-hauler,old-smoke}.md`. The spec wins
   where the picture slips; each lists its slips.
4. Palettes `docs/art/palettes/<id>.json`: iron, timber, paint (rust/slate), brass, ground.
   No new swatch: `iron` and `timber` exist; paint and brass are tints of `iron`.

## Fit first

| | Reach Flyer | Steppe Hauler | Old Smoke |
| --- | --- | --- | --- |
| Faces | Blender -Y (glTF +Z), front of the engine at Y = 0, tender running back to +Y | same | same |
| Gauge | 1.435 m, rail head on Z = 0 | same | same |
| Length (engine + tender) | about 14 m | about 17 m | about 9 m |
| Chimney top | 3.6 m | 3.9 m | 3.5 m |
| Drivers | 3 a side, 1.7 m across | 3 a side, 1.4 m | 1 a side, 1.3 m |
| Leading wheels | bogie, 2 a side, 0.8 m | pony, 2 a side, 0.8 m | 1 a side, 0.7 m, ahead of the driver |
| Trailing wheels | none | none | 1 a side, 0.7 m, under the cab |
| Wheels a side, front to back (engine) | 2 small, 3 big (4-6-0) | 2 small, 3 big (4-6-0) | 1 small, 1 big, 1 small (2-2-2) |
| Tender wheels | 0.9 m | 0.9 m | 0.7 m |
| Output | `staged/reach-flyer.glb` | `staged/steppe-hauler.glb` | `staged/old-smoke.glb` |
| Budget | under 10,000 triangles, under 1 MB each | | |

Script per vehicle: `tools/blender/vehicles/build_<id_with_underscores>.py`, writing
`tools/blender/vehicles/staged/<id>.glb` (until wired in).

## The pieces

- `body`: boiler, domes, chimney, cab, frames, cylinders, cowcatcher, tender, buffers, lamps,
  ladders, coal. Rods and valve gear sit in `body` (the game does not move them yet).
- `wheel_<n>` for every wheel, origin on the axle centre, custom property `r` (metres); the
  game spins them. Name drivers `wheel_D1_L`, `wheel_D1_R` ..., leading `wheel_F1_L` ..., trailing
  `wheel_R1_L` ... (Old Smoke, under the cab), tender `wheel_T1_L` ...
- Empties: `hitch_front` (front buffer beam), `hitch_back` (tender rear coupling), `seat` (the
  driver's place in the cab, on the floor), `cargo` (centre of the coal, on its top),
  `smoke` (the chimney's mouth), `light` (in the headlamp).
- Detail at least that of the wagon: rivets or straps, lamps, brass fittings, boarded coal.

## Do not

Model the water tower, trucks, coaches or the engineer. Never a blended material. Check every
name, wheel `r`, origin on the axle (1 cm), budget; print it in the report.
