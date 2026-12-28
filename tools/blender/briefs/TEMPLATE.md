# Blender brief: batch N — <building>, <building>, <building>

Copy this for each new batch. Fill every line in the table before any modelling starts.

## Fit first (from the built model, never by eye)

Run `node tools/build-models.mjs` and read each building's room in
`docs/models/buildings/index.js`. The Blender model's walls are **exactly** this size.

| Building | Hall it is fitted to (w x d m) | Storeys | Door x (m, from the hall's centre) | Tile | `walls` to give it |
|---|---|---|---|---|---|
| <id> | | | | | [w, d] |

If the look sheet wants a different shape, change the built model in `data/buildings.json`
first, run `node tools/build-models.mjs`, and fill the table from the new room.
`build-models` fails a model whose walls fill less than 97% of its hall.

## Read first

1. `CLAUDE.md`, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it.
3. `docs/art/LOOK.md`, and each building's approved look sheet and spec in `docs/art/sheets/`.
4. `tools/blender/WEATHERING.md`. Write each building's age here, one line each: `<building>: established. <why>`.

## The rules

- One building at a time: build, export and preview one before the next.
- The spec wins where the picture slips.
- Keep to the plot (GUIDE, *Keep to the plot*).
- Previews go back with the report: a contact sheet per building.
- Wire in: `hero` on the building, an entry in `components.json buildingModel.heroes.models`,
  then `node tools/validate-data.mjs`, `node tools/build-models.mjs`, `node tools/build-data.mjs`,
  `node tools/sculpt-proof.mjs <id>`.
- Push straight to `main`, no pull request.
