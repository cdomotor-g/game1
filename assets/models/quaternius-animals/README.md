# Ultimate Animated Animals, by Quaternius (kept, not yet used)

Twelve low-poly animals, each one self-contained glTF file (the mesh, its
colours, a skeleton and its animations all inside it): Alpaca, Bull, Cow, Deer,
Donkey, Fox, Horse, Horse (white), Husky, Shiba Inu, Stag and Wolf. Every one
has Walk, Gallop, Idle, Eating, Death, a jump, hit reactions and an attack.
`Preview.jpg` is the maker's own picture of the set.

**Licence: CC0 1.0, public domain** (`License.txt`, the maker's own file). No
credit is required; credit is given here anyway.

**Where it came from.** The maker's page is
<https://quaternius.com/packs/ultimateanimatedanimals.html>, whose download is a
Google Drive folder. That folder refused downloads on 2026-12-04 (its daily
limit was spent), so the July 2021 edition was taken unchanged from a public
copy of the pack, the Git LFS store of `francisb1996/brave-chicken-assets`
(`quaternius/ultimate_animated_animals_july_2021/`). `Stag.gltf` matches the
fingerprint that copy's LFS pointer names exactly:
`222cc0873c5cc69f6c04ba0bafd1b30de0426e2bdc3891b33efdbc9b7275702a`.

**Eleven of them are in the game** (two more, the pig and the sheep, come from `../quaternius-farm/`). `tools/build-animals.mjs` makes the stag, deer, horse, white horse, bull, cow, fox, wolf, donkey, husky and Shiba Inu into `docs/world/models/animals/<id>.glb` (only the clips the world plays), and the 3D world puts them on the deer, horses, cattle, foxes, wolves and jackals, and on a town's donkeys and dogs (CLAUDE.md, *An animal or a person is rounded, lit and drawn*). The alpaca stays here only: the game has no alpaca for it to be. These source files are never edited.

| File | Triangles | Animations |
| --- | --- | --- |
| Alpaca.gltf | 2060 | 13 |
| Bull.gltf | 2418 | 13 |
| Cow.gltf | 2450 | 13 |
| Deer.gltf | 2098 | 13 |
| Donkey.gltf | 2000 | 13 |
| Fox.gltf | 1848 | 12 |
| Horse.gltf | 2182 | 13 |
| Horse_White.gltf | 2182 | 13 |
| Husky.gltf | 1920 | 12 |
| ShibaInu.gltf | 1950 | 12 |
| Stag.gltf | 3670 | 13 |
| Wolf.gltf | 1962 | 12 |
