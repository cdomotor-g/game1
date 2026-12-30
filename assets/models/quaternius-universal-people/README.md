# Universal People, put together from three Quaternius packs

Four outfitted adults with heads, hair and a human skeleton, each with the
animations the 3D world plays. They are made from the free "Standard" downloads
of three packs by Quaternius, all **CC0 1.0, public domain** (the maker's licence
files are here, one per pack). No credit is required; credit is given here anyway.

| Pack | Page | What is used |
| --- | --- | --- |
| Universal Base Characters | <https://quaternius.itch.io/universal-base-characters> | the head (cut from the body mesh), eyes, eyebrows and two hairstyles and a beard |
| Modular Character Outfits - Fantasy | <https://quaternius.itch.io/modular-character-outfits-fantasy> | the peasant and ranger outfits, man and woman |
| Universal Animation Library | <https://quaternius.itch.io/universal-animation-library> | the clips the world plays (`personModel.heroes.clips`) |

**Where they came from.** Each pack's page offers a free "Download Now" button
for its Standard zip (122 MB, 280 MB and 15 MB). They were taken on 2026-12-05.
The paid Source and Pro editions hold the rest of the outfits (a knight, a mage,
a merchant) and could be added the same way.

**These files are not the packs' own: they are put together by a person.**
`tools/prep/prep-people.mjs` (`cd tools/prep && npm install`, then give it the
folder the three zips were unpacked into) writes `<model id>.glb` here:
the outfit's meshes, the base character's head cut out by skin weight, the hair,
all rebound to the outfit's one 65-bone skeleton by bone name, the clips moved
onto it by name, the vertex colours dropped (they are masks for the packs' own
shaders and paint a figure black in a viewer that multiplies by them), and the
colour textures cut to 1024 pixels (the packs ship 2K and 4K colour, normal and
roughness maps of 5 to 14 MB each). The meshes, bones, weights and clips are the
maker's, unchanged. CI never runs the prep; `tools/build-people.mjs` takes these
files and writes `docs/world/models/people/`, and CI checks that.

**`corin-vale.glb` is ours, not a pack's.** Corin Vale, modelled in Blender on `ranger-man`'s body, skeleton and
clips by `tools/blender/characters/build_villager_rebuild.py` (round 8, approved 25 Dec 2026), and copied here from
`tools/blender/characters/staged/living-test-villager-colab.glb`. Everything he is made from is CC0 or made in this
repository.

**`athena-mentor.glb` and `athena-goddess.glb` are ours too**, on the packs' `ranger-man` and `ranger-woman` bodies,
skeletons and clips: Athena's two forms, by `tools/blender/characters/build_athena_mentor.py` and `build_athena_goddess.py`,
copied here from `tools/blender/characters/staged/`. They are worn only while `personModel.heroes.forms` is switched on.

**`odysseus.glb` is ours as well**, on `ranger-man`'s body, skeleton and clips, by `tools/blender/characters/build_odysseus.py`
(approved 26 Dec 2026), copied here from `tools/blender/characters/staged/`.

**`penelope.glb` is ours as well**, on `ranger-woman`'s body, skeleton and clips, by `tools/blender/characters/build_penelope.py`
(approved 26 Dec 2026), copied here from `tools/blender/characters/staged/`.

**`telemachus.glb` is ours as well**, on `ranger-man`'s body, skeleton and clips, by `tools/blender/characters/build_telemachus.py`
(approved 27 Dec 2026), copied here from `tools/blender/characters/staged/`.

**`theseus.glb` is ours as well**, on `ranger-man`'s body, skeleton and clips, by `tools/blender/characters/build_theseus.py`
(approved 29 Dec 2026), copied here from `tools/blender/characters/staged/`.

**`ariadne.glb` is ours as well**, on `ranger-woman`'s body, skeleton and clips, by `tools/blender/characters/build_ariadne.py`
(approved 29 Dec 2026), copied here from `tools/blender/characters/staged/`.

The packs' earlier stand-ins, six chunky RPG characters, stay in
`../quaternius-rpg-characters/`, kept and unused.
