# The Pilgrim's Patience (VEH-16): look sheet and spec

![Front, side and back of The Pilgrim's Patience](pilgrims-patience.png)

Drawn 25 Dec 2026 with Krea 3 (ElevenLabs), first drawing, from its own card plate (`docs/art/renders/vehicle-veh-16.png`). Left to right: front, side (nose to the left), back.

**Status: approved by the designer, 25 Dec 2026.**

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | A passenger airship: a long pointed gas bag under a rope net, with a wicker gondola slung close beneath it and one propeller on a swinging outrigger at the stern. |
| Size | 18 m from nose to tail (`components.json` `lengthM`). Gas bag 4.4 m across. Gondola 11 m long, 2.4 m wide, 2.4 m high, with room to stand. 1 m of rope between them, 0.4 m of skid below. 8.2 m from the skids to the top; the nose is 6.0 m above the skids. |
| Gas bag | Ochre varnished silk, a diamond net of tarred rope, a rope band along its waist, four rust-red leather straps a side. |
| Nose | A black iron cone with a ring in it, which goes into the cup of the mooring mast. Plain iron cap at the tail. |
| Gondola | Honey-brown wicker in a weathered timber frame with iron straps, open window bays, a cargo doorway in the middle of each side with mail sacks and a red chest. |
| Helm | Inside the front bay, under the roof: a ship's wheel facing forward and three brass levers beside it (engine, gas valve, ballast). The player stands here and looks out of the bow window. The card's own wheel stays in the stern bay. |
| Engine | A small charcoal stove in the stern bay, its iron pipe out at the back corner (1 charcoal a hex). |
| Outrigger | A timber boom on an iron pivot at the stern, carrying the two-bladed rust-red propeller, 1.8 m across. Two ropes from a small winch drum swing it 35 degrees to either side: that is how the ship steers. It has no rudder, as on the card. |
| Under it | Two timber landing skids, 5 m long; a row of canvas sandbags along each lower rail; a brass lantern under the bow; a rope ladder from the doorway. |
| Materials | Swatches in `docs/art/swatches/`: `timber`, `iron`, `canvas`; ochre silk, wicker, rope and rust-red leather tinted from the palette, `docs/art/palettes/pilgrims-patience.json`. |
| Moving pieces | `propeller` (child of `outrigger`), `outrigger`, `wheel`, `lever-engine`, `lever-gas`, `lever-ballast`, `winch-drum`, `steer-rope-l`, `steer-rope-r`, `sandbag-1` to `sandbag-8`, `rope-ladder`. Empties: `helm` (where the player stands), `nose` (the ring), `door`, `lantern`, `pipe` (smoke), `boom-eye` (child of `outrigger`, where the steering ropes end). |

## Slips in the sheet (the spec wins)

1. **Wheel**: drawn standing on the gondola's roof. It is inside the front bay, where the player stands.
2. **Too deep**: the gondola is drawn about 3.3 m high and 3.4 m wide on 1.9 m of rope, which would make the ship over 10 m tall and too big for its hangar. The sizes above hold.
3. **Outrigger**: drawn as two fixed poles. It is one boom that swings on its pivot.
4. **Stove pipe**: on the back view only. It is there from the side as well.
5. **Rope ends**: a few stop in mid-air under the bag. Every rope runs from the net to a turnbuckle on the gondola.

## Not in this model

The people on the plate. Smoke, and the ship's own movement, are the game's.
