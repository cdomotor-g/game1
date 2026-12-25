# Blender brief: rebuild the villager (Corin Vale) on a clean body, keeping the new face

The designer looked at round 4 (`e0928a82`, the grafted head) on 25 Dec 2026. The **face is good**: keep it.
Everything else is redone: "Rebuild him" with "the new head on a clean ready-made body with new clothes, hair and scarf".
What the designer's coordinator saw on round 4, front view:
- the **hair sits like a flat cap** (a stiff ridged shell, a slab from the back);
- the **scarf is a red plate** (a plain ring, no knot, no hanging ends);
- the **clothes are blotchy tan** (the Hunyuan3D body's baked colours);
- **no teal cloak shows from the front**;
- the neck join is rough (a teal patch), and the chin sinks into the scarf when he bows his head.

Nothing goes into the game (`docs/world/`, `data/`) until the designer approves the previews. **Staged only.**

Run this in a **fresh** Claude Code session on SilverDell. **Pull the latest `main` first** (the PC copy can be behind).

## Read first
1. `docs/art/sheets/character-corin-vale.md` + `.png` (also in project files as
   `game1-look-mockups/characters/corin-vale-look-sheet.png`). **The spec wins where the picture slips.**
2. `tools/blender/characters/build_corin_vale.py`: Corin's own live model. It already dresses the clean CC0 body
   `assets/models/quaternius-universal-people/ranger-man.glb` in the sheet's clothes (cloak, shirt, waistcoat, breeches, wraps,
   boots, satchel, neckerchief, hair cards, staff). **That is the body and the method for this round.**
3. `tools/blender/characters/villager_head.py` and `build_villager_colab.py` (round 4): the face to keep (its carving,
   `smile_warp`, `face_dn`, `paint_skin`, the eyes).
4. `tools/blender/GUIDE.md` (*What makes it look right*, *Rules for the file*) and `tools/blender/briefs/character-1-corin-vale.md`
   (the rules for a person: skeleton, clip names, `hand_r`, materials the game tints).
5. The round 4 contact sheet: `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png`.

## The body
- **Start from `ranger-man.glb`** (CC0, Quaternius), the body Corin's live model wears. Keep its 65-bone skeleton, bone names,
  proportions and the seven clips with their names (`Idle_Loop`, `Walk_Loop`, `Jog_Fwd_Loop`, `Fixing_Kneeling`, `Sword_Attack`,
  `Interact`, `PickUp_Table`). Drop the Hunyuan3D body completely.
- Reuse `build_corin_vale.py`'s functions rather than copying them where you can (import them, or factor the shared parts out
  into a small module; do not change what `corin-vale.glb` comes out as).

## The face (keep it)
- Put **round 4's face** on this body: the lined, smiling, adult face with a real nose (bridge, tip, nostrils), the eyes and brows.
  Fit it to `ranger-man`'s head and neck, at an adult's size (about one-eighth of 1.82 m). Do not widen or stretch any feature.
- The face mesh and paint come from `villager_head.py`. Say in the report how you fitted it (replaced the ranger's face mesh,
  or projected the carving and paint onto it).
- Skin material name keeps `Regular` or `Superhero` in it, so the game can tint it.

## New clothes, hair and scarf (match every side of the sheet)
| Part | What it must be |
| --- | --- |
| Cloak | Grey-green wool (about `#5F7773`), **open at the front, and visible from the front**: it hangs from the shoulders down both sides of the body to mid-calf, so a front view shows two clear bands of cloak framing the waistcoat. Hood down on the back. Square patches (olive, rust) with stitching, mostly back and right side. Ragged hem as cutout cards. |
| Shirt, waistcoat | Cream linen shirt, sleeves rolled to the forearm; brown leather waistcoat, buttoned, belt and buckle. **Clean, even colours with cloth texture**, no blotches. |
| Breeches, wraps, boots | Tan breeches, rust patch on the right knee; grey-green wraps knee to boot; brown laced boots to mid-shin, scuffed toes. |
| Satchel | Brown leather on the **right** hip, strap across the chest over the **left** shoulder, two buckles, letters at the top. |
| Hair | **Shoulder-length, loose, wavy, dark brown**, parted a little off centre, swept back from the face, falling behind the ears to the shoulders and over the hood at the back. Built as **hair cards in several layers with a cutout** (like Corin's live model), so the outline breaks up into locks. **No shell, no cap, no slab from the back, no fringe, no beard.** Material name has `Hair` in it. |
| Neckerchief | Rust red, **knotted at the throat** with a visible knot and **two short ends hanging** down the chest, folded cloth, not a ring. It sits under the jaw with room: **the chin never sinks into it** in any clip, including the kneel and the pick-up. |
| Neck join | Clean: skin of the neck meets the shirt collar and the neckerchief with no gap and no stray colour (no teal patch). |
| Staff | Tall plain wooden staff in the **right** hand in every clip (as Corin's live model carries it). |

## Rules for the file
- **Under 8,000 triangles** for the whole figure (give the face and the hair most of it), **one 1024 px JPEG atlas** (quality 74)
  for everything that is not cutout; cutout cards (cloak hem, hair) may share one small PNG with alpha (`alphaMode: MASK`).
  Under 1.5 MB.
- Every clip plays with nothing poking through: check walk, jog, kneel, swing, interact and pick-up, front and side.
- Plain Python script: extend `tools/blender/characters/build_villager_colab.py` (or a new `build_villager_rebuild.py`)
  so the model is a diff, not a binary.

## Previews, then stop
- **Beside the sheet**: front, right side and back of the whole figure, each next to the matching sheet view, same height.
- **Face close-ups**: front, side, three-quarter and back of the head, at a size where eyes, mouth, hair and knot can be judged.
- A **clip strip** (a frame each of the seven clips), and the round 4 villager beside this one at the same scale.
- Contact sheet with `contact_sheet.py`, whole-figure rows first:
  `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png` (replace it; the old one is in git).
- Write the result **staged only**: `tools/blender/characters/staged/living-test-villager-colab.glb`. Corin's live
  `corin-vale.glb`, `data/` and `docs/world/` are not touched.
- Push straight to `main` (no PR). Report triangle count, atlas size, file size, how the face was fitted, and anything that
  still differs from the sheet. **Then stop.** The designer looks before anything goes into the game.

Licence: `ranger-man` and its clips are CC0 (Quaternius). The face is round 4's carving and paint (made in this repository on a
Quaternius CC0 head). No Hunyuan3D output remains, so the Tencent licence no longer applies to this model; say so in the README
beside the file.
