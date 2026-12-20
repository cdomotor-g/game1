# Blender brief: monster 1 — the Cinder Wolf (MON-01), then the Stone Boar (MON-05)

The first two monsters to get their own models. **One at a time**: the wolf first, send its
contact sheet, and stop. The boar starts only when the designer says so.

## Read first

1. `CLAUDE.md`, the parts "An animal or a person is rounded, lit and drawn" (the sculpted
   bodies and the monster exception).
2. **`tools/blender/monsters/README.md`, all of it.** It is the method; this brief only fills
   it in.
3. `tools/blender/GUIDE.md`, *What makes it look right* and *Rules for the file*.
4. The specs and sheets: `docs/art/sheets/monster-cinder-wolf.md` and
   `monster-stone-boar.md`. **Wait until the `.md` says the designer has approved the sheet.**
   The spec wins where the picture slips.

## Fit first

| Monster | Start from | Length, nose to rump (m) | Height (m) | Clips the game plays on it | Clips to add |
| --- | --- | --- | --- | --- | --- |
| cinder-wolf | `assets/models/quaternius-animals/glTF/Wolf.gltf` | 1.6 (tail not counted) | 0.95 to the head | Idle, Walk, Gallop, Eating, Death, Attack, Idle_HitReact_Left | none |
| stone-boar | `assets/models/quaternius-farm/glTF/Pig.gltf` | 1.9 | 1.15 to the crest | Idle, Walk, Run, Death | `Attack` (a head-down charge and toss of the tusks, about 1 s) and `Hit` (a flinch, about 0.6 s) |

Keep each skeleton exactly, with the bones `Torso` and `Head` under those names.

## The Cinder Wolf

- Lean grey wolf, shaggy ragged fur as cutout tufts at the neck, the belly line, the backs of
  the legs and the tail; charred soot black along the back.
- **The ribs:** on both flanks, an open burnt patch with pale bone ribs over coals. The coals
  are emissive orange-red in the atlas (mask the emission to the coals only).
- Amber eyes, a little emissive so they catch at dusk.
- An empty `smoke_point` on the spine above the ribs. The game keeps drawing the floating
  embers and the smoke.
- Script `tools/blender/monsters/build_cinder_wolf.py`; writes
  `docs/world/models/animals/cinder-wolf.glb`.

## The Stone Boar (only once the designer says go)

- A barrel body covered in rounded boulder plates that stand up from the hide, moss in the
  seams, a crest of flat stone blades along the spine, ivory tusks from the lower jaw. The
  plates, the crest and the tusks are all part of the model now (the game drops its drawn
  stones and tusks at wire-in).
- Plates and crest skinned rigidly to the nearest bone (one bone per plate, weight 1) so they
  move as stone and never stretch.
- Script `tools/blender/monsters/build_stone_boar.py`; writes
  `docs/world/models/animals/stone-boar.glb`.

## Budget

Under 8,000 triangles and under 1.5 MB each, skeleton and clips included. One 1024 px atlas
each, plus at most one small cutout PNG (the wolf's fur tufts).

## Previews

As the README says, for each monster: `tools/blender/monsters/previews/<id>-*.png` and one
contact sheet, copied to `/mnt/project-files/game1-look-mockups/monsters/` where that folder
is there. Report the triangle count and file size.

## Stop

Build the wolf, send its contact sheet, and stop. Nothing is wired into the game until the
designer approves it; the wire-in steps are in the README.

Push straight to `main`, no pull request.
