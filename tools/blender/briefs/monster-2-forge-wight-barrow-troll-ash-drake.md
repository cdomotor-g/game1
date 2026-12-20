# Blender brief: monster batch 2. The Forge Wight (MON-03), then the Barrow Troll (MON-04), then the Ash Drake (MON-02)

Batch 2 of the monsters that get their own models. **One at a time**: build the wight, send
its contact sheet, and stop. The troll starts only when the designer says so, and the drake
only after the troll.

The designer approved all three look sheets on 20 Dec 2026 and chose to give the Ash Drake
**its own spine skeleton** (it has no legs, so no pack animal fits it).

## Read first

1. `CLAUDE.md`, the parts "An animal or a person is rounded, lit and drawn" (the sculpted
   bodies and the monster exception) and "A person is a sculpted body".
2. **`tools/blender/monsters/README.md`, all of it.** It is the method; this brief fills it
   in. The wolf and boar scripts (`build_cinder_wolf.py`, `build_stone_boar.py`) are the
   worked examples: start from them.
3. `tools/blender/GUIDE.md`, *What makes it look right* and *Rules for the file*.
4. The specs and sheets: `docs/art/sheets/monster-forge-wight.md`, `monster-barrow-troll.md`
   and `monster-ash-drake.md`, with the `.png` beside each. **The spec wins where the picture
   slips.**

## Fit first

| Monster | Start from | Size (m) | Clips the game plays on it | Clips to add |
| --- | --- | --- | --- | --- |
| forge-wight | `assets/models/quaternius-universal-people/peasant-man.glb` (65-bone person skeleton) | 1.9 tall, to the top of the hood | Idle_Loop, Walk_Loop, Jog_Fwd_Loop, Sword_Attack | `Hit` (a flinch, about 0.6 s) and `Death` (it falls apart or slumps to its knees and goes dark, about 1.5 s) |
| barrow-troll | the same person skeleton | about 2.6 tall standing, hunched | as the wight's | `Hit`, `Death` (falls like a landslide), and `Attack` only if `Sword_Attack` does not read as a two-handed smash |
| ash-drake | **its own skeleton** (below) | 3.2 snout to tail tip, about 0.45 high | none: all its own | `Idle`, `Slither`, `Attack`, `Hit`, `Death` |

**The person skeleton.** Keep every bone and its name, as with the animals. For the
wight, keep its rest pose. For the troll you may move the joints in edit mode to its build
(arms to the knees, shorter bowed legs, hunched spine). Check that the clips still read,
with the feet on the ground and the hands clear of the body, and say in the report what
you moved. Delete the peasant's meshes, hair, eyes and eyebrows; keep only the armature and
the clips listed above.

**The drake's own skeleton.** A single chain from snout to tail tip: `root`, then `Head`
(with a `jaw` bone under it for the strike), `neck`, a bone named `Torso` at the middle of
the body (the game hangs its effects on it), and then about eight spine bones to the tail
tip. That is around 14 bones in all. Its clips:
- `Idle`: a slow breathing coil.
- `Slither`: one full S-wave down the body, looping. The game plays it for both walk and run, faster at a run.
- `Attack`: rears the front third and snaps forward, jaw open, about 1 s.
- `Hit`: a recoil, about 0.6 s.
- `Death`: it goes still and the cracks go dark, about 1.5 s.

Every clip except `Death` ends back in the idle pose.

## The Forge Wight

- Empty riveted iron armour, as the spec says: a hooded cowl with nobody inside, big rounded
  pauldrons, plated chest and back, segmented arms, jointed gauntlets, plated thighs, round
  hinge bolts at the knees and elbows, heavy boots, a smith's hammer on the right hip.
- **Plates skinned rigidly** (one bone each, weight 1), as the boar's stones are, so iron moves
  as iron and never stretches.
- The seams between plates and the inside of the hood glow banked-coal orange: emissive,
  masked to the seams and the hood only, **dimmer than the sheet** (a warm line, not a lit
  sign).
- An empty `smoke_point` inside the hood.
- Script `tools/blender/monsters/build_forge_wight.py`; writes
  `docs/world/models/animals/forge-wight.glb`.

## The Barrow Troll (only once the designer says go)

- Weathered earth-and-stone skin with round stony nodules, matted moss over the shoulders and
  back (cutout tufts at the edges), pale dry roots wrapped round the chest and arms, a dead
  sapling on one shoulder (cutout card), the bronze ring brooch and the rusted dagger in the
  roots. Head: bald and lumpy, with a heavy brow, a bulbous nose and small pointed ears.
- No emissive parts. No `smoke_point`.
- Script `tools/blender/monsters/build_barrow_troll.py`; writes
  `docs/world/models/animals/barrow-troll.glb`.

## The Ash Drake (only after the troll is approved)

- A thick round legless body tapering to a long thin tail, covered in flat slate scales like
  paving, each edged with thin ember cracks: emissive, brightest on the flanks. A long flat
  head with heavy brows, a blunt snout and a small amber eye.
- An empty `smoke_point` at the nostrils. The game draws the smoke.
- Script `tools/blender/monsters/build_ash_drake.py`; writes
  `docs/world/models/animals/ash-drake.glb`.

## Budget

Under 8,000 triangles and under 1.5 MB each, with the skeleton and the clips. One 1024 px
atlas each, plus at most one small cutout PNG (the troll's moss and sapling).

**Skins come from the painted swatches** in `docs/art/swatches/` (README, *The nine creature
swatches*), tinted to each spec's hex colours: the troll uses `troll-skin`, `moss` and `bone`;
the drake uses `scales`, `embers` (the glowing cracks, also emissive) and `bone`. No skin
patterns made in code. The wight was built before the swatches existed; its re-texture is in
`monster-retexture-swatches.md`, with the wolf and the boar.

## Previews

As the README says, for each monster: front, right side, back and front three-quarter beside
its sheet; a close-up of the face and of the detail the spec cares most about (the wight's
glowing seams and empty hood, the troll's roots and grave goods, the drake's scales and
cracks); four frames of the walk (for the drake, the slither) and two of the attack; and the
monster beside the body it started from, at the same scale (the drake beside the boar, for
size). Put them in one contact sheet, copy it to `/mnt/project-files/game1-look-mockups/monsters/`
where that folder is there, and report the triangle count and file size.

## Stop

Build the wight, send its contact sheet, and stop. Nothing is wired into the game until the
designer approves it. The wire-in steps are in the README. For the two people-skeleton
monsters, the wire-in adds `"fit": "height"` and a clip map (`idle` Idle_Loop, `walk`
Walk_Loop, `run` Jog_Fwd_Loop, `graze` Idle_Loop, `down` Death, `attack` Sword_Attack or
Attack, `hit` Hit); the drake maps `walk` and `run` to Slither.

Push straight to `main`, no pull request.
