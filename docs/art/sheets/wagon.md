# Covered wagon: look sheet and spec

![Front, right side and back of the covered wagon](wagon.png)

Drawn 20 Dec 2026 with Krea 3 (ElevenLabs), from a written spec, with its own approved card plate
as the reference: VEH-07, *The Dunhaven Column*, whose lead wagon this is. Left to right: front,
right side, back. First drawing. The first vehicle through the look-sheet process, made by hand so
the pipeline learns what a vehicle needs.

It is the wagon of the **caravan** mode (`data/transport.json`, look `caravan`): the three caravan
cards (VEH-07 to VEH-09) and every caravan on the road in the 3D world. The world draws three of
them in a row behind a pair of the town's own horses each.

**Status: approved by the designer on 20 Dec 2026, as drawn, with rounded hoops (slip 5).**

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A four-wheeled covered freight wagon, empty and unhitched. A long open box bed of weathered planks with low plank sides, iron straps at the corners and along the sides, on two axles. |
| Size | Bed 3.4 m long and 1.6 m wide (the caravan look's `lengthM`); top of the tilt about 2.7 m off the ground. Rear wheels 1.3 m across, front wheels 1.0 m. |
| Wheels | Four wooden wheels, turned hubs, twelve spokes, dark iron tyres. The front pair clearly smaller than the rear. |
| Tilt | Pale unbleached canvas over five curved wooden hoops, laced down to the bed sides with rope. Front and back openings drawn half closed, the dark inside showing. |
| Front | A plank driver's bench across the front under the tilt, a footboard below it. A straight wooden pole 2.6 m long runs forward from the front axle, its tip resting on the ground, with a crossbar near its root for a pair of horses. |
| Right side | A wooden brake lever standing beside the bench, a rod running back to a brake block against the right rear wheel. A small water barrel strapped to the bed side between the wheels. |
| Back | A hinged plank tailgate held up by two chains; a lantern hanging from the rearmost hoop; a bucket hanging below the tailgate. |
| Left side | Plain: the laced tilt, the iron straps and the wheels. Nothing hangs there. |
| Ground | A little bare earth and grass under the wheels; no ground patch goes with the model. |
| Materials | Swatches in `docs/art/swatches/`: `timber` for the bed, wheels and hoops, `iron` for tyres, straps and chains, `canvas` for the tilt. Palette `docs/art/palettes/wagon.json`. |

## Slips in the sheet (the spec wins)

1. **Side**: the bed is drawn short for its wheels (about two rear wheels long). Blender makes it 3.4 m, about two and a half.
2. **Side**: the brake block on the rear wheel is not drawn; the lever stands by the front wheel. Blender adds the rod and the block.
3. **Side**: the bucket under the tailgate does not show. It hangs there.
4. **Front**: the water barrel on the right side does not show at the left edge. It is small and low; either is fine.
5. **Side**: the tilt is drawn square on top. It is round over curved hoops, as the front and back views show (the designer, 20 Dec 2026).

## Where the built model differs

The built wagon (`docs/js/vehicleform.js`, `vehicleModel.wagon`) has smaller wheels (0.72 m and
0.96 m), four hoops and no bench details, barrel, brake, lantern or bucket. The sculpted model
follows this sheet; the built one stays as the fallback.

## Next

The Blender brief is `tools/blender/briefs/vehicle-1-wagon.md`, and the method for every
vehicle is `tools/blender/vehicles/README.md`.
