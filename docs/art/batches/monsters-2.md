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

21 Dec 2026, round 3 (`troll-round3-brief.md`): **blocked, nothing generated.** Both free spaces were reachable, but with no Hugging Face login on SilverDell (anonymous ZeroGPU) each refuses the call before running it: `microsoft/TRELLIS.2` asks for a 360 s GPU slot and `tencent/Hunyuan3D-2.1` for 270 s, and the message is "larger than the maximum allowed. Subscribe to Hugging Face PRO". The request is fixed by the space, not by the settings: resolution 1536/1024/512, 8-20 steps, octree 192-384 and 15-50 steps were all refused the same way. Stopped there, per the brief (no paid route, no new accounts). Licences to note if it is run later: TRELLIS.2 MIT, Hunyuan3D-2.1 Tencent community licence. The runner scripts are `staged/barrow-troll-c-trellis2-run.py` and `staged/barrow-troll-c-hunyuan-run.py` (input: the sheet's front view cut out on transparent, 1280 px).

21 Dec 2026, round 3, second try: the designer chose the older free TRELLIS v1 (`trellis-community/TRELLIS`, MIT) as the stand-in. The space is up and the cutout preprocesses, but the generation call is refused: "You have exceeded your ZeroGPU quota (120s requested vs. 158s left). Try again in 11:59:xx" (anonymous quota, per day). Four settings tried, all refused. Nothing generated; runner is `staged/barrow-troll-c-trellis1-run.py`. It can be run again once the quota resets (about 12 hours, around 10 am 22 Dec on SilverDell's clock) or with a Hugging Face token.
