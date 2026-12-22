# Oil derrick: look sheet and spec

![Front, right side and back of the oil derrick](oil-derrick.png)

Drawn 22 Dec 2026 with Krea 3 (ElevenLabs), from a written spec, with the oil derrick's own card
(`docs/art/renders/tile-oil-derrick.png`) and the approved bakery sheet as the style and layout
references. Left to right: front, right side, back. First drawing.

**Status: approved** (22 Dec 2026, with the built models: "I think they are fine to wire in").

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A small one-storey plank engine house under a plain shingle shed roof, the ridge running front to back, plank door centred on the front gable, an iron stovepipe chimney on the far (back) gable. |
| Derrick | A tall four-legged timber lattice derrick of cross-braced posts, tapering to a small crown with a sheave, standing against the hut's right side and about four times the ridge height. Rope runs from the crown down to the ground. |
| Pump | A walking beam on an A-frame, its end rod going down into the oil pool. |
| Pool | A dark oil pool ringed with stones, black stains spreading across the ground. |
| Tanks | Two riveted iron storage tanks with domed lids and a ladder, inside a low brick bund, a barrel beside them. |
| Front | The door centred; the derrick rising behind the hut at the right; the pool at the front left; the tanks at the right. |
| Right side | The derrick at the middle; the tanks beyond; the walking beam at the near end. |
| Back | The chimney at the gable's peak; the derrick at the right; the tanks at the left. |
| Materials | `timber`, `shingle`, `iron`, `stone`, tar-black `ground` stain. |
| Plot | A rhombus of four cells; keep every part, the derrick's legs and the tanks inside it; floors laid at 5 cm or more. |

## Slips in the sheet (the spec wins)

1. **Right side**: drawn at a three-quarter angle with the hut's door on its side; the door is on the front gable only, the hut's ridge runs front to back.
2. **Front**: the hut is drawn sideways to the derrick, its door left of the middle (centre it); the oil pool and walking beam show only on the front and right.
3. **Back**: the oil pool does not show; Blender keeps it at the front left. The chimney stands on the back gable as specified.

## Where the built model differs

The built model is a four-legged iron derrick 12 m tall, two round iron tanks and a shed-roofed timber hut.
Make the hut gabled with `front: "gable"` and the door centred, give it a chimney with a `smoke_point`,
and keep the derrick, the tanks and the walking beam inside the tile.
