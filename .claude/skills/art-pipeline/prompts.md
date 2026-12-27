# Picture prompts for the art pipeline

The five rules in `SKILL.md` section 1 come first: style in words, 1K, three then stop, about
80 words, a cap. A model follows what it is told to draw better than what it is told to avoid,
so each line says what **is** there. Fill the `[...]` from the item's spec with the few details
that matter, and count the words of the filled prompt, style line included: about 80, never past 100.
Never send the spec, its table or a whole brief.

## The style line

Every prompt carries this, word for word, in place of a style picture (the words are LOOK.md's):

```
Fine pen-and-ink with hatching, tinted with thin translucent watercolour washes on warm cream paper,
muted colours, soft light from the upper left.
```

## Model, size and price

| Picture | Model | Aspect | Size | Reference | Credits (about) |
| --- | --- | --- | --- | --- | --- |
| Building or vehicle sheet | Krea 3 | 21:9 | 1K | its own card plate, where it has one | 294; 151 with none |
| Creature or person sheet | Krea 3 | 16:9 | 1K | its own card plate, where it has one | 302; 151 with none |
| Plant sheet | Krea 3 | 16:9 | 1K | none | 151 |
| Swatch | Krea 3 | 1:1 | 1K | none; a monster's own plate for its skin | 151; 303 with one |
| Building card | see *Card* | 1:1 or 3:2 | 1K | its approved sheet, nothing else | 283 to 345 |
| Creature or person card | Sunburst, medium | 2:3 | 1K | its approved sheet, nothing else | 323; 81 with none |
| Plant card | Sunburst, medium | 3:2 | 1K | none | 81 |

Krea 3 is `krea-3`. Sunburst is `gpt-image-2.5-sunburst`; **set its quality to medium**, because it
starts at high.

**What was asked** (`estimate_only: true`, 27 Dec 2026, credits a picture; estimates, not charges):

| Setting | No reference | One | Two |
| --- | --- | --- | --- |
| Sunburst, medium, 3:2 or 2:3, 1K | **81** | **323** (a smaller reference costs the same) | |
| Sunburst, medium, 1:1, 1K | 98 | | |
| Sunburst, medium, 1120 x 1120 | 103 | | |
| Krea 3, 1K | **151** | **283 to 300** | |
| Krea 3, 2K | 600 | 737 (16:9) | 960 (3:2) |

Ask again before more than one picture and use that figure in the report, not this table. A
reference adds about 240 credits on Sunburst and 130 to 150 on Krea. In the first table, 294, 302
and 303 are what was charged in December 2026, and 345 is 1120 x 1120 plus one reference, added up,
not asked. Sunburst at 2:3 was asked with no reference only. 1,000 credits are about 18 US cents.

## Building or vehicle sheet

```
Turnaround sheet of one [THING, e.g. sand pit with an open shed]: front, right side and back, left to
right, straight on, whole, the same size, on one ground line with clear space between.
[STYLE LINE]
[WALLS], [ROOF]. Front: [door centred on the gable end, ...]. Side: [WHAT SHOWS]. Back: [WHAT SHOWS].
```

With its own card attached, add: *Match the building in the reference picture.*

The door is on a gable end and the chimney on the far gable (LOOK.md), so say where each
is in the view that shows it. A building's sizes come from its built model: say how many
storeys and roughly how long against how deep, never a number of metres.

## Creature sheet

```
Turnaround sheet of the [CREATURE, e.g. Barrow Troll, a hulking stooped troll]: front, right side and
back, left to right, the same size, on one ground line, standing calmly, [arms, legs, tail] clear of the body.
[STYLE LINE]
Match the creature in the reference picture: [SKIN], [MARKINGS AND GROWTHS], [EYES, GLOWS].
Front: [WHAT SHOWS]. Side: [WHAT SHOWS]. Back: [WHAT SHOWS].
```

One with no plate yet: leave out *Match ... picture* and say its skin, markings and eyes plainly.

## Plant sheet

```
Botanical study sheet of one mature [PLANT]. Two large side views at one scale on one ground line: in leaf,
[CROWN SHAPE, TRUNK]; then the same [tree] bare, [BOUGHS, TWIGS]. Down the right edge, two small close-ups:
a leafy twig with [LEAF SHAPE, HOW MANY, FRUIT], and a patch of [BARK].
[STYLE LINE]
Colours: [LEAVES, BARK].
```

A plant needs no front, side and back. Grass has a tuft, a patch, a seed head and three blades instead.
Krea leaves some leaves on the bare view of an evergreen and draws blue-green as turquoise: say dull grey-green.

## Swatch

One line naming the material, then this text unchanged (`docs/art/swatches/README.md`):

```
A flat texture square for a 3D model, seen straight on, the material filling the whole square from edge to
edge. Fine pen-and-ink lines with light hatching, tinted with thin translucent watercolour, muted colours.
Flat even light and one even tone right into the corners. The pattern is even all over and repeats
seamlessly, so the left edge runs on into the right edge and the top into the bottom.
```

It has its own style words: the style line's side light would spoil a swatch. A monster's skin may take
its own plate as the reference; then add *Match the [skin] in the reference picture.*

A pattern of parts (scales, shingles, tiles) asks for overlapping parts of uneven size,
"not a grid": asked for a pattern, Krea draws stripes. Then `swatch_tile.py` and the
offset test.

## Card

**A building.** The approved sheet is the one reference:

```
The [BUILDING] from the reference sheet, drawn once, from the front-left and a little above the eaves.
[HOW LARGE, from the table].
[STYLE LINE]
[WALLS], [ROOF], [DOOR on the gable end facing us], [THE ONE THING THAT NAMES IT].
A small patch of [GROUND] fading into bare paper. Lived-in, worn but cared for.
```

How large, and at what size. The picture is cut to one to four hexagons; what stands outside the safe box
can lose its corners. `node tools/tile-envelope.mjs <id>` prints the box and the shape for one building:

| Shape | Page | Fill this box, right up to its edges | Say | Print needs | Draw it with |
| --- | --- | --- | --- | --- | --- |
| 1 cell | 1:1 | middle 65% of the width, 15 to 85% down | *it fills about two thirds of the page, centred* | 626 px | Krea 1K (1024 px) |
| 2 cells | 3:2 | middle 50% of the width, 25 to 75% down | *it fills the middle half of the page* | 1,084 px | Krea 1K (1248 px) |
| 3 cells | 1:1 | middle 50% of the width, 15 to 65% down | *it fills the middle half of the page, a little above centre* | **1,095 px** | **Sunburst, `custom_width` and `custom_height` 1120** |
| 4 cells | 3:2 | middle 60% of the width, 15 to 75% down | *it fills the middle of the page, a little above centre* | **1,355 px** | **Sunburst 1K, 3:2 (1536 px)** |

**Krea's 1K is too small for the last two, and for a creature or person card (1,260 px on the long side).**
*Print needs* is the long side of the picture, and `ship-art` refuses a plate under it.
Sunburst at 2:3 1K (1024 x 1536) covers creatures and people. Never lower the floor, and never blow a small picture
up to pass it; the real size a tool gives is checked on the saved file. Sunburst's 1120 square and its 2:3 have
been priced, not drawn. If one comes out short, draw that one at 2K and price it first.

`node tools/mint-request.mjs tile-<id> --render` prints the long brief, about 850 words. **Read it for the
details that matter; do not send it.**

**A plant.** No reference. The words come from the plant's brief in `docs/art/prompts/plants.md` and its features:

```
One [PLANT], drawn twice on one page. On the left, large, a sprig: [LEAF, HOW SET, HOW MANY, EDGE],
[FLOWER OR FRUIT]. On the right, the whole plant in its own country: [HABIT, TRUNK, BARK, GROUND].
[STYLE LINE]
True colours, thin and muted. Everything that names it stands inside the middle nine tenths of the height.
```

**Any other deck** (creature, person, vehicle): the same form, its own sheet as the one reference, the
aspect its brief in `docs/art/prompts/` says.

## A fix

The picture itself is the one reference. One change at a time:

```
Keep: the [THING], its line, washes, paper, place on the page and everything else as it is.
Change: [ONE THING, said as it should look, e.g. the chimney stands on the far gable].
```
