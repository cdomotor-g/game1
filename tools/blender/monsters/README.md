# Making a monster in Blender

How every monster gets its own textured, animated model for the 3D world. The Cinder Wolf
and the Stone Boar are the first two (`../briefs/monster-1-cinder-wolf-stone-boar.md`); the Forge Wight,
the Barrow Troll and the Ash Drake are batch 2 (`../briefs/monster-2-forge-wight-barrow-troll-ash-drake.md`). The
designer chose this route on 20 Dec 2026 and said: if it goes well, every monster gets one.
So this page is written to be followed again, one monster at a time.

## The order, every time

1. **Spec and sheet.** `docs/art/sheets/monster-<id>.md` holds the spec; the sheet beside it
   is a front, side and back turnaround drawn from the monster's approved card plate
   (`docs/book/art/monster-<id>.jpg`). The designer approves the sheet first. **No approved
   sheet, no model** (`docs/art/LOOK.md`, *The look sheet is the master*).
   **Every sheet is kept in the repo** as `docs/art/sheets/monster-<id>.png`, committed the
   day it is drawn, whether or not it is approved (the designer, 20 Dec 2026); a redraw
   replaces the file and the old one stays in git history.
2. **Swatches.** Every material on the sheet's skin (fur, hide, scales, armour, bone...) has a
   tiling swatch in `docs/art/swatches/` before modelling starts. Use one that is there; if
   none fits, draw it first, from the monster's own approved card plate as the reference,
   and get the designer's look at the strip (`docs/art/swatches/README.md`, *The nine
   creature swatches*).
3. **One monster.** Build it, render the previews, send the contact sheet, and stop. The
   designer looks before the next one starts.
4. **Wire in** only after the designer approves the previews (below).

## Start from a skeleton the game already plays

Do not rig from nothing. Each monster starts from the CC0 Quaternius animal nearest its
build, kept in `assets/models/` (README there says where each came from):

| Monster build | Start from | Its clips |
| --- | --- | --- |
| Wolf, hound, jackal | `quaternius-animals/glTF/Wolf.gltf` (51 bones) | Idle, Walk, Gallop, Eating, Attack, Idle_HitReact_Left, Death and more |
| Boar, pig, anything low and heavy | `quaternius-farm/glTF/Pig.gltf` (24 bones) | Idle, Walk, Run, Jump, Death |
| Deer, horse, bull, fox | the matching file in `quaternius-animals/glTF/` | as the wolf's |
| Anything that stands like a person (a wight, a troll) | `quaternius-universal-people/peasant-man.glb` (65 bones; meshes removed) | Idle_Loop, Walk_Loop, Jog_Fwd_Loop, Sword_Attack and more; add `Hit` and `Death`. Wired in with `"fit": "height"` and a clip map |
| Nothing near (the Ash Drake, legless) | its own spine chain, about 14 bones, with `Torso` and `Head` named | all its own (`../briefs/monster-2-forge-wight-barrow-troll-ash-drake.md`) |

- **Keep the skeleton exactly**: every bone, its name and its rest pose. The game finds the
  bones `Torso` (the embers and smoke ride it) and `Head` by name.
- **Keep every clip the world plays, under its own name** (`data/components.json
  animalModel.heroes.clips`: idle, walk, run, graze, down, plus the model's `attack` and
  `hit`). Where the source has no fitting clip (the pig has no attack and no flinch), **add
  one** on the same skeleton and name it `Attack` or `Hit`: an attack is a lunge or a charge
  of about 1 second, a hit a flinch of about 0.6 seconds, both ending back in the idle pose.
- **Replace the mesh**: model the monster's own body over the skeleton, skin it (weights
  copied from the source body with Data Transfer, then smoothed), and delete the source mesh.
- A monster with no near animal (a wyrm, a harpy, a squid) gets its own brief before
  anything is modelled: the designer decides whether it is rigged from nothing.

## The look

- Read `tools/blender/GUIDE.md`, *What makes it look right* and *Rules for the file*. The
  same lessons hold: bevelled and sculpted forms, generated textures, weathering clear at
  game distance, cutout cards (`alphaMode: MASK`, cutoff 0.5) for fur tufts and ragged edges,
  never a blended material.
- **One 1024 px atlas** (JPEG, quality 74), built from the painted swatches in
  `docs/art/swatches/` (fur, embers, bone, hide, boulder, moss, armour, troll-skin, scales),
  each tinted to the spec's hex values by its average colour (the swatches README says how),
  plus at most one small PNG for cutout cards. Never a numpy pattern where a swatch exists:
  the first wolf and boar were made that way and came out flatter than their sheets.
- **Check tint and lightness against the look sheet before you render.** A swatch is
  painted on paper and comes out pale; tinted only by its average it can still read far
  lighter than the sheet. Hold the textured model's front-corner render beside the sheet:
  the coat, hide or plate must be as dark as the sheet's, not just the same hue. The first
  swatch-textured Cinder Wolf (ad173ab) came out pale grey against a sooty sheet.
- Anything that **glows** (coals, eyes) is an emissive part of the atlas material: the game
  keeps the model's own materials, so it glows as made. A glowing swatch (`embers`) gives the
  detail; the emissive strength makes the glow. Drive it hard enough to read as a solid
  glow in the render, never faint speckles (the same first wolf lost its glow that way).
- The game draws smoke, floating embers and the like itself (`monsterFigure.extras`). Never
  model smoke. Leave an empty node `smoke_point` where it should rise.

## The file

- Metres, true size from the spec (`data/monsters.json` figure form: length is nose to rump,
  the tail not counted; height to the top of the head or crest). The game rescales to that
  same size, so model it true and nothing jumps.
- Standing on Z=0, facing Blender -Y (glTF +Z), centred on its body.
- **Budget: under 8,000 triangles and under 1.5 MB** with the skeleton and clips
  (`animalModel.heroes.ownLookMaxMB`). The pack's bodies are 0.2 to 1.3 MB.
- The script is plain Python (`bpy` + `numpy`): `tools/blender/monsters/build_<id>.py`, so the
  model is a diff, not a binary. It writes `docs/world/models/animals/<id>.glb` itself (the
  same folder as the pack's bodies; `tools/build-animals.mjs` keeps a file whose model says
  `ownLook` and only checks it).
- Run `node tools/build-animals.mjs --check` after export: it fails a file that is missing,
  too big or short of a clip.

## Previews (send them back with the report)

Render `tools/blender/monsters/previews/<id>-*.png`: front, right side, back and front
three-quarter at rest (idle), beside the look sheet; a close-up of the face and of the
detail the spec cares most about (the wolf's ribs, the boar's plates and tusks); a strip of
four frames of the walk and two of the attack; and the monster beside the pack animal it
started from, at the same scale. Put them in one contact sheet
(`python3 tools/blender/contact_sheet.py` does it), copy it to
`/mnt/project-files/game1-look-mockups/monsters/` if that folder is there, and report the
triangle count and file size.

## Wire it in (only after the designer approves the previews)

1. `data/components.json animalModel.heroes.models`: add
   `"<id>": { "ownLook": true, "script": "tools/blender/monsters/build_<id>.py", "clips": { "attack": "...", "hit": "..." } }`,
   with `run` and `graze` too where the clip names differ from `heroes.clips` (the pig's
   skeleton has `Run` and no eating clip, so `"run": "Run", "graze": "Idle"`). Add
   `"bodyShare"` (body length over total length, tail included) for a long-tailed monster:
   the wolf's is 0.72.
2. `data/monsters.json`, the monster's `figure`: `"hero": "<id>"`, and take out of `extras`
   anything now modelled (the boar's `stones` and `tusks`). Keep the drawn effects (`embers`,
   `smoke`).
3. `node tools/build-animals.mjs --check`, `node tools/validate-data.mjs`,
   `node tools/build-data.mjs`, `node tools/check-world.mjs`, then
   `node tools/monster-proof.mjs` and look at it.
4. Push straight to `main`, no pull request.

## The barrow troll, started fresh (plain shape, staged, not in the game)

The villager's own head and hands did not suit him, so the body is a new sculpt on the same skeleton, with the live
troll's seven moves carried over. Three steps, run with a Python that has `bpy`, `numpy`, `scipy`, `scikit-image` and `libigl`:

1. `build_barrow_troll_body.py - body.npz` sculpts one closed skin (about 2.2 million triangles).
2. `thin_barrow_troll_body.py body.npz mid.npz low.npz 8000` thins it, keeping most triangles for face, hands and feet.
3. `rig_barrow_troll_body.py body.npz mid.npz low.npz ../../../docs/world/models/animals/barrow-troll.glb out.glb` adds bones and moves.

`staged/barrow-troll-body.glb` is the light copy, in one flat colour. Known faults: the chest creases beside a raised
arm, sharp folds at elbows and armpits on the light copy, a small knob on the outer edge of each foot, a nose slightly too long in profile.
