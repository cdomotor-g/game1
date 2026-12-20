# Brief: re-texture the Cinder Wolf, Stone Boar and Forge Wight with painted swatches

The designer asked (20 Dec 2026) for tiling painted swatches for the five monsters the game
needs now, and for the models to use them. The swatches are made and in the repo:
`docs/art/swatches/` (README, section *The nine creature swatches*; strip
`preview-creatures.png`). The wolf, the boar and the wight were built before they existed, with
skins made in code. This brief swaps those skins for the painted ones. Read
`tools/blender/monsters/README.md` and `tools/blender/GUIDE.md` first.

**One monster at a time, then stop for the designer's look**, in this order:

| Monster | File | Swatches | Tint to (spec hex in `docs/art/sheets/monster-<id>.md`) |
| --- | --- | --- | --- |
| Cinder Wolf | `build_cinder_wolf.py` | `fur` (coat), `embers` (burning back and mane, also the emissive map), `bone` (teeth, claws, ribs) | the spec's fur, ember and bone colours |
| Stone Boar | `build_stone_boar.py` | `hide` (skin), `boulder` (stone back plates), `moss` (moss on the plates), `bone` (tusks) | the spec's hide, stone, moss and tusk colours |
| Forge Wight | `build_forge_wight.py` | `armour` (plates, helm), `embers` only if a seam is painted not lit (the glow stays emissive) | the spec's iron and rust colours |

## What changes, and what must not

- **Only the atlas changes.** Same mesh, skeleton, bones, clips, weights, node names
  (`smoke_point`) and file path. The game wiring in `data/components.json` stays as it is.
- Build each atlas cell from its swatch: tint it by the spec colour over the swatch's average
  colour (the README table), and size the cell so the pattern matches the sheet (fur tufts about
  a hand long, bristles finer than the boar's stones). Keep the weathering in vertex colours.
- Keep the rules: one 1024 px atlas (JPEG, quality 74), at most one small cutout PNG, under
  8,000 triangles and under 1.5 MB (`animalModel.heroes.ownLookMaxMB`).
- Glow stays emissive, dimmer than the sheet where the brief already says so.

## Previews

For each monster, render the same views as before into `tools/blender/monsters/previews/`, and
add one **before and after** picture: `<id>-before-after.png`, the old front-corner render on the
left and the new one on the right, same camera and light. Rebuild `<id>-contact-sheet.png`.
Copy the contact sheet and the before-and-after picture to
`/mnt/project-files/game1-look-mockups/monsters/` if that folder is there. Say the file size and
triangle count in the report.

Run `node tools/build-animals.mjs --check` (it checks an `ownLook` model: there, under the size
limit, every clip present), commit, `git pull --rebase origin main`, push to `main`, and stop.

## The troll and the drake

They are not in this brief: `monster-2-forge-wight-barrow-troll-ash-drake.md` builds them with
their swatches from the start (troll: `troll-skin`, `moss`, `bone`; drake: `scales`, `embers` in
the cracks, `bone`).
