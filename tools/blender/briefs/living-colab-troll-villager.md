# Blender brief: finish the Colab troll and villager (living-being method, Colab picked)

The designer picked **Colab (Hunyuan3D-2 mini)** on 25 Dec 2026 as the way to build living beings, after the four-way test
(`docs/art/batches/living-test.md`, `tools/blender/living-test/README.md`). Colab gives a good grey shape; this session turns the two
test shapes into game-ready models: **fix two faults, colour from the look sheet, cut down, rig, preview, and stop.**
Nothing goes into the game (`docs/world/`, `data/`) until the designer approves the previews.

Run this in a **fresh** Claude Code session on SilverDell (the designer's rule: every SilverDell job starts fresh).

## Read first
1. `CLAUDE.md`: "An animal or a person is rounded, lit and drawn" and "A person is a sculpted body".
2. `tools/blender/monsters/README.md` (all of it) and `tools/blender/GUIDE.md` (*What makes it look right*, *Rules for the file*).
3. `tools/blender/briefs/monster-2-forge-wight-barrow-troll-ash-drake.md`, the Barrow Troll part (skeleton, size, clips).
4. Specs and sheets: `docs/art/sheets/monster-barrow-troll.md` + `.png`, `docs/art/sheets/character-corin-vale.md` + `.png`.
   **The spec wins where the picture slips.**
5. `tools/blender/living-test/finish_obj.py` and `lib_finish.py`, `pal_pull.py`, `render6.py`, `contact_sheet.py`.

## The input
- `colab-out.zip` was downloaded from Colab to the PC's **Downloads** folder (25 Dec 2026, about 18 MB). Unzip it into
  `tools/blender/living-test/colab-out/` (git-ignored: the raw meshes stay out of the repo). It holds
  `troll-hunyuan-mini.glb` (821,746 faces) and `villager-hunyuan-mini.glb` (593,902 faces), plus `views/`.
- If the zip is not there, stop and say so: the notebook reruns in about 5 minutes (`docs/art/batches/living-test.md`, Colab steps).
- The GLBs are glTF Y-up facing +Z; Blender's glTF importer turns that into Z-up facing -Y, which is what the game wants.
  `finish_obj.py` imports OBJ only: add a `.glb` branch (`bpy.ops.import_scene.gltf`) rather than converting by hand.

## 1. The Barrow Troll (first)
- **Fix the crease.** The Colab troll has a deep crease running straight down the middle of its back that the approved sheet
  does not have. On the high mesh, before baking, fill and smooth it (sculpt Fill/Smooth, or a remesh of just that band) so the
  back reads as the sheet's back view: one broad hump with matted moss, no seam.
- **Size and pose:** 2.6 m tall standing, hunched; feet on Z=0, centred, facing -Y.
- **Cut down** to under 8,000 triangles; keep the face, brooch, belly, hands and toes readable at game distance.
- **Colour:** one 1024 px atlas (JPEG, quality 74) baked from the sheet's front and back views projected onto the shape, then
  pulled to the spec's colours with `pal_pull.py`, with the `troll-skin`, `moss` and `bone` swatches for detail
  (swatches README says how to tint). Check the front-corner render against the sheet: as dark as the sheet, not just the same hue.
  Roots pale (#C9B48A), bronze brooch, rusted dagger, the dead sapling as a cutout card (`alphaMode: MASK`, cutoff 0.5).
- **Rig:** the person skeleton (`assets/models/quaternius-universal-people/peasant-man.glb`), joints moved to the troll's build as the
  monster-2 brief allows; every bone and name kept. Clips: Idle_Loop, Walk_Loop, Jog_Fwd_Loop, Sword_Attack (or a new `Attack`
  two-handed smash if that reads wrong), plus `Hit` (about 0.6 s) and `Death` (falls like a landslide, about 1.5 s). Say in the
  report which joints you moved.
- **Write** `tools/blender/monsters/staged/barrow-troll-colab.glb` (staged only) with the script
  `tools/blender/monsters/build_barrow_troll_colab.py`.

## 2. The villager (Corin Vale sheet), after the troll
- **Fix the face.** The Colab face is soft and lopsided, with the eyes merged into one band. Rebuild the eyes, lids, nose and
  mouth to the sheet's face panel (sculpt on the high mesh, or graft a face from the MPFB test villager
  `tools/blender/characters/staged/living-test-villager-m1-mpfb.glb`), keeping it symmetrical.
- Same finish as the troll: true height from the Corin Vale spec, under 8,000 triangles, one 1024 px atlas coloured from the sheet,
  staff, satchel, strap, boots and cloak kept.
- **Rig** on the same person skeleton with its rest pose kept, and the people clips the game plays (`components.json
  personModel.heroes`).
- **Write** `tools/blender/characters/staged/living-test-villager-colab.glb` (staged only; Corin's live model is not touched).

## Previews, then stop
- For each: `render6.py` six lit angles, a face close-up, and a strip of the clips (a frame each); then a contact sheet with
  `contact_sheet.py` beside the approved sheet: `tools/blender/monsters/previews/barrow-troll-colab-contact-sheet.png` and
  `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png`.
- Push straight to `main` (no PR). Report triangle counts, atlas size, file sizes, what you moved, and anything that still
  differs from the sheet. **Then stop.** The designer looks before either goes into the game, and before the Ash Drake starts.

Licence: Hunyuan3D-2 mini is under the Tencent Hunyuan 3D 2.0 Community License (not licensed in the EU, UK or South Korea; fine in
Australia). Note it in `assets/` or the model README beside the files, as the other sources are noted.
