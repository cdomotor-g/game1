# batch-12: charcoal kiln, steelworks, rail depot

Kind: building. Started 20 Dec 2026. All three have landed cards (`docs/art/renders/tile-<id>.png`).

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 20 Dec 2026 | Approved as drawn; the spec wins where the picture slips. |
| B - models | 23 Dec 2026 | Built and previewed. Approved: "Wire all three in". The kiln thatch colour and the depot crane wait for a later touch-up. |
| Wired in | 23 Dec 2026 | All three: `charcoal-kiln-timber`, `steelworks-brick`, `rail-depot-brick` in `docs/world/models/buildings/`, `hero` on each building, `heroes.models` entries in `components.json`. `sculpt-proof` not run (no Chromium here). |

## Credits

Sheets and cards were drawn in an earlier session and their credits were not written into this log. No picture was drawn in this run (the models use the repo's swatches; no new swatch).

| Picture | Credits | US cents |
| --- | --- | --- |
| This run (models only) | 0 | 0 |
| **Total (this run)** | 0 | 0 |

## Notes

- 23 Dec 2026: models built in `tools/blender/build_{charcoal_kiln,steelworks,rail_depot}.py` (the two brick ones share `tools/blender/brick_kit.py`), staged as `tools/blender/staged/<building id>.glb`, each one 1024 px atlas, two materials at most, none blended: charcoal kiln (`charcoal-kiln-timber`) 7,510 triangles / 0.77 MB, steelworks (`steelworks-brick`) 8,730 / 0.83 MB, rail depot (`rail-depot-brick`) 9,594 / 0.91 MB. Previews and a contact sheet each in `docs/world/models/buildings/previews/`.
- Built models in `data/buildings.json` reshaped to the sheets (gable fronts): kiln hall 3.2 x 3.6 with two earth heaps either side; steelworks hall 4.69 x 7.94, one 13.4 m chimney on the back gable, round furnace on the right at the back, coal heap and iron bars at the front; rail depot hall 4.2 x 7.4, timber platform on the right, cone-roofed tower at the back right, two rail slabs at the front. `build-models`, `validate-data`, `build-data`, `check-world`, `validate-art` pass. `sculpt-proof` not run (wiring step, and no Chromium here).
- Walls for wiring in: kiln [3.2, 3.6], steelworks [4.69, 7.94], depot [4.2, 7.4], all `doorAt` 0.
- Colours judged by eye: the furnace's faint glow (swatch 2 of the steelworks atlas), the stone for sills and bands (no palette entry), the kiln's straw cutout (the cutout PNG is the house straw, darkened with vertex colour), and brick/slate lightness (darkened to 0.8 to 0.88 against the sheets). Iron with no swatch of its own uses `steelworks.json` `iron`, as the brief says.
- Things to look at: the kiln's straw fringe still reads more yellow than the sheet's brown thatch; the depot's rails are only about 1 m long past the wall (the tile edge and the print inset stop them) and its crane is thin; the front opening's dark mouth is a dark panel, not a real tunnel; the kiln's two vents each carry a `smoke_point` (the second is exported as `smoke_point.001`).
