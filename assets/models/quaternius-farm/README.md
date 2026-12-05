# Farm Animals, by Quaternius (two of seven used)

Seven low-poly farm animals: Cow, Horse, Llama, Pig, Pug, Sheep and Zebra.
`Preview.jpg` is the maker's own picture of the pack (its `Preview.gif`, first frame).

**Licence: CC0 1.0, public domain** (`License.txt`, the maker's own file). No
credit is required; credit is given here anyway.

**Where it came from.** The maker's page is
<https://quaternius.com/packs/farmanimal.html>, whose download is a Google Drive
folder; it was downloaded on 2026-12-05. The pack's FBX files hold only Idle and
Jump, so the two used here were exported from the maker's Blender files, which hold
Idle, Walk, WalkSlow, Run, Jump and Death. Blender 4.0, opened with
`blender -b --disable-autoexec`, exported each with
`bpy.ops.export_scene.gltf(export_format='GLTF_SEPARATE', export_animation_mode='ACTIONS')`,
and the binary was then put inside the `.gltf` as base64 so each file stands alone,
like the files of the other pack. Nothing else about them changed. The Blender
files' SHA-256: `Pig.blend` 8aec801123f31ca475000c738287dcd075dda6be4c5650c03b5657d801a847ef,
`Sheep.blend` d4f137f393e5b3e5ba28af0977efbaef6e0ba7a6682e35b35f868f5caff47c7e.

**Two of them are in the game.** `tools/build-animals.mjs` makes them into
`docs/world/models/animals/pig.glb` and `sheep.glb`. The pig is worn by the town's
pigs and the wild boar, the sheep by the town's sheep and the mouflon
(`components.json animalModel.heroes`). Neither file has an eating clip, so a
grazing pig or sheep plays Idle. The cow and horse are already in the game from the
other pack, and the game has no llama, pug or zebra. These source files are never edited.

| File | Animations |
| --- | --- |
| Pig.gltf | Death, Idle, Jump, Run, Walk, WalkSlow |
| Sheep.gltf | Death, Idle, Jump, Run, Walk, WalkSlow |
