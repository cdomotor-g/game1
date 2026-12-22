# Blender brief: batch 14 — the sand pit, the mine and the oil derrick

Written 22 Dec 2026 for the `art-pipeline` skill's batch 14. Same rules as batches 1 to 13. Push straight to
`main`, no pull request. Sheets: `docs/art/sheets/{sand-pit,mine,oil-derrick}.png` and `.md` (status: waiting for the
designer). Cards (landed): `docs/art/renders/tile-{sand-pit,mine,oil-derrick}.png`.

## Fit first (from the built model, never by eye)

Built models reshaped to the sheets on 22 Dec 2026 (`data/buildings.json`); `node tools/build-models.mjs` passes.

| Building | Hall it is fitted to (gable w x length m) | Storeys | Door x (m, from the hall's centre) | Tile | `walls` to give it |
|---|---|---|---|---|---|
| sand-pit | 3.0 x 4.0, thatched plank shed, `front: "gable"` | 1 | 0 | pair, 2 cells | [3.0, 4.0] |
| mine | 3.4 x 3.6, the hill's body, portal is the door, `front: "gable"` | 1 | 0 | pair, 2 cells | [3.4, 3.6] |
| oil-derrick | 3.2 x 4.0, plank engine house, `front: "gable"` | 1 | 0 | rhombus, 4 cells | [3.2, 4.0] |

## The three

- **Sand pit** (`build_sand_pit.py`, `sand-pit-planks`): vertical-plank shed under 40 degree thatch with cutout straw, plank door,
  sieve table with sand heap and spade at the front left, plank walkway and barrow over the pit's near end, stepped sand pit along
  the right wall, sacks at the back. Swatches: `timber`, `thatch`, `sand`, `iron`.
- **Mine** (`build_mine.py`, `mine-hill`): a grassy rocky hill (one height-field) with a rock face and a timber portal for its
  centred door, rails, cart, scree, sorting bench, and a head-frame with windlass beside it. Swatches: `rock`, `grass` (new, 22 Dec),
  `timber`, `iron`; dark/ochre/pale ore colours judged by eye.
- **Oil derrick** (`build_oil_derrick.py`, `oil-derrick-timber`): plank engine house, 30 degree shingle roof, iron stovepipe with a
  `smoke_point`, a four-legged cross-braced timber derrick, walking beam over an oil pool, two riveted iron tanks in a brick bund.
  Swatches: `timber`, `shingle`, `iron`; brick drawn in code (`tex_brick`, no brick swatch); oil, tar and pool stones judged by eye.

## State

Models are in `tools/blender/staged/<building id>.glb` (the name `tools/art-pipeline.mjs` looks for; the model id is its script's default file name) and **not wired in**: no `hero`, no `components.json` entry. Previews are in
`docs/world/models/buildings/previews/` (`<id>-*.png` and `<id>-contact-sheet.png`). Wire in only on the designer's word, as in
`tools/blender/GUIDE.md` *Putting it in the game*, moving each file to `docs/world/models/buildings/` by running its script without
`--out`.
