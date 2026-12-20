# Blender brief: vehicle 1. The covered wagon (the caravan's wagon)

The first vehicle with its own model. One model, built, previewed and stopped for the
designer's look. The designer approved its look sheet on 20 Dec 2026, as drawn.

**Start only after the Forge Wight re-texture is finished**: it uses the same Blender session.

## Read first

1. **`tools/blender/vehicles/README.md`, all of it.** It is the method; this brief fills it
   in.
2. `tools/blender/GUIDE.md`, *What makes it look right*, *Rules for the file* (all but "one
   mesh") and *Colours and swatches from the look sheet*.
3. The spec and sheet: `docs/art/sheets/wagon.md` and `wagon.png`. **The spec wins where the
   picture slips**; it lists five slips.
4. The card it comes from: VEH-07, *The Dunhaven Column* (`docs/art/renders/vehicle-veh-07.png`).

## Fit first

| | |
| --- | --- |
| Faces | Blender -Y (glTF +Z), front edge of the bed at Y = 0, back at Y = +3.4 |
| Bed | 3.4 m long, 1.6 m wide, low plank sides |
| Top of the tilt | about 2.7 m off the ground |
| Wheels | rear 1.3 m across (`r` 0.65), front 1.0 m (`r` 0.50); twelve spokes, turned hubs, iron tyres |
| Front axle | under the front quarter of the bed, small enough that the front wheels turn under it |
| Pole | 2.6 m, pinned at the front axle, a crossbar about 0.5 m from its root; at rest its tip on the ground |
| Output | `docs/world/models/vehicles/wagon.glb`, from `tools/blender/vehicles/build_wagon.py` |
| Budget | under 10,000 triangles, under 1 MB |

## The pieces

- `body`: the bed, sides, iron straps, the five hoops, the tilt, the lacing, the bench and
  footboard, the brake lever, rod and block, the barrel, the tailgate and its chains, the
  lantern, the bucket.
- `wheel_FL`, `wheel_FR`, `wheel_RL`, `wheel_RR`, each with `r`.
- `front_axle`, parent of `wheel_FL`, `wheel_FR` and `pole`.
- `pole`, with its crossbar.
- Empties: `hitch`, `hitch_L`, `hitch_R` on the crossbar; `seat` on the bench; `cargo` on
  the bed floor; `light` in the lantern.

## The look

- **Rounded hoops** (the designer, 20 Dec 2026): five curved hoops, the canvas drawn over
  them in a round arch, as the front and back views show. The side view draws the top square;
  ignore that.
- The canvas sags a little between the hoops and is laced to the bed sides with rope. The
  front and back openings are half closed, drawn back to each side, the inside dark.
- The brake: a wooden lever standing beside the bench on the right, a rod back to a block
  against the right rear wheel's tyre.
- The barrel is strapped to the right side between the wheels; the left side is plain.
- The bucket hangs under the tailgate; the lantern from the rearmost hoop.

## Swatches and palette

| Material | Swatch | Palette (`docs/art/palettes/wagon.json`) |
| --- | --- | --- |
| Tilt | `canvas` | `canvas` |
| Bed, wheels, hoops, pole, bench, barrel, tailgate, bucket | `timber` | `timber` |
| Tyres, straps, chains, hub bands, brake rod, lantern | `iron` | `iron` |
| Rope lacing | `canvas`, darker | `timber` light |

The canvas swatch's weave is open at full size: scale it so one swatch covers about a metre
of tilt. Check the textured wagon's lightness against the sheet before you render: the
canvas is a warm oatmeal there, not white.

## Previews

As `tools/blender/vehicles/README.md` says: the four views at rest beside the sheet; the
wheels turned, the front axle steered 25 degrees left and the pole level; the empties marked
and labelled; a close-up of a wheel and of the laced tilt and brake; a person standing
beside it. One contact sheet, copied to `/mnt/project-files/game1-look-mockups/vehicles/`.
Report the triangle count, the file size and the checks.

Then **stop**. Wiring it into the game is a separate step, after the designer approves.
