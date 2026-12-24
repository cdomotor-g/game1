# Railway signal: look sheet and spec

![Front, right side and back of the railway signal](railway-signal.png)

Drawn 25 Dec 2026 with Krea 3 (ElevenLabs), from the written spec, with the approved rail depot
sheet as the style reference. Left to right: front, right side, back. First drawing.

**Status: approved by the designer, 25 Dec 2026** (model and STL; brief `tools/blender/briefs/railway-1.md`).

It is scenery: one stands beside the line where it leaves the town, and its arm drops to let a
train by. It changes no rule.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A semaphore signal: a tall square timber post with one arm at the top. |
| Size | Post 5.5 m high, 0.25 m square, tapering a little. Arm 1.4 m long, 0.3 m deep. |
| Arm | A flat wooden board, red with one white band near its outer end, reaching out to the viewer's left on the front. The back of the arm is white with one black band. Level means stop; dropped 45 degrees means go. |
| Lamp | A small iron lamp on the post beside the arm's root, behind a pair of round glasses, red over green, that swing with the arm. |
| Ladder | A narrow iron ladder up the back of the post to a small foot plate. |
| Top | A turned iron finial. |
| Base | The post's foot in a square brick base 0.8 m across, with one iron lever and a wire up to the arm. |
| Pieces | Blender names two: `body` (everything still) and `arm` (the arm with its glasses), its origin on the arm's pivot, so the game can drop it. An empty `light` at the lamp. |
| Materials | Swatches `timber`, `iron`, `brick`; red and white paint tinted from the palette. |

## Slips in the sheet (the spec wins)

- The foot plate is drawn at the bottom of the ladder as well as the top. The spec wins: one, at
  the top, where a lamp lighter stands.
- The ladder leans beside the post in the back view. The spec wins: straight up the back of it.
- The arm's end is cut in a fishtail. Keep it; it reads well from far off.
