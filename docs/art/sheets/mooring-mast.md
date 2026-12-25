# Mooring mast: look sheet and spec

![Front, right side and back of the mooring mast](mooring-mast.png)

Drawn 25 Dec 2026 with Krea 3 (ElevenLabs), first drawing, from the approved railway signal sheet. Left to right: front, right side, back.

**Status: approved by the designer, 25 Dec 2026.**

## Spec

The spec wins over the sheet. It is where an airship ties up by its nose. A tied ship hangs just off the ground and swings to face the wind.

| Part | What it is |
| --- | --- |
| Shape | A four-legged timber tower leaning together to an iron cap, with a gallery, a turning iron arm that holds the ship's nose, a weather vane, a lantern and a windsock. |
| Size | 8 m to the iron cap, 10 m to the top of the vane. 3.8 m square at the foot. Gallery 2.8 m square, 5.0 m up. The cup's middle is 6.8 m up and 1.8 m out from the centre. |
| Fit | The Sweep's nose is 6.4 m above its skids and the Pilgrim's Patience's is 6.0 m, so they hang 0.4 m and 0.8 m off the ground. Both have a rope ladder. The same cup takes both. |
| Tower | Four heavy weathered posts, cross-braced, black iron straps and bolts, four low red brick footings. |
| Turning ring | A black iron ring that turns round the cap. The arm hangs from it, clear of the posts, and ends in an open rust-red cup wide as a barrel. |
| Winch | A hand winch between the front legs. Its rope runs up to the cup, and hauls a ship's nose in. |
| Ladder | Timber, up the back to the gallery. Rope handrail on posts. |
| Wind signs | Black iron arrow vane; brass lantern under it, lit at night; a striped ochre and rust-red windsock, 2 m long, which shows a player the wind before they fly. |
| Ground | 20 m clear all round, so an 18 m ship can swing. It stands outside the ring of buildings. |
| Materials | Swatches in `docs/art/swatches/`: `timber`, `iron`, `canvas`; brick, red paint, brass, cloth and rope tinted from the palette, `docs/art/palettes/mooring-mast.json`. |
| Moving pieces | `swivel` (ring, arm and cup), `winch-drum`, `haul-rope`, `vane`, `sock`. Empties: `cup` (where the nose goes, child of `swivel`), `lantern`. |

## Slips in the sheet (the spec wins)

1. **Arm**: it is bolted to two of the posts, so it could not turn, and the ring above it holds nothing. The arm hangs from the ring.
2. **Ladder**: at the front right corner in the side view and in the middle of the back in the back view. It is at the back.
3. **Winch rope**: ends behind the cup. It runs over a small wheel into it.
4. **Views**: all three are turned a little, so they are not true elevations.

## Not in this model

The ship, and the ropes that hold it down in a gale (EVT-43: a moored airship takes no damage).
