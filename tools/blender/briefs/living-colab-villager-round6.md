# Blender brief: villager (Corin Vale) round 6: face, hair, cloak, boots, and tone and texture

Round 5 (`build_villager_rebuild.py`, commit 2f12023, 7,909 triangles, staged) put the villager on Corin's ranger body and
the designer called it much better. This round fixes what is still off, and adds the tone and texture work the designer
asked for: *"Agreed much better, but needs that extra work. Some tone and texture work too please."*

**Pull the latest `main` first.** One figure, staged only; then stop for the designer. Corin's live `corin-vale.glb`,
`data/` and `docs/world/` are not touched.

## Read first
1. The spec and sheet: `docs/art/sheets/character-corin-vale.md` and `.png` (the spec wins over the picture).
2. Round 5's contact sheet: `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png`, and the
   brief it was built from, `tools/blender/briefs/living-colab-villager-rebuild.md` (its rules still hold unless this one
   changes them).
3. The scripts: `tools/blender/characters/build_villager_rebuild.py` (the hooks, `face_atlas`, `hair_cards`, `neckerchief`,
   `chin_check`, `BUDGET`), `build_corin_vale.py` (`paint_atlas`, `paint_cloak`, `weave`, `leather`, `patch`, the cloak and
   `Corin_Hood` built near line 634, the boot UVs near line 610) and `villager_head.py` (`smile_warp`, `face_dn`,
   `paint_skin`, `skin_hi`).
4. `tools/blender/GUIDE.md` (*What makes it look right*) and the painted swatches in `docs/art/swatches/` and palettes in
   `docs/art/palettes/` (wool, linen, leather, timber): they are the house tone. Judge colour against them and the sheet.

Keep the work in the scripts (a diff, not a binary). Change `build_corin_vale.py` only through hooks, as round 5 did, so
`corin-vale.glb` still comes out byte for byte as before.

## What to change

| Part | Round 5 | Round 6 must be |
| --- | --- | --- |
| **Face** (this round CHANGES it) | From the side the nose is long, thin and pointed; the chin and jaw are weak. Skin smooth, even and peachy. | An older, weathered working man: a **broader nose** with a soft rounded tip (less long, not pointed), a **firm jaw and a definite chin**, cheekbones, **smile lines** at the eyes and from nose to mouth, a lined brow. Reshape in `villager_head.py` (`smile_warp`, `face_dn`, or a new warp) and re-bake through `face_atlas`. Check the side view against the sheet's right-side view. Same adult head size; do not widen or stretch anything else. |
| **Hair** | A straight fringe across the forehead and flat sheets hanging at the back. | **Loose wavy locks, parted a little off centre, swept back** off the forehead (no fringe), behind the ears, **to the shoulders**. Each lock reads as a lock from the back: vary width, length and curl, layer them, and break the outline at the tips. Work in `hair_cards` (and `paint_hair` for the strand texture). Dark brown, as the sheet. |
| **Cloak colour** | A strong teal-blue. | **Worn grey-green wool** (about `#5F7773`, the sheet's colour). The palette already says `#5F7773`, so find out **why it renders blue** (colour space of the cloak PNG, the material, the preview lights, or the boxing in `small_cloak`) and fix the cause; say what it was. |
| **Hood** | Not visible. | **Hood down, lying on the back** below the collar, as on the sheet. `build_corin_vale.py` builds `Corin_Hood` and joins it to the cloak: check whether it is lost, hidden by the back hair cards, or cut by `decimate`, and make it show. |
| **Cloak edges** | Jagged, torn edges all the way up both front edges. | **Clean front edges** (a turned hem or a stitched edge band), **ragged only at the hem**. The front fray comes from the `ec` cut in `paint_cloak`'s alpha: drop it for the front edges (hook or replace the painting) and keep the hem's strands. |
| **Boots and leg wraps** | Blocky and broken; wraps in bands with loose pieces floating. | **Whole, rounded, laced leather walking boots** to mid-shin, scuffed toes, and **grey-green wool wraps** wound from the knee down into the boot top as one piece. No loose pieces, no holes, no gaps at any clip. Likely cause: `decimate` to 900 tris tearing the ranger's boot mesh. Cut it more gently, or move up to 200 triangles from `Corin_Sleeves` (1,100) to `Corin_Boots`, and check for separated islands after the cut. |

## Tone and texture (the designer's addition)
Round 5's colours are flat, clean and too bright: the cloak, the red patches, the neckerchief and the waistcoat most of all.
Make every material read as **worn, earthy cloth and leather**, like the swatches:

- **Muted, earthy colours.** Bring every tile's saturation and brightness down to the sheet and the swatches. The rust
  patches and neckerchief are a dull brick-rust, not red; the waistcoat a mid-brown leather, not orange.
- **Visible weave** in the wool (cloak, wraps) and the linen (shirt): a real thread pattern you can see in a close-up, not a
  smooth noise.
- **Worn, creased leather** (waistcoat, belt, satchel, boots): creases where it bends, rubbed paler edges and seams, darker
  where it is handled.
- **Dirt and dust** that build up toward the cloak's hem, the breeches' knees and hem, the wraps and the boots.
- **Shading in the folds**: bake an ambient-occlusion pass (or a cavity pass) into the atlas and the cloak so folds, the
  inside of the cloak, under the arms and under the hood are darker.
- **Skin that is not smooth and even**: warmer cheeks, nose and ears, a ruddy weathered tone, faint stubble shadow on the jaw
  and upper lip, the smile lines picked out. The game tints this skin by the people's colour, so keep the material name with
  `Superhero` or `Regular` in it.

**Check the colour two ways**, and put both in the report:
1. **By sampling**: pick the main colour of each part (cloak, wraps, shirt, waistcoat, breeches, neckerchief, patches, boots,
   satchel, skin, hair) on the sheet and on the render, and list them side by side as hex. Each should be within a small
   step of the sheet; say which are not and why.
2. **By eye under the game's light**: render one view lit the way the 3D world lights people (read the lights in
   `docs/js/world.js` / `docs/js/townlife.js`: a hemisphere light and a sun), beside the sheet, so the colours are judged as
   a player will see them.

## Optional (do if quick, else say so)
- The **satchel** is a plain box: give it a flap that drapes, rounded corners and a bit of sag.
- The **shirt sleeves** look noisy and blotchy: confirm and calm them, or say they are fine.

## Keep
- The ranger body, its 65-bone skeleton, and the **seven clips** with their names (`Idle_Loop`, `Walk_Loop`, `Jog_Fwd_Loop`,
  `Fixing_Kneeling`, `Sword_Attack`, `Interact`, `PickUp_Table`).
- The **knotted neckerchief clear of the chin** in every clip (`chin_check` must still pass).
- The staff in the right hand, the satchel on the right hip with its strap over the left shoulder.

## Rules for the file (same as round 5)
- **Under 8,000 triangles** for the whole figure, **one 1024 px JPEG atlas** (quality 74) plus the small PNG with alpha for
  the cutout cards (`alphaMode: MASK`), **under 1.5 MB**. If a fix truly needs more, say how much and why rather than going
  over silently.
- Every clip plays with nothing poking through, front and side.
- Output: `tools/blender/characters/staged/living-test-villager-colab.glb` (replace it; round 5 is in git).

## Previews, then stop
- **Beside the sheet**: front, right side and back of the whole figure, each next to the matching sheet view, same height.
- **Face close-ups**: front, side, three-quarter and back of the head (the side view is the one that matters this round).
- **Close-ups** of the cloak (weave, hood, hem, front edge), the leather (waistcoat, belt, satchel) and the boots and wraps.
- **The game-light view** beside the sheet, and the **colour table** (sheet hex beside render hex) as an image.
- A **clip strip** (a frame each of the seven clips), and **round 5 beside round 6** at the same scale.
- Contact sheet, whole-figure rows first, replacing
  `tools/blender/characters/previews/living-test-villager-colab-contact-sheet.png` (extend `preview_villager_rebuild.py`
  and `villager_rebuild_sheet.py`).
- Push straight to `main` (no PR). Report triangle count, atlas and file size, why the cloak was blue, what happened to the
  hood, how the face was reshaped, the colour table, and anything that still differs from the sheet. **Then stop.** The
  designer looks before anything goes into the game.

Licence: unchanged from round 5 (`ranger-man` and its clips CC0, Quaternius; the face carved and painted in this repository).
