# Staged character models (not in the game)

## living-test-villager-colab.glb: round 6, the rebuilt villager (26 Dec 2026; round 5 is in git, 2f12023)

Round 6 (`tools/blender/briefs/living-colab-villager-round6.md`): an older, weathered face (broader soft-tipped nose, firm jaw and chin, deeper lines, ruddy skin with stubble), loose wavy swept-back hair to the shoulders, a worn grey-green cloak with clean stitched front edges, ragged only at the hem, and the hood lying on the back; whole laced boots; muted woven and creased-leather textures with ambient occlusion baked in (`villager_paint.py`). 7,898 triangles, 1.37 MB. Not in the game: waiting for the designer.

### Round 5 notes

Corin Vale's clean ranger-man body and clothes with round 4's face. Built by `tools/blender/characters/build_villager_rebuild.py`
(which runs `build_corin_vale.py` in the same Blender session through three small hooks), previewed by `preview_villager_rebuild.py`
and `villager_rebuild_sheet.py`.

(round 5: 7,909 triangles) one 1024 px JPEG atlas (quality 74) plus two cutout PNGs (cloak 256 x 512, hair 256 x 256, `alphaMode: MASK`), 1.35 MB.

**Licence.** `ranger-man` and its seven clips are CC0 (Quaternius). The face is round 4's carving and paint (`villager_head.py`, made in this
repository on a Quaternius CC0 head). No Hunyuan3D output remains in this model, so the Tencent Hunyuan 3D 2.0 Community License no longer
applies to it. The other `living-test-*` files here are earlier rounds and keep their own notes.
