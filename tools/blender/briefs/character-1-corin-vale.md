# Blender brief: character trial 1 — Corin Vale (CHR-01)

The first hero to get their own model. **One hero only**: build Corin, send the previews,
and stop. The designer looks at Corin before any other hero is started.

## What this is for

Every hero already stands in the 3D world as a sculpted Quaternius person, dressed by
`figure` in `data/characters.json`: Corin wears the ranger body (`ranger-man`) with the
cloak dyed grey-green. That is the fallback and it stays. This trial makes Corin their **own**
model: their cloak, hair, waistcoat, satchel and staff, on the **same skeleton and the same
clips** the world already plays, so nothing in the game's code has to change to wear it.

## Read first

1. `CLAUDE.md`, the parts "A person is a sculpted body, sized and coloured by their people"
   and "An animal or a person is rounded, lit and drawn".
2. `tools/blender/GUIDE.md`: the building lessons (generated textures, one atlas, weathering
   you can see at game distance, cutout cards, previews). The fit rules there are for
   buildings; this brief gives the fit rules for a person.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. **The look sheet and spec: `docs/art/sheets/character-corin-vale.png` and `.md`.** Match
   the front, the side and the back. Where the picture and the spec disagree, follow the spec.
   **Wait until the `.md` says the designer has approved it.**
5. `assets/models/quaternius-universal-people/README.md`: where the people came from.

## Start from the body the game already wears

Do not model a body. Start from `assets/models/quaternius-universal-people/ranger-man.glb`
(the designer may ask for `ranger-woman.glb` instead: use whichever the sheet's `.md` says).

- **Keep, unchanged:** the 65-bone skeleton (`root`, `pelvis`, `spine_01`..`03`, `neck_01`,
  `Head`, `hand_r` and the rest), the head and face mesh (`Face`, `Face.001`, the eyes), the
  hands, and these clips with these names: `Idle_Loop`, `Walk_Loop`, `Jog_Fwd_Loop`,
  `Fixing_Kneeling`, `Sword_Attack`, `Interact`, `PickUp_Table`
  (`data/components.json personModel.heroes.clips`). The game finds the hand by the bone name
  `hand_r` and puts a held tool on it.
- **Keep the materials the game recolours, by name:** a skin material whose name has
  `Regular` or `Superhero` in it, and hair whose name has `Hair` in it. The game tints skin by
  the people's colour and hair by `form.hair`, by those words.
- **Replace:** the ranger outfit meshes (`Male_Ranger_*`) with Corin's clothes, and the
  short hair with Corin's shoulder-length wavy hair.

## What to make (from the spec)

| Part | How |
| --- | --- |
| Cloak | One mesh, open at the front, hood down on the back, to mid-calf. Skinned to the spine, clavicle and upper-arm bones, with weights copied from the body (Data Transfer, nearest face interpolated) and then smoothed, so it follows the walk without tearing. A ragged hem: cutout cards (`alphaMode: MASK`, cutoff 0.5, double sided) like the thatch edge, never a zigzag of triangles. Patches are painted into the atlas, with stitching. |
| Hair | Shoulder-length, wavy, dark brown, as hair cards with a cutout. Name its material with `Hair` in it and paint it light grey with the strands' shading, so the game's hair colour multiplies it (CLAUDE.md: the hair material is painted light grey for the purpose). Weighted to `Head` and `neck_01`. |
| Shirt, waistcoat, breeches, wraps, boots | Shaped over the body and skinned with weights copied from it. Hide or delete body faces under clothes so nothing pokes through in any clip. |
| Neckerchief | A small knotted mesh weighted to `neck_01` and `spine_03`. |
| Satchel | On the **right** hip, strap over the **left** shoulder. Weighted to `pelvis` and `spine_01` so it rides the hip; letters showing at the top. |
| Staff | **Not part of the body.** Export it as its own small mesh, a node named `staff` with its grip at the origin and the staff along +Y, and say how long it is in metres. The game will hold it on `hand_r` the way it holds a worker's tool. |

## Rules for the file

- Metres, the same scale as `ranger-man.glb` (the game rescales it to the people's height,
  so keep the body's proportions and the bone lengths exactly as they are).
- Facing glTF +Z, like the source model.
- **One 1024 px atlas** for the clothes, hair and satchel, made in the script (numpy noise for
  wool, linen and leather; patches and stitches painted in). Weathering clear at game distance:
  a darker, dustier hem, worn knees, scuffed boot toes.
- **Budget: under 30,000 triangles and under 3 MB** for the whole figure, skeleton and clips
  included (the people the game wears are 19,000 to 32,000 triangles and about 3 MB).
- Every clip must play with nothing poking through: check the walk, the jog, the kneel and
  the swing, front and side.
- The script is plain Python (`bpy` + `numpy`) in `tools/blender/characters/build_corin_vale.py`,
  so the model is a diff, not a binary. It writes
  `assets/models/quaternius-universal-people/corin-vale.glb` (beside the other people, as a
  source file, never into `docs/` by hand).

## Previews (send them back with the report)

Render `tools/blender/characters/previews/corin-vale-*.png` and put them in one contact sheet:
front, right side, back and three-quarter at rest (`Idle_Loop`), beside the look sheet; a
strip of four frames of `Walk_Loop` and two of `Fixing_Kneeling`; and the figure next to
`ranger-man.glb` at the same scale. Copy the contact sheet to
`/mnt/project-files/game1-look-mockups/characters/` if that folder is there, and attach it.

## Wire it in (only after the designer approves the previews)

Not part of this trial; written here so the next step is known:

1. `data/components.json personModel.heroes.models`: add
   `"corin-vale": { "source": "corin-vale.glb", "hair": "man" }`.
2. `data/characters.json`, Corin's `figure`: `"model": "corin-vale"`, and drop `cloak` (the
   model has its own colours).
3. `node tools/build-people.mjs`, `node tools/validate-data.mjs`, `node tools/build-data.mjs`,
   then `node tools/people-proof.mjs` and look at it.
4. The staff: hold it on `hand_r` (a `staff` in `personModel.heroes.dress.held` and a shape in
   `townlife.js heldThing`), in the same push.

## Stop

Build Corin, send the contact sheet, and stop. No other hero, and nothing wired into the
game, until the designer says so.

Push straight to `main`, no pull request.
