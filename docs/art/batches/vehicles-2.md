# vehicles-2: Reach Flyer, Steppe Hauler, Old Smoke

Kind: vehicle. Started 23 Dec 2026. The three trains (VEH-01 to VEH-03), the first land vehicles
after the wagon (VEH-07). Each is its engine and tender only. Sheets drawn from each card plate
(`docs/art/renders/vehicle-veh-0N.png`) with the approved wagon sheet as the layout reference.

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 24 Dec 2026 | Approved, all three: "Approve all three". |
| B - models | 24 Dec 2026 | Approved, all three: "Yep" (to "are the models right to go in the game?"). |
| Wired in | 24 Dec 2026 | Designer chose real ownership ("2."): a bought train is dealt a card, and the train look wears that card's engine. |

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Sheet: Reach Flyer (Krea 3, 21:9 1K) | 441 | 8.0 |
| Sheet: Steppe Hauler (Krea 3, 21:9 1K) | 441 | 8.0 |
| Sheet: Old Smoke (Krea 3, 21:9 1K) | 441 | 8.0 |
| **Total** | 1,323 | 24.1 |

## Notes

- Reference pictures went to ElevenLabs by their public GitHub address
  (`creative_attach_reference_file`): the file-upload tool is refused by Auto mode. Rule added to
  the skill (550fa06a).
- The wagon sheet, not the bakery sheet, was the layout reference (a vehicle layout).
- Slips are written into each spec. Wheel arrangements follow the sheets, not the first spec.
- 24 Dec 2026, after Stop A: wheel counts corrected in the specs and the brief against the sheets (per side, front to back, engine only): Reach Flyer 2 small + 3 big (4-6-0, was 4-4-0); Steppe Hauler 2 small + 3 big (4-6-0, was 2-8-0, brief said 1 pony); Old Smoke 1 small + 1 big + 1 small under the cab (2-2-2, was 0-4-2, brief said 2 small at the front).
- No new swatches: `iron` and `timber`; paint and brass are tints.
- 24 Dec 2026, models: built one at a time with `tools/blender/vehicles/build_<id>.py` on the shared `train_kit.py` (atlas, wheels, empties, checks);
  `preview_train.py` takes the previews; `contact_sheet.py --vehicle <id>` makes the sheet beside the approved look sheet. Models wait in `tools/blender/vehicles/staged/`.
  Reach Flyer 8,050 triangles, 0.79 MB; Steppe Hauler 9,968, 0.95 MB; Old Smoke 6,166, 0.64 MB. All checks print PASS (names, wheel `r` and axle origins, wheel counts a side, length, chimney height, budget).
- Palette gaps filled in the kit: Reach Flyer's palette has no `timber` box (steppe-hauler's is borrowed); Steppe Hauler's has no `paint` box (its slate is `iron` shifted toward blue).
- The rails in the previews are the preview's own; the models carry none (the game lays the railway).
- `tools/art-pipeline.mjs`: a `vehicle-*` brief now counts for any item whose id it names (the batch brief is called `vehicle-2-trains`).
- Wired in 24 Dec 2026: models moved out of `staged/` to `docs/world/models/vehicles/` (the scripts write there now); `components.json vehicleModel.heroes.models` has the three engines
  (the model id is the card id); `table.js dealCard` deals a card of the mode when a town first buys a train (Law 14.5.3 is Open; the interim is the ship's: draw until one of the mode turns up that
  no town holds, here from the seed and the seat so no die is thrown and a game replays), kept on `town.vehicleCards`; `traffic.js` puts that card's model on the look; `vehicleform.js wearTrain`
  wears it in place of the built engine and tender (wagons stay built), its wheels roll and its smoke leaves the `smoke` empty. The card's printed numbers are not played; the mode's rules are.
- A town cannot send a train yet (`table.js`: a rail depot cannot be built), so no train reaches the road in a played game until that gate opens; the proofs set the trader by hand.
- 25 Dec 2026, moving parts and the cab: rods and pistons split off the three engines as pieces of their own, empties for steam, whistle and the driver, and one set of cab fittings
  (`build_cab_fittings.py`), all staged in `docs/world/models/vehicles/next/`. The motion is `docs/js/steam.js`, the driving `docs/js/drive.js`, the controls `docs/js/cab.js`, the numbers
  `components.json world.drive`. Off until the designer approves it (`world.drive.live`); `?drive=on` shows it. `node tools/check-drive.mjs` drives every railway; `docs/world/cab.html` shows the controls alone.
