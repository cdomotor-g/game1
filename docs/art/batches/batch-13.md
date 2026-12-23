# batch-13: lumber camp, quarry, clay pit

Kind: building. Sheets, cards, palettes and the brief were approved on 20 Dec 2026 (before this log).

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 20 Dec 2026 | Approved as drawn (spec wins over slips). |
| B - models | 23 Dec 2026 | Built and previewed. The designer then said "Wire them in please". |
| Wired in | 23 Dec 2026 | `lumber-camp-log`, `quarry-stone`, `clay-pit-boards` in `docs/world/models/buildings/`, `hero` on each building, entries in `components.json`. `sculpt-proof` was tried and timed out waiting for the page's fonts, so it did not run. |

## Credits

No pictures were drawn in this run (sheets, cards and swatches were already landed): 0 credits, 0 US cents.

## Notes

- 23 Dec 2026: models built in `tools/blender/build_{lumber_camp,quarry,clay_pit}.py`, staged as `tools/blender/staged/{lumber-camp,quarry,clay-pit}.glb` (model ids `lumber-camp-log`, `quarry-stone`, `clay-pit-boards`): lumber camp 5,800 triangles / 0.61 MB, quarry 5,078 / 0.58 MB, clay pit 5,722 / 0.65 MB (one 1024 px atlas each). Built models in `data/buildings.json` reshaped to the sheets (halls 3.6 x 4.4, 3.4 x 4.0, 3.0 x 4.0, gable fronts); `build-models` passes. `sculpt-proof` not run.
- Weak spots: lumber camp shingles read as fine siding and the log ends are plain orange discs; quarry rock texture is stretched and the derrick hides the side window; clay pit's pit sides read as stone, not wet clay, and its roof is yellower than the sheet.
