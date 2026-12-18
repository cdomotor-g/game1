# Painted material swatches

Six square textures, painted in the card style, for the Blender buildings
(`tools/blender/`). Each one repeats edge to edge with no visible join.

![The six swatches, each repeated four times](preview.png)

| File | Material | Used for | Average colour |
|---|---|---|---|
| `thatch.png` | Golden straw thatch | Hut, timber house and farm roofs | #d4af69 |
| `plaster.png` | Lime plaster | Timber house wall panels | #f5e3bc |
| `timber.png` | Weathered oak grain | Hut logs, house frame, well and market posts, farm planks | #b1a495 |
| `stone.png` | Field stone wall | Plinths, the well shaft, footings | #b2a694 |
| `shingle.png` | Split wooden shingles | Well roof | #b0a48f |
| `tile.png` | Clay pantiles | Market roof | #a46252 |

All six are 1024 x 1024 PNG.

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
