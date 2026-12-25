# Blender brief: a new head and hair for the Colab villager (head only)

The designer looked at round 3b (`b8bd7e6`, head 24% wider) on 25 Dec 2026 and said: **"The villager's head needs more work."**
This round is a **whole new head and hair on the same body**, not another stretch of the old one. Everything below the neck stays
as it is in `tools/blender/characters/staged/living-test-villager-colab.glb`: the body, cloak, satchel, staff, rig and clips.
Nothing goes into the game (`docs/world/`, `data/`) until the designer approves the previews.

Run this in a **fresh** Claude Code session on SilverDell (the designer's rule: every SilverDell job starts fresh).

## Read first
1. `docs/art/sheets/character-corin-vale.md` + `.png`. **The spec wins where the picture slips**: "a warm, lined, smiling face.
   Shoulder-length wavy dark brown hair, loose, no beard." Rust-red neckerchief knotted at the throat; hood down on the back.
2. `tools/blender/characters/build_villager_colab.py`, above all `build_head()` and `WS`, and `tools/blender/monsters/build_barrow_troll_colab.py`
   (the functions it calls: face relief, painting, the atlas, the rig).
3. `tools/blender/briefs/living-colab-troll-villager.md` (the round this follows) and `tools/blender/GUIDE.md`
   (*What makes it look right*, *Rules for the file*).
4. The round 3b contact sheet: `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png`.

## What is wrong now (check each against the sheet yourself)
- The widening stretched the **nose and mouth** sideways: they are smeared, not features.
- The **face reads as a doll's**: smooth, round, too young, no lines, no smile in the cheeks.
- The **nose is a sharp point from the side**, not a real nose with a bridge, tip and nostrils.
- The **hair is a bowl cut with a fringe**. The sheet has shoulder-length, loose, wavy dark brown hair, parted, falling past the ears to the shoulders, no fringe.
- Where the head meets the body: the **neckerchief reads striped** (it should be plain rust red, knotted) and the **cloak is ragged at the neck**.
  Fix these only where the new head joins; leave the rest of the cloak alone.

## The new head
- **Start from a real head, not rings.** Graft a proper adult man's head (eyes, lids, brows, a nose with a bridge and nostrils, lips,
  cheekbones, jaw, ears) and fit it to this neck. Good sources already in the repo, both CC0: the head of
  `assets/models/quaternius-universal-people/` (the base man the game's people wear) or the MPFB test villager
  `tools/blender/characters/staged/living-test-villager-m1-mpfb.glb`. Say in the report which you used.
- **Proportions:** a normal adult head on a 1.82 m man (about one-eighth of his height), the width an adult's, not stretched. No feature
  is scaled to make the head wider.
- **Face:** warm, lined (crow's feet, a forehead line, smile lines from nose to mouth corners), a slight closed-mouth smile that lifts
  the cheeks, symmetrical. In the mesh, then painted from the sheet's face panel. Skin a weathered warm tan, as the sheet.
- **Nose from the side:** a straight bridge, a rounded tip, nostril wings. Not a point.
- **Hair:** shoulder-length, loose, wavy, dark brown, parted a little off centre, swept back from the face, falling behind the ears
  to the shoulders and over the hood at the back. Modelled as a shell with a few large wavy locks (so the outline is not a helmet),
  painted with strand direction and darker roots. No fringe, no bowl, no beard.
- **Neck join:** the rust neckerchief plain and knotted at the throat, the cloak's collar clean where it meets the neck.
- Keep the whole model **under 8,000 triangles** (give the face most of what the head gets) and **one 1024 px JPEG atlas** (quality 74).
- **Rig:** the head and hair skinned to the skeleton's head and neck bones, so they turn with every clip. Check the head in each
  people clip (`components.json personModel.heroes.clips`): nothing pokes through the hood or the cloak.

## Previews, then stop
- Close-ups **beside the sheet** of the head from the **front, side, three-quarter and back**, each next to the matching sheet view
  (crop the sheet's face as needed), at a size where the eyes and mouth can be judged. Then the usual six lit angles and a strip of
  the clips (a frame each).
- Contact sheet with `contact_sheet.py`, head rows first:
  `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png` (replace it; the old one is in git).
- Write the result **staged only**: `tools/blender/characters/staged/living-test-villager-colab.glb` (Corin's live model,
  `corin-vale.glb`, is not touched, and nothing in `data/` or `docs/world/` changes).
- Push straight to `main` (no PR). Report triangle counts, atlas size, file size, which head you grafted, and anything that still
  differs from the sheet. **Then stop.** The designer looks before the villager goes into the game.

Licence: the body is Hunyuan3D-2 mini output (Tencent Hunyuan 3D 2.0 Community License); a Quaternius or MPFB head graft is CC0.
Note the head's source in the model README beside the file, as the other sources are noted.
