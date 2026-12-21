# monsters-2: Barrow Troll, Ash Drake

Kind: creature. Started 21 Dec 2026, the first run of the art-pipeline skill. The brief is
`tools/blender/briefs/monster-2-forge-wight-barrow-troll-ash-drake.md` (the Forge Wight in it
is done).

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 20 Dec 2026 | Both approved (drawn by hand before the skill existed) |
| B - models | 21 Dec 2026 | Built and previewed; waiting for the designer's look |
| Wired in | | |

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Sheets and swatches, drawn before this batch log | - | - |
| **Total this run** | 0 | 0 |

## Notes

Troll first, then the drake. Swatches already approved: troll-skin, moss, bone, scales.

Built 21 Dec 2026: the troll (4,889 triangles, 1.14 MB) and the drake (3,346 triangles, 0.72 MB). Their files are held in `tools/blender/monsters/staged/` (not `docs/world/models/animals/`) until they are approved: a glb in the animals folder that no `components.json` model names fails `node tools/build-animals.mjs --check`, which the site's deploy runs. At wire-in, rebuild each with its script (it writes to the animals folder) and add its model entry.

21 Dec 2026, the designer turned the first troll and drake down and asked for a bake-off on the troll only: A (the same method, a sculpted base) and B (image-to-3D with TRELLIS, free Hugging Face space). Both are held in `tools/blender/monsters/staged/` as `barrow-troll-a.glb` and `barrow-troll-b.glb`; their one contact sheet is `tools/blender/monsters/previews/barrow-troll-bakeoff-contact-sheet.png`. Neither is wired in.
