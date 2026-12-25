# Picture prompts for the art pipeline

Every picture is drawn with **Krea 3** (`krea-3`) through the ElevenLabs connector. Krea
follows what it is told to draw better than what it is told to avoid, so each line says
what **is** there. Prompts stay under 5,000 characters. Fill the `[...]` from the item's
spec; never send the spec's table itself.

| Picture | Aspect | Size | References | Credits (about) | US cents |
| --- | --- | --- | --- | --- | --- |
| Building or vehicle sheet | 21:9 | 1K | the item's own card plate, then `docs/art/sheets/bakery.png` | 294 | 5 |
| Creature sheet | 16:9 | 1K | `docs/book/art/monster-<id>.jpg` | 302 | 5.5 |
| Plant sheet | 16:9 | 1K | `docs/book/art/tile-orchard.jpg` | 302 | 5.5 |
| Swatch | 1:1 | 1K | the timber-house card (buildings, vehicles) or the monster's own plate | 303 | 5.5 |
| Card, one cell or triad or rhombus | 1:1 | 2K | the approved sheet, then the timber-house card | 975 | 18 |
| Card, pair or four cells | 3:2 | 2K | the same | 980 | 18 |
| Card, creature or character | 3:4 | 2K | the approved sheet | 975 | 18 |

Credits are what the connector charged in December 2026 (1,000 credits is about 18 US
cents). Ask with `estimate_only: true` before more than one picture and use its figure,
not this table, in the report. The timber-house card is `docs/art/renders/tile-timber-house.png`.

## Building or vehicle sheet

```
A turnaround sheet of one [THING, e.g. sand pit: a small open-sided shed beside a dug pit of yellow sand],
three views side by side on one warm cream page, left to right: the front, the right side, the back,
each the same size and at the same scale, standing on the same level ground line, with clear space
between them. Straight-on elevations with only a slight downward angle, no perspective tilt.
Drawn in fine pen-and-ink with hatching, tinted with thin translucent watercolour washes, in the same
hand-drawn style and colours as the reference pictures. Soft light from the upper left.
Front: [WHAT THE FRONT SHOWS, door centred on the gable end].
Right side: [WHAT THE SIDE SHOWS].
Back: [WHAT THE BACK SHOWS].
Materials: [WALLS], [ROOF], [GROUND AND YARD].
Each view shows the whole [THING] from its ground line to the top of its roof, with a small patch of
ground under it fading into bare paper. Plain paper around the views, nothing else on the page.
```

The door is on a gable end and the chimney on the far gable (LOOK.md), so say where each
is in the view that shows it. A building's sizes come from its built model: say how many
storeys and roughly how long against how deep, never a number of metres.

## Creature sheet

```
A turnaround sheet of the [CREATURE, e.g. Barrow Troll, a hulking stooped troll], three views side by
side on one warm cream page, left to right: the front, the right side, the back, each the same size
and at the same scale, standing on one level ground line in a calm standing pose, arms [or legs, tail]
clear of the body, with clear space between the views. Drawn in fine pen-and-ink with hatching,
tinted with thin translucent watercolour washes, matching the creature in the reference picture
exactly: [SKIN], [MARKINGS AND GROWTHS], [EYES, GLOWS]. Soft light from the upper left.
Front: [WHAT SHOWS]. Right side: [WHAT SHOWS]. Back: [WHAT SHOWS].
Plain paper around the views, nothing else on the page.
```

## Plant sheet

```
A botanical study sheet of one mature [PLANT], on one warm cream page. Two large views of the same
[tree] stand side by side at the same scale on one level ground line, seen straight on from the side,
each whole from its roots to its topmost leaf, with clear space between them. Down the right-hand edge
of the page, two smaller close-up studies, one above the other.
Drawn in fine pen-and-ink with hatching, tinted with thin translucent watercolour washes, in the same
hand-drawn style as the trees in the reference picture. Soft light from the upper left.
First large view, the [tree] in leaf: [CROWN SHAPE, HOW THE LEAVES BUNCH, WHERE SKY SHOWS, TRUNK].
Second large view, the same [tree] with every leaf taken away to show how it is built: [TRUNK, BOUGHS, TWIGS].
Upper close-up: one leafy twig with [LEAF SHAPE, HOW MANY, FRUIT].
Lower close-up: a patch of the bark, [BARK].
Colours: [LEAVES, BARK]. Each large [tree] stands on a small patch of [GROUND] fading into bare paper.
Plain paper around the studies, nothing else on the page.
```

A plant needs no front, side and back. Grass has a tuft, a patch, a seed head and three blades instead.
Krea leaves some leaves on the bare view of an evergreen and draws blue-green as turquoise: say dull grey-green.

## Swatch

One line naming the material, then this text unchanged (`docs/art/swatches/README.md`):

```
A flat texture square for a 3D model, seen straight on, filling the whole square from edge to edge, in the same hand-drawn style as the reference picture: fine pen-and-ink lines with light hatching, tinted with thin translucent watercolour. Lit evenly and flat: no light from one side, no shading, no cast shadows, no shine, no vignette, no darker corners. The pattern is even all over and repeats seamlessly, so the left edge runs on into the right edge and the top into the bottom. No building, no objects, no paper border, no frame, no text.
```

A pattern of parts (scales, shingles, tiles) asks for overlapping parts of uneven size,
"not a grid": asked for a pattern, Krea draws stripes. Then `swatch_tile.py` and the
offset test.

## Card

Build it with `node tools/mint-request.mjs tile-<id> --render` (buildings) or the
deck's brief in `docs/art/prompts/`, which carries the framing, the window and the
negative; add the approved sheet as the first reference and say in the prompt that the
building matches the sheet's front view. The template in `docs/art/LOOK.md` section 7
is the short form of the same picture.
