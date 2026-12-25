# Nine and the Drum (VEH-13): look sheet and spec

![Front, side and back of the sled, and one of the dogs](nine-and-the-drum.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from its own card plate (`docs/art/renders/vehicle-veh-13.png`), with the approved wagon sheet as the layout; second drawing (the first had no driver's handlebar from the side). Left to right: front, side, back, and one dog in harness.

**Status: approved by the designer, 26 Dec 2026.**

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | A freight sled, long and low, on two runners, with a rounded roped load and a tall handlebar at the back for the driver. |
| Size | Bed 2.4 m long (the sled look's `lengthM`) and 0.8 m wide; runners 3.2 m from the bow to the footboards. Top of the load 1.1 m, handlebar 1.45 m off the snow. |
| Runners | Two, of bent wood shod with iron, turned up at the front and joined there by a round bow. They run on 0.6 m behind the bed as footboards for the driver. |
| Bed | Planks on three pairs of short posts, lashed with rope. |
| Load | An ochre canvas bundle under a net of rope, and a rolled grey blanket in front. |
| Handlebar | Two uprights, a crossbar and a diagonal brace each side; a small iron lantern hanging from it. |
| Brake | An iron claw between the footboards, trodden down into the snow. |
| Dogs | Ten, as the card says: Drum out in front alone, four pairs in the traces behind her, one spare running loose. They wear the game's own sculpted husky (`docs/world/models/animals/husky.glb`), each with its own coat shade, in rust red harness. |
| Traces | One line from the bow down the middle of the team, a short tug from each harness to it. |
| Materials | Swatches in `docs/art/swatches/`: `timber`, `iron`, `canvas`. The harness is the game's leather. |
| Moving pieces | `sled`, `cargo-half`, `cargo-full`, `brake`, `lantern`; `harness` as its own small model, worn by each dog. Empties: `driver`, `hands`, `trace` (on the bow). |
| Weight | Under 10,000 triangles and 1 MB, one 1024 px atlas. The dogs are the game's. |
| Print | 20 mm to the metre: the sled 64 mm. One solid, handlebar at least 2 mm thick, no lantern, ropes raised on the load. The dogs are not printed. |

## Slips in the sheet (the spec wins)

1. **Side**: the load leans down to the front and is drawn short. It is 2.2 m long and level.
2. **Side**: the runner ends just behind the handlebar. It carries on 0.6 m, so the driver has somewhere to stand.
3. **Brake**: drawn hanging from the bed on a chain. It is hinged between the footboards.
4. **Front**: the bow is drawn as wide as the runners. Right; the rope to the dogs runs from its middle.

## Not in this model

The driver, the dogs' bodies, the snow.
