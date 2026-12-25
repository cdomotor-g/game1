# The Concordia (VEH-18): look sheet and spec

![Bow, side and stern of The Concordia](concordia.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from her card's brief (`docs/art/prompts/vehicles.md`; she has no card picture yet), with the approved sheet of Gullwing as the layout; second drawing (the first had one bank of oars and her sail set). Left to right: bow, side (bow to the left), stern.

**Status: approved by the designer, 26 Dec 2026.**

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | A Roman war galley: long, low and heavy, three banks of oars a side, a bronze ram in front and a tall carved fan behind. |
| Size | Hull 20 m long with the ram and 4.2 m wide; 2.4 m from keel to rail amidships; 10 m from keel to masthead; 9.5 m across the oars. |
| Waterline | 1.0 m up from the bottom of the keel. Origin on the waterline, amidships. |
| Hull | Tarred black planks, a rust red strake and an ochre one under the rail, a painted eye on each bow. |
| Ram | Green old bronze, three fins one above another, just at the water. |
| Oars | Three banks a side, 14 oars in each, 84 in all, out of round leather-cuffed ports set in steps so no port is right above another. The upper oars longest. |
| Shields | 22 oval rust red shields with bronze bosses along each rail. |
| Mast and sail | One mast, one wide yard, the ochre sail rolled up tight along it: she is rowed. |
| Boarding bridge | A plank bridge standing upright against a post at the bow, an iron spike under its tip. |
| Stern | A carved fan of five curved feathers bending over the deck, a small ochre awning under it for the captain. |
| Steering | Two steering oars, one on each quarter, worked together. |
| Materials | Swatches in `docs/art/swatches/`: `timber`, `iron`, `canvas`. Tar black, rust red, ochre and green bronze from the card's brief. |
| Moving pieces | `oars-left-1` to `-3` and `oars-right-1` to `-3` (each bank sweeps, dips and lifts as one; a side can back water by itself, to turn her), `steer-left`, `steer-right`, `bridge`, `cargo`. Empties: `helm`, `drum` (where the beat comes from), `lantern-bow`, `lantern-stern`, `gangway`, `bow`, `stern`. |
| Weight | Near: 14,000 triangles at most and 1.25 MB, one 1024 px atlas. Far: a copy under 1,500 triangles on the same atlas, its oars three flat combs a side. |
| Print | 4.175 mm to the metre, as the ships: 84 mm. In a base that is the water; the oars a ribbed slab a side leaning into it; no rigging. |

## Slips in the sheet (the spec wins)

1. **Side**: two rows of ports are drawn and most of the third bank is missing. She has three rows of 14.
2. **Ends**: the oars are drawn as one bundle. They leave the hull at three heights.
3. **Bow**: the yard is drawn tilted. It hangs level.
4. **Stern**: from behind, the fan shows as a single post and the steering oars are missing. The fan is 1.2 m wide seen from behind; there is a steering oar on each side.

## Not in this model

The rowers, the marines, the wake.
