# Blender brief: batch 15 — lighthouse, observatory, stables, theatre

Approved by the designer on 26 Dec 2026 (*Build all four, brass*). The models were staged in
`tools/blender/staged/` until the designer's word on them (*Put all four in*, the same day), and are now in
`docs/world/models/buildings/`.

## Fit first

When these were made none of the four was in `data/buildings.json`, so there was no built hall to read a size from. The specs give the
sizes; this table says how each model goes on its tile when it is wired in. Tiles were read from
`tools/lib/tiles.mjs` (a hex is 8 m across; the narrowest place, where two hexes meet, is 4.6 m).

| Building | Hall it is fitted to (w x d m) | Storeys | Door x | Tile | How it is fitted |
|---|---|---|---|---|---|
| lighthouse | 4.6 x 4.5 | 1 | 0 | pair | `walls` [4.6, 4.5], tower behind |
| observatory | 6 x 5.5 | 1 | 0 | pair | `walls` [6, 5.5], drum behind, hall set towards the front hex |
| stables | 5.5 x 12 | 1 | 0 | triad | `walls` [5.5, 12] |
| theatre | none (a ring) | 2 | 0 | triad | `fit` the 13 m ring onto the tile, so it is drawn at 0.62 of its spec size, as the cathedral is at 0.46 |

The values the print files were made with, for `hero` in the data when they are wired in (metres on the tile, `turn` -90,
which puts the front at -x). The buildings are not in the data, so each spec was made with `build-models.mjs --print-base` on a scratch copy
of the data and passed to `print_solid.py` with `--scenery`:

| Building | `fit` | `onto` | Scale |
|---|---|---|---|
| lighthouse | [-3, 3, -4.95, 5.35] | [-5.7, 4.6, -3, 3] | 1 |
| observatory | [-3, 3, -5.68, 5.68] | [-5.752, 4.472, -2.7, 2.7] | 0.9 |
| stables | [-3, 3, -6, 6] | [-5.52, 5.52, -4.38, 1.14] | 0.92 |
| theatre | [-6.5, 6.5, -6.5, 6.5] | [-4.23, 3.83, -4.03, 4.03] | 0.62 |

All at `--voxel 0.10`, the observatory at 0.12 (0.14 left it not closed).

## Read first

1. `CLAUDE.md`, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it.
3. `docs/art/LOOK.md`, and each building's approved look sheet and spec in `docs/art/sheets/`.

## The rules

- One building at a time: build, export and preview one before the next.
- The spec wins where the picture slips.
- Keep to the plot (GUIDE, *Keep to the plot*).
- Pieces that move are nodes of their own with their pivot at the origin: the lighthouse's `lamp`, the observatory's
  `dome` (with its telescope), the stables' and theatre's `door-l` and `door-r`, the theatre's `flag`.
- Shared builders for this batch are in `tools/blender/round_kit.py`.
- Previews go back with the report: a contact sheet per building, and a print sheet per STL.
- Nothing is wired in before the designer's yes.
