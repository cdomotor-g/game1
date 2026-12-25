# railway-1: passenger station, railway signal, buffer stop

Kind: building (station) and vehicle-sized props (signal, buffer stop). Started 25 Dec 2026. The
designer asked for "train stations and tracks" and picked the whole of it, new models included.
All three are scenery beside a town's rail depot: no rule, no card, no tile.

![The three look sheets](railway-1-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 25 Dec 2026 | Approved, all three, models and STLs: *Approve all three*. |
| B - models | 25 Dec 2026 | Approved: the three models and their prints (*Approved*). |
| Wired in | 25 Dec 2026 | *Put them in*. All three stand in every town with a depot (`docs/js/trackside.js`, `components.json world.station.props`); the prints are in `docs/models/railway/`, on the models page. |

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Sheet: station (Krea 3, 21:9 1K) | 294 | 5.3 |
| Sheet: railway signal (Krea 3, 21:9 1K) | 294 | 5.3 |
| Sheet: buffer stop (Krea 3, 21:9 1K) | 294 | 5.3 |
| **Total** | 882 | 16.0 |

## Notes

- One reference for all three, the approved rail depot sheet, so the brick, slate and timber are
  the depot's own.
- Slips are written into each spec. The signal's arm is a separate piece, so the game can drop it
  for a train.
- After Stop A: the brief is `tools/blender/briefs/railway-1.md`. One fresh session on the designer's PC
  builds the three models and their STLs from it, and stops for Stop B before anything goes in the game.
- The station's platform changes sides (left, seen from the front) so that it meets the train where the
  station stands. The signal and the buffer stop print at twice the town's scale, being too thin at its own.
- Where the picture service's own address is blocked, its status answer gives a second one
  (`fallback_download_url`) that works.
- Stop B, 25 Dec 2026: scripts, models, STLs, reports and pictures are all in `tools/blender/railway/` (`staged/`, `print/`, `previews/`;
  `make_previews.sh` and `make_print_previews.sh` take the pictures, `compose_sheets.py` makes the sheets).
  Models (GLB, one atlas): buffer stop 1,728 triangles / 0.18 MB (512 px), railway signal 1,460 / 0.17 MB (512 px; `body` 1,086 + `arm` 374,
  arm clear of the body level and dropped 45 degrees), station 6,742 / 0.68 MB (1024 px).
  STLs: station 13.6 x 20.7 x 15.2 mm (the town's 2.0875 mm/m), buffer stop 14.1 x 17.4 x 10.0 mm and signal post 9.9 x 23.9 x 1.6 mm
  (lying on its back) with base 10.7 x 10.7 x 5.1 mm (twice that, 4.175 mm/m). All four `"ok": true`. `print_solid.py` got `--scenery SPEC.json`
  and an `OVERRIDES["station"]` entry (the platform and the space under the canopy solid, three pointed-arch recesses, raised clock disc and
  name plate); the hut run before and after gives the same report and a byte-identical STL.
- The buffer stop's wedges leave 0.3 % of its surface as 0.1 mm stair-steps under the beam's ends; the signal post has no base, so the bed
  is its base and its flat back is checked separately. No name on the signal's parts (not asked for); BUFFER / STOP fits at 2.4 mm, letters condensed.
- Wired in, 25 Dec 2026, from the repository alone (no Blender needed): the town's name is painted pale on the station's board (ink on the dark board could not be read), the
  arm drops while a train is on the line and is level otherwise, and the lamps glow after dark. `node tools/station-proof.mjs` photographs all of it, computer and phone.
