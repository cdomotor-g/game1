# Painted material swatches

Twenty-four square textures, painted in the card style: twelve for the Blender buildings, nine
for the monsters, one for the vehicles and two for the farm animals (`tools/blender/`). Each one repeats edge to edge with no visible join, except
`endgrain.png`, which is one log end to lay on each cut face.

![The first six swatches, each repeated four times](preview.png)

![The five added on 20 Dec 2026](preview-2.png)

![The nine creature swatches, each repeated four times](preview-creatures.png)

![The canvas swatch: as drawn, repeated four times, and the corner where the copies meet at full size](preview-canvas.jpg)

![The two farm animal swatches, each repeated four times](preview-farm.jpg)

| File | Material | Used for | Average colour |
|---|---|---|---|
| `thatch.png` | Golden straw thatch | Hut, timber house and farm roofs | #d4af69 |
| `plaster.png` | Lime plaster | Timber house wall panels | #f5e3bc |
| `timber.png` | Weathered oak grain | Hut logs, house frame, well and market posts, farm planks | #b1a495 |
| `stone.png` | Field stone wall | Plinths, the well shaft, footings | #b2a694 |
| `shingle.png` | Split wooden shingles | Well roof | #b0a48f |
| `tile.png` | Clay pantiles | Market roof | #a46252 |
| `rock.png` | Pale split quarry rock | Quarry rock face, rocky outcrops, cut blocks | #dad8d5 |
| `clay.png` | Wet grey-brown clay | Clay pit sides and heap, wet ground | #948674 |
| `sand.png` | Fine pale sand | Sand pit, beaches, dry ground | #f6e8d0 |
| `iron.png` | Hammered wrought iron | Wedges, hooks, rails, bands, bars, pipes, tools | #5f5c55 |
| `endgrain.png` | One sawn log end, growth rings and bark | Every cut log end: cabin corners, log piles, stumps, chopping blocks | (not tinted by average, see below) |
| `grass.png` | Dry tufted hillside grass, green-gold on bare earth | Mine mound, grassy banks | #af9c5c |
| `fur.png` | Shaggy charred fur, tufts lying one way | Cinder Wolf coat; any furred monster | #564e48 |
| `embers.png` | Black coals with fire in the gaps | Cinder Wolf's burning back and mane (emissive) | #36231d |
| `bone.png` | Weathered ivory bone, soft mottle and fine pits | Teeth, claws, tusks, horns, skull plates | #faf2e1 |
| `hide.png` | Coarse bristled boar hide | Stone Boar's skin; any bristled beast | #7d715f |
| `boulder.png` | Lichened boulder stone, rounded lumps | Stone Boar's rock back; stony growths | #938873 |
| `moss.png` | Matted grey-green moss | Moss on the boar's stones and on the Barrow Troll | #787364 |
| `armour.png` | Hammered, pitted dark iron with scattered rust and rivets | Forge Wight's plates and helm | #656059 |
| `troll-skin.png` | Wrinkled earthy skin with stony nodules | Barrow Troll's skin | #877a61 |
| `scales.png` | Overlapping shingle scales with ember cracks | Ash Drake's body | #887462 |
| `canvas.png` | Pale unbleached canvas, a coarse plain weave | The covered wagon's tilt; awnings, sails, tents | #eddeca |
| `wool.png` | Dense curled sheep's fleece | The sheep's fleece; any woolly beast | #d6c8b1 |
| `coat.png` | Short russet cow hair, combed down | The cow's coat, and the sheep's bare face and legs; any short-haired beast | #a06b48 |

All twenty-four are 1024 x 1024 PNG.

## How the next one is made

**Since 27 Dec 2026 a new swatch is drawn from words alone**: no reference picture, except a
monster's own plate for its own skin. The text to send is in
`.claude/skills/art-pipeline/prompts.md`, *Swatch*. What follows is how these were made, with
the timber-house card attached; the offset test and the fix have not changed.

## How they were made

1. **Drawn.** Each swatch was drawn with Krea 3 in ElevenLabs on 18 Dec 2026, at 1:1 and 1K, with one generation each and one reference picture: the approved timber-house card. Six generations cost about 18 US cents in total (about 3 cents each). Each prompt opens with one line naming the material, followed by the text all six share:

   > A flat texture square for a 3D model, seen straight on, filling the whole square from edge to edge, in the same hand-drawn style as the reference picture: fine pen-and-ink lines with light hatching, tinted with thin translucent watercolour. Lit evenly and flat: no light from one side, no shading, no cast shadows, no shine, no vignette, no darker corners. The pattern is even all over and repeats seamlessly, so the left edge runs on into the right edge and the top into the bottom. No building, no objects, no paper border, no frame, no text.

2. **Offset test.** Asked to tile, the model still did not quite manage it. Each drawing was shifted by half its width and half its height, which puts the four edges together in the middle of the picture. Every one showed a join there:
   - the timber had a pale line all the way down;
   - the tiles and shingles had rows that did not line up;
   - the plaster and stone had a change of tone.

3. **Fixed.** `tools/blender/swatch_tile.py` repairs the join:
   - It shifts each drawing by half, then covers the cross-shaped join with the drawing's own unbroken middle.
   - Each cover is cut along the line where the two pictures differ least, then softened over a few pixels.
   - No pixel is invented, the colour is unchanged, and the size stays at 1024.

   Afterwards the four copies were placed edge to edge and the corner where they meet was checked at full size. No join can be seen in any of the six. The images in this folder are the fixed ones.

   On the tiles, a few tiles across the middle row are slightly uneven where the repair runs. You can see it close up, but not at game distance.

No swatch needed redrawing.

## The five added on 20 Dec 2026

The designer asked for these so the materials that had no swatch (raw rock, wet clay, log ends,
sand and iron) stop being made flat in code. Same recipe as the first six: Krea 3 in ElevenLabs,
1:1, 1K, one generation each, the approved timber-house card as the one reference, the shared
text above after a line naming the material. Five generations cost 1,515 credits (about 28 US
cents, 5.5 cents each).

- `rock`, `clay`, `sand` and `iron` went through `swatch_tile.py` and passed the offset test: four
  copies edge to edge, the meeting corner checked at full size, no join.
- `rock` and `clay` repeat a small pattern inside the drawing itself (rows of blocks, rows of
  hollows). At game distance it reads as texture; close up you can see the rows.
- `endgrain` is drawn as **one round log end**, not a repeating pattern, because growth rings
  have a centre. Map it onto each round cut face with the disc filling the face; the pale corners
  outside the round are never shown. Tint it by the building's `endgrain` colour over the wood's
  own colour (about #e7d3ae), not over the whole square's average.

## The grass swatch (22 Dec 2026)

Added for the mine's hill (batch 14, `docs/art/sheets/mine.md`): the one surface of the batch no
swatch covered. Krea 3 in ElevenLabs, 1:1, 1K, one generation (301 credits, about 5.5 US cents), the
timber-house card as the reference, the shared text after a line naming dry tufted grass "of uneven
size, not a grid and not stripes". It passed `swatch_tile.py` and the offset test (four copies edge to
edge, no join). Tint it by the sheet's `grass` colour over its average, #af9c5c.

## The nine creature swatches (20 Dec 2026)

The designer asked for tiling swatches for the five monsters the game needs now (the Cinder
Wolf, the Stone Boar, the Forge Wight, the Barrow Troll and the Ash Drake), so their skins stop
being patterns made in code. Same recipe as the building swatches: Krea 3 in ElevenLabs, 1:1,
1K, one generation each. Two things differ:

- **The reference is the monster's own approved card plate**, not the timber-house card, so the
  line and the wash match that creature: the wolf's plate for `fur`, `embers` and `bone`, the
  boar's for `hide` and `boulder`, the troll's for `moss` and `troll-skin`, the wight's for
  `armour` and the drake's for `scales`.
- **The shared text ends "No animal" (or "No creature") instead of "No building"**, and a
  swatch that the model might draw as a thing gets its own "no" too: "no whole bones" for
  `bone`, "no armour shapes, no glow" for `armour`, "no separate rocks" for `boulder`.

Nine generations cost 2,727 credits (about 50 US cents, 5.5 cents each). All nine went through
`swatch_tile.py` and passed the offset test, the meeting corner checked at full size. Notes:

- `scales`, `bone` and `armour` were redrawn the same day at the designer's word: the first
  `scales` was an even grid like paving, and the first `bone` and `armour` repeated marks in
  stripes. The new prompts ask for overlapping shingle scales of uneven size ("not a grid,
  not square tiles"), wandering bone grain ("no stripes, no bands, no large dark knots") and
  evenly hammered iron with rivets spaced unevenly ("no stripes, no seams, no plates"). Three
  more generations cost 909 credits (about 16.5 cents), so the nine came to 3,636 credits
  (about 66 US cents).
- The new `bone` came out very plain: near-white with a faint mottle and almost no grain. It
  is tinted on the model, so it may be enough on small tusks and claws. The new `armour`'s
  rivets fall in a loose, even scatter rather than in lines.
- `embers` is the one swatch meant to glow: use it as the emissive map as well as the colour.

## The canvas swatch (20 Dec 2026)

Drawn for the covered wagon's tilt (`docs/art/sheets/wagon.md`), the first vehicle. Same recipe
as the building swatches: Krea 3 in ElevenLabs, 1:1, 1K, the approved timber-house card as the
reference. The material line was:

> A close-up of a stretch of pale unbleached canvas cloth cut from the middle of a large sheet, as on a covered wagon: a coarse plain weave of fine crossing threads, with a few long, soft, irregular ripples running in different directions and faint uneven weathering, warm off-white to light oatmeal. It is not a folded square of cloth: no fold lines, no centre crease, no hems, no seams, no stitched edges, no corners of cloth, and no round spots, blots or rings of any kind.

followed by the shared text. The first drawing, asked only for "canvas cloth ... a few soft
creases and slight weather stains", came back as a folded square of cloth: a hem round the edge,
a fold cross in the middle, diagonal creases and round blots, which would repeat as a grid on
the tilt (and the blots read as ring stains). So the line above says what it is not. Two
generations cost 606 credits (about 11 US cents). The second passed `swatch_tile.py` and the
offset test, the meeting corner checked at full size.

At full size the weave is open, more like sacking than sailcloth. Scale it so a swatch covers
about a metre of tilt: at game distance the threads go and the cloth reads as plain canvas.

## The two farm animal swatches (26 Dec 2026)

`wool.png` and `coat.png` were drawn the same way as the others, one generation each (302 credits each, about 5.5 US cents), for the sheep and the cow in `tools/blender/monsters/build_sheep.py` and `build_cow.py`. The reference picture was the animal's own approved look sheet. The material lines were:

> A close-up of a stretch of dense sheep's fleece, cut from the middle of the side of a woolly sheep like the one in the reference picture: small tight curled locks of thick cream wool packed closely together, each lock a soft S or comma shaped curl, of uneven size and turned at slightly different angles, with darker tan gaps between the locks. Not in rows, not a grid, no stripes, no parting, no bare skin.

> A close-up of a stretch of short smooth cow hair, cut from the middle of the flank of a russet brown cow like the one in the reference picture: very short fine hairs lying flat and close, all combed downwards from top to bottom, with small soft changes of direction and a few faintly lighter and darker patches, warm russet brown. Not shaggy, no tufts, no long fur, no stripes, no spots, no folds.

The coat came back with broad lighter and darker patches that showed when it repeated. Its slow changes of brightness and contrast were evened out first, then both went through `swatch_tile.py`. Repeated four times, neither shows a hard join.

## Using them on a monster

- Tint by the **spec's hex colours** (`docs/art/sheets/monster-<id>.md`), the way a building is
  tinted by its palette: multiply the swatch by the spec colour over the swatch's average
  colour (in the table above).
- Scale each so the pattern matches the sheet: fur tufts about a hand long on the wolf, the
  boar's bristles finer than its stones, the drake's scales about a fist wide.
- Each swatch is a cell of the model's one 1024 px atlas (`tools/blender/GUIDE.md`, the atlas
  rule). Where a skin has to repeat across a long body (the drake), lay the UVs so the cell
  repeats along the body, or say so in the report.

## Using them in Blender

- These swatches set the **pattern and the hand-drawn line**.
- The building's palette sets **the exact colour**: `docs/art/palettes/<building>.json`, read off its approved look sheet.
- To match a building, multiply the swatch by the palette's `base` colour divided by the swatch's average colour (in the table above). For example, the farm's thatch is a deeper, browner gold than this swatch.
- Weathering stays in vertex colours, as `tools/blender/GUIDE.md` says.
- Scale: set it so the courses match the look sheet. Each swatch holds about:
  - 26 shingle courses;
  - 30 tile rows;
  - 14 thatch courses.

  Shingles and tiles sit about 10 to 15 cm apart on a real roof, so one swatch covers roughly 3 to 4 m of roof.
