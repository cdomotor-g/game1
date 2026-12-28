# Making a monster in Blender

How every monster gets its own textured, animated model for the 3D world. The Cinder Wolf
and the Stone Boar are the first two (`../briefs/monster-1-cinder-wolf-stone-boar.md`); the Forge Wight,
the Barrow Troll and the Ash Drake are batch 2 (`../briefs/monster-2-forge-wight-barrow-troll-ash-drake.md`). The
designer chose this route on 20 Dec 2026 and said: if it goes well, every monster gets one.
So this page is written to be followed again, one monster at a time.

**What a creature wears or carries shows its age** (`../WEATHERING.md`); its skin and fur follow its sheet.

## The order, every time

1. **Spec and sheet.** `docs/art/sheets/monster-<id>.md` holds the spec; the sheet beside it
   is a front, side and back turnaround drawn from the monster's approved card plate
   (`docs/book/art/monster-<id>.jpg`), the one picture attached; the style is in the words. The designer approves the sheet first. **No approved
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
| Nothing near (the Ash Drake, legless) | its own spine chain, 18 bones, with `Torso` and `Head` named | all its own (`../briefs/monster-2-forge-wight-barrow-troll-ash-drake.md`) |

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

## The farm animals: sculpted by script (sheep and cow, 26 Dec 2026)

`build_sheep.py` and `build_cow.py` keep the pack's skeleton and clips like the monsters, but
grow the body from soft shapes that melt into each other instead of dressing the pack's mesh.
`sculpt.py` holds the kit: the shapes, the skin over them, the texture sheet, a normal map of
the wool or hide, and the weights. Look sheets: `docs/art/sheets/animal-sheep.md`,
`animal-cow.md`.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/monsters/build_sheep.py
    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/monsters/build_cow.py

Both write to `staged/`, never to `docs/world/models/animals/`. The head is a function of its own in each
(`skull()`): `sculpt.eye()` paints the eye into the skin under a modelled brow, because an eyeball
set in as its own ball stands out like a marble at this triangle count. `preview_animals.py` draws the stills and the film of the moves
(`-- stills OUTDIR`, `-- film OUTDIR PART PARTS`, `-- join OUTDIR FILE.mp4`).

**They are in the game** (the
designer, 26 Dec 2026) as `farm-sheep` and `farm-cow`: after a rebuild, look at the pictures, then copy
`staged/animal-sheep.glb` over `docs/world/models/animals/farm-sheep.glb` (the cow the same way).
Only the town's livestock wears them (`data/husbandry.json stock`); the mouflon and feral cattle keep
the pack's `sheep`, `cow` and `bull` (`data/wildlife.json`). The sheep's
pack has `Run` and no eating clip; the cow has `Gallop` and `Eating`. They are the first bodies with a
normal map, and went in at the designer's word before anyone had looked at them in the running game.

**The bull** (`build_bull.py`, sheet and spec `docs/art/sheets/animal-bull.png` and `.md`) is made the same way from the pack's `Bull`,
whose bones match the cow's. `--px 256` paints a rough skin for a quick look at the shape. His head is sculpted at one size and
stands a tenth bigger on him (`head_space`); the crest shares its weights evenly along the neck bones, so it does not fold when he runs.
Pictures: `preview_animals.py -- stills OUTDIR bull`; film beside the cow: `film OUTDIR PART PARTS bull`.
**He is in the game** (the designer, 26 Dec 2026) as `farm-bull`, the male of the town's cattle in `data/husbandry.json`, and also went in
before anyone had looked at him in the running game. After a rebuild, look at the pictures, then copy `staged/animal-bull.glb` over
`docs/world/models/animals/farm-bull.glb`. To take him out, name `bull` there again and run `node tools/build-data.mjs`.

**The horse, donkey, pig, dog and hen** (27 Dec 2026, sheets `docs/art/sheets/animal-horse.md`, `-donkey`, `-pig`, `-dog`, `-chickens`) are
sculpted the same way: `build_horse.py` (`--coat bay|grey`), `build_donkey.py`, `build_pig.py`, `build_dog.py` (`--coat grey|red`) and `build_hen.py`.
**They are in the game** (the designer, 27 Dec 2026) as `farm-horse`, `farm-horse-grey`, `farm-donkey`, `farm-pig`, `farm-dog`, `farm-dog-red` and
`farm-hen`, named in `data/husbandry.json stock`, and went in before anyone had looked at them in the running game. The first four keep their pack's bones and moves (the pig has `Run`
and no eating clip); the dog's tail hangs, so it hangs from the first two tail bones. The pack has no hen, so `build_hen.py` makes 15 bones and the
five moves in code. Pictures and film at the game's sizes: `preview_farm.py` (`-- stills OUTDIR [animal ...]`, `-- family OUTDIR`,
`-- film OUTDIR PART PARTS`, `-- join OUTDIR FILE.mp4`). After a rebuild, look at the pictures, then copy `staged/animal-X.glb` over
`docs/world/models/animals/farm-X.glb`. `build_dog.py --shaggy` (with `--coat grey|red`) makes a hero's own dog, `staged/animal-pet.glb` and
`animal-pet-red.glb`: loose locks of hair grown over the farm dog's skin (`sculpt.py locks`), wearing its picture and its weights. Copy them over
`pet-dog.glb` and `pet-dog-red.glb`; their film is `film OUTDIR PART PARTS pet` and `join OUTDIR FILE.mp4 pet`. The wagon collar and traces are fitted to this horse (`components.json vehicleModel.teams.horse`, `sculptCollar`
and `sculptTrace`). The wild boar, feral horses and the sled dogs (`teams.dog.hero`, and `docs/js/runabouts.js`) keep the pack's bodies.
To take them out, name `["horse", "horse-white"]`, `donkey`, `pig` and `["husky", "shiba"]` there again, drop the chickens' `hero`, put the collar back to
along 0.14, radius 0.14, band 0.045 without `sculptTrace`, and run `node tools/build-data.mjs`.

## The Minotaur: a body and a skeleton of his own (in the game since 27 Dec 2026)

Sheet and spec: `docs/art/sheets/monster-minotaur.md`. `build_minotaur.py` grows him with `sculpt.py` (his head is the bull's, a tenth broader, set on a
man's neck), paints him and writes the file; `minotaur_moves.py` holds his skeleton and his six moves. The idle, the two-fisted smash and the flinch
are the barrow troll's, turned onto his bones; the walk, the jog and the fall are his own, because a bull's legs bend the other way below the knee.
His mouth turns down and shows under the nose ring from the front, as drawn: keep the ring's foot on the mouth line, because any lower it reads as a smile.
Kilt bones swing out ahead of his thighs, and the two links on his left wrist hang down in every move. Python needs `bpy`, `numpy` and `pillow`.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/monsters/build_minotaur.py -- --work DIR

It writes `staged/minotaur.glb` in about two minutes: 7,748 triangles, 1.04 MB, two materials ("hide", and "trim" for the ring, cuff, links and hair tufts).
`preview_minotaur.py` draws the stills beside the sheet and the film of the moves; how to run it is at its top. Contact sheet: `previews/minotaur-contact-sheet.png`.

Looked at from all sides in every move. Known and small: the back of a calf shows through the kilt's hem for a frame or two of the walk and the run (up to
5 cm), and when he lies fallen his nose ring and one thumb go up to 5 cm into the ground. His head hair is painted, with a few tufts, so it is smoother than
the drawing's. Went in at the designer's word before anyone had looked at
him in the running game.

**He is in the game** as `minotaur` (MON-21). After a rebuild, look at the pictures, then copy `staged/minotaur.glb` over
`docs/world/models/animals/minotaur.glb`. He belongs to no campaign, because the Labyrinth has none yet, and he is `unique`, so by Law 11.2.5 no
ordinary roll on the road deals him: a hero meets him only when a quest, a campaign card or an event card names him.

## The Ash Drake: no legs, all spine (staged, not in the game)

Sheet and spec: `docs/art/sheets/monster-ash-drake.md`. `build_ash_drake.py` grows him with `sculpt.py`, lays his slabs along his own cracks so
the skin bends where the stone would, paints him and writes the file; `ash_drake_moves.py` holds his 18 bones and his five moves (`Idle`,
`Slither`, `Attack`, `Hit`, `Death`). His belly stays on the ground: only the neck and head lift to strike, and the far end holds still while they do.
Python needs `bpy`, `numpy` and `pillow`.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/monsters/build_ash_drake.py -- --work DIR

It writes `staged/ash-drake.glb` in under a minute: 5,610 triangles, 635 KB, one skin, with a glow map of its own. `preview_ash_drake.py`
draws the stills beside the sheet and the film; how to run it is at its top. Contact sheet: `previews/ash-drake-contact-sheet.png`.

Measured in every frame of every move: no triangle folds over, the skin never stretches past 1.5 times (1.7 at the corner of the open mouth), and
nothing sinks more than 1.2 cm into the ground. One slither carries him 1.997 m, which is his stride. An empty on the `Head` bone
marks each nostril, `smoke_point_L` and `smoke_point_R`.
Known and small: from dead ahead his eyes show only as slivers, and his tail lies in a smaller curl than the front drawing's.
His glow stays lit when he dies, because bones cannot dim a glow: the game has to.

**His smoke** is the game's own: `docs/js/monsterform.js` draws it and the recipe is `nostrilSmoke` in `data/components.json monsterFigure.extras`,
which no other monster uses. Two thin threads, one dark and one pale so that one of them shows on any ground, wind together, lean back over him and
follow his head. `smoke_ash_drake.mjs` runs that same code on the staged body, in memory only, and `preview_ash_drake.py` (`smoke-stills`, `smoke-film`)
lays its puffs on the Blender pictures, so the previews show the game's smoke in place but not a view of the running game. From above and in front it is faint.

**He is switched off**: `ash-drake` (MON-02) has no `figure` in `data/monsters.json`, so he still stands as his card. To put him in, once the designer says so,
copy `staged/ash-drake.glb` to `docs/world/models/animals/` and follow the steps below with
`"bodyShare": 1, "clips": { "walk": "Slither", "run": "Slither", "graze": "Idle", "attack": "Attack", "hit": "Hit" }`, and give him the figure
`{ "hero": "ash-drake", "form": { "plan": "canid", "length": 2.921, "height": 0.5, "coat": "#5A5650", "belly": "#3A3532" }, "extras": ["nostrilSmoke"] }`:
that length stands him at the file's own size.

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

## The barrow troll, started fresh (in the game)

The villager's own head and hands did not suit him, so the body is a new sculpt on the same skeleton, with the first
troll's seven moves carried over. Run with a Python that has `bpy`, `numpy`, `scipy`, `scikit-image`, `pillow` and `libigl`:

1. `build_barrow_troll_body.py - body.npz` sculpts one closed skin (about 2.2 million triangles).
2. `dress_barrow_troll.py grow body.npz rock.npz` pushes stones, cracks, moss and fine roots out of the skin itself.
3. `thin_barrow_troll_body.py rock.npz rockmid.npz rlow.npz 5800 bumpy` thins it, keeping most triangles for face, hands and feet.
4. `dress_barrow_troll.py paint body.npz rlow.npz dressed.npz` unwraps him, adds the moss tufts, roots, sapling, dagger and ring, and paints the one atlas.
5. `rig_barrow_troll_body.py body.npz mid.npz dressed.npz staged/barrow-troll-old-moves.glb out.glb` adds bones and moves
   (`mid.npz` is the plain body thinned: step 3 on `body.npz`, without `bumpy`).
6. `dress_barrow_troll.py far dressed.npz dfar.npz`, then step 5 on it, makes the light far version.

The result is copied by hand to `docs/world/models/animals/barrow-troll.glb` (8,772 triangles, 1.36 MB).
`staged/barrow-troll-old-moves.glb` is the first troll, kept because his moves are borrowed (the Minotaur's too).
`staged/barrow-troll-body.glb` is the plain shape, `staged/barrow-troll-dressed.glb` a copy of the one in the game, and
`staged/barrow-troll-dressed-far.glb` a light one (1,788 triangles, 0.49 MB) that nothing in the game can use yet: the
animals have no far-version switch. Pictures: `previews/barrow-troll-dressed-*`.

Two things that mattered: the arm melts into the trunk from well below the armpit (`build`), and the skin there follows the
bones more softly than elsewhere (`wide` in the rig script), or a deep crease opens when an arm goes up. The skin is
two-sided, so a fold at the hip never shows as a hole; the moss tufts are one-sided, or they read as shingles.

Known faults: a faint line behind the shoulder at the top of the big swing, and the skin's pattern stretches there; his death
leaves him doubled over, not lying down (the first troll's move did the same); moss greyer and flatter than the sheet's; a
little over the 8,000 triangles asked for. Seen in Blender only, not in the running game on a phone or in a browser.
