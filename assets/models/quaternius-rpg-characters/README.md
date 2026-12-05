# RPG Character Pack, by Quaternius

Six low-poly fantasy characters, each one self-contained glTF file (the mesh, its
painted 1024-pixel texture, one shared 32-bone skeleton and 11 to 15 animations
inside it): Cleric, Monk, Ranger, Rogue, Warrior and Wizard. `Preview.jpg` is the
maker's own picture of the set.

**Licence: CC0 1.0, public domain** (`License.txt`, the maker's own file). No
credit is required; credit is given here anyway.

**Where it came from.** The maker's page is
<https://quaternius.com/packs/rpgcharacters.html>, whose download is a public
Google Drive folder; the six files in its `glTF` folder were taken unchanged on
2026-12-05.

**All six are in the game.** `tools/build-people.mjs` makes each into
`docs/world/models/people/<id>.glb` (the weapon dropped, only the clips the world
plays kept), and the 3D world dresses its workers (monk, rogue, ranger) and its
players' figures (warrior, wizard, cleric) in them (CLAUDE.md, *A person is a
sculpted body*). These source files are never edited.

Not used: the pack's `Humanoid Rig Versions`, `FBX`, `OBJ`, `Blends` and `Textures`
folders (the same characters in other formats).
