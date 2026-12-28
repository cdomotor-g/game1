# ships-1: the five ships and the river barge

Kind: vehicles (Gullwing VEH-04, Saltreach Pride VEH-05, Ember Coast Trader VEH-06, The Red Lantern VEH-14,
The Carrion Queen VEH-15), and the river barge, which has no card. Started 26 Dec 2026. The designer said
*go ahead* to look sheets for the ships and barge; building and putting them in the game each wait for a yes.

![The six look sheets](ships-1-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 26 Dec 2026 | *Barge and Gullwing*: those two first, models and prints. The other four wait. |
| B - models and prints | 26 Dec 2026 | *These are great. Wire in as they are if not already and continue with next lot*: Gullwing and the barge go live as they are; the other four are built next. |
| C - Gullwing and the barge in the running game | 26 Dec 2026 | Live, on the word at stop B. |
| D - the other four in the running game, to sail | 27 Dec 2026 | *Four ships*: all four go live, with steering, and join easy mode. |

## Sizes

| | Hull | Height, bottom to top | Carries |
| --- | --- | --- | --- |
| [Gullwing](../sheets/gullwing.md) | 14 x 3.4 m | 11 m | 30 t |
| [Saltreach Pride](../sheets/saltreach-pride.md) | 18 x 5.1 m | 14 m | 80 t |
| [Ember Coast Trader](../sheets/ember-coast-trader.md) | 12 x 3.8 m | 9.2 m | 55 t |
| [The Red Lantern](../sheets/red-lantern.md) | 19 x 4.4 m | 12.4 m | 70 t |
| [The Carrion Queen](../sheets/carrion-queen.md) | 19 x 4.4 m | 15 m | 45 t |
| [River barge](../sheets/river-barge.md) | 11 x 3.6 m | 4.0 m | 30 t |

They are toy-sized for what they carry, as the whole world is: the harbour's quay is 12.9 m long, and today's
drawn ship is 11 m and the barge 7 m (`components.json townLife.traffic.looks`).

## In the game

A ship card wears its own model, the moment its file and its entry in `components.json vehicleModel.heroes.models` are
there (`docs/js/vehicleform.js wearBoat`); a town is dealt one of the ship cards when it buys a ship. All five are in
(27 Dec 2026); a ship with no model of its own would wear Gullwing. Every barge is the river barge. The hold shows full from a
quarter of what she carries, half from anything less, and bare when empty. At rest a boat lies along the water in a berth of her own.

## Models

Built from [the brief](../../../tools/blender/briefs/ships-1.md) in `tools/blender/ships/`, staged there and copied to `docs/world/models/vehicles/` when it goes live. `node tools/check-vehicles.mjs` checks it, and
`tools/nobrowser/ships-proof.cjs` photographs it in the running game (moored, laden, coming home, far off, dusk, night).

| | Triangles, near | Far copy | File | Print, 4.175 mm to the metre |
| --- | --- | --- | --- | --- |
| Gullwing | 8,343 | 463 | 0.87 MB | 70 x 17 x 45 mm |
| River barge | 7,889 at once (full load) | 368 | 1.01 MB | 48 x 20 x 18 mm |

![Gullwing](../../../tools/blender/ships/previews/gullwing-contact-sheet.jpg)
![River barge](../../../tools/blender/ships/previews/river-barge-contact-sheet.jpg)
![Beside the game's boats today](../../../tools/blender/ships/previews/ships-beside-today.jpg)
![Prints](../../../tools/blender/ships/previews/ships-prints.jpg)

The pictures are Blender's, in the game's own light, not taken in the running game. Both prints pass every check
(one watertight piece, nothing starting in mid-air); nothing has been printed on a real printer. No patch-by-patch
colour check was run: `airships/colour_check.py` only knows the airships.

What is still off: the lanterns on Gullwing's masts are smaller than drawn, and she is darker and plainer than the
drawing in the game's light; close up, the cross seams of her sails read a little like tiles. The barge's steering oar
trails behind where the drawing has it down the stern, its net stands off the load between the high points, and barrels
show their flat sides close up. The prints leave out ropes, the oar's trail and the ladders, and float in a base that is the water.

### Sails: what the other four ships should start from

- One double-sided sheet to a sail (`ship_kit.sail`), about 100 triangles: a belly, a hollow back edge and a dropped foot.
- Tall upright cloths with fine, pale, stitched seams. Dark seams read as planks and strong cross seams as bricks.
- Swing every sail about 8 degrees, or the ship has none when seen from ahead.
- Ropes are three-sided tubes; a rope to a spar that swings is drawn on the ship, not the spar. Round spars need their
  grain turned along them.
- For the print a sail becomes a flat slab in line with the keel on thin arched webs, masts are thickened to 0.25 m radius, ropes go,
  and the hull sits in a base from 0.5 m below the water. A wide bow flare needs a straight first 2 mm and a steeper wedge.
- Cargo reads as cargo when a bundle is a square, creased parcel with a rope each way. Rounded ones read as gourds.

## The other four ships (26 Dec 2026)

Built from their sheets, and **in the game since 27 Dec 2026**, on the designer's word *Four ships*, to sail by hand
(`components.json world.rove.kinds.sail`). Builders `tools/blender/ships/build_<id>.py` on a shared `hull.py`; models in `staged/`, sheets in `previews/<id>-contact-sheet.jpg`.

| Ship | Long, tall (m) | Triangles near, far | File |
| --- | --- | --- | --- |
| Saltreach Pride | 20.8, 12.7 | 12,732 shown at once | 1.41 MB |
| Ember Coast Trader | 13.5, 8.5 | 8,640, 787 | 0.95 MB |
| The Red Lantern | 19.7, 11.7 | 12,755 | 1.36 MB |
| The Carrion Queen | 22.0, 13.8 | 13,828, 942 | 1.36 MB |

- **Saltreach Pride has two sets of sails**, `sails-rolled` (moored, as drawn) and `sails-set` (away). The page shows one of them, and swings the set ones with her yards.
- **The Carrion Queen's rags are cut as shape**, not as a see-through picture, so nothing has to be sorted on a phone.
- Three files are over the 1.25 MB the first two kept to; the rigging is the weight.
- **Prints:** one watertight piece each, nothing starting in mid-air. An open-planked hull printed as bare ribs until `hold()` in
  `ship_print.py` filled it; yards and bows stand on thin webs. The STLs are in `docs/models/ships/`. The Carrion Queen's was fragile until 29 Dec 2026:
  now all her rope is left out (`ropes=False`), her masts, sails and webs are about half a millimetre thicker, and the small holes in her rags are closed (`close`). No loose bits are dropped any more (25,395 before). Nobody has printed any yet.
- Tried in a private copy of the game at Istanbul, Venice and the harbour with `ships-proof.cjs`: moored, away, near and far, dusk and night.
- **Red Lantern's colours (29 Dec 2026):** her hull is the honey-gold and her sails the red of the approved sheet; before, the game's light turned both brown.
- **Still off:** the Carrion Queen's red bottom hides below the water.
- **Gullwing's steering (29 Dec 2026):** built on `kinds.sail`, **switched off** (`ships.gullwing.live` false) and left out of easy mode until the designer says; `?rove=on` tries her.
  Her main boom swings over the helm, so the helmsman stands on the side the sail is not and ducks as it comes across (`duck`).
- **Berths (29 Dec 2026):** a boat lies clear of buildings, building sites, and dug ground, loose stone and landings standing in the shallows, in every town;
  `tools/nobrowser/berth-proof.cjs` measures it.

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Six sheets (Krea 3, 21:9 1K, two references each: the card plate or the dock, and an approved sheet) | 6 x 441 | 47.6 |
| Redraw: Ember Coast Trader | 294 | 5.3 |
| Redraw: river barge | 294 | 5.3 |
| **Total** | 3,234 | 58.2 |

## Notes

- **Redrawn once each:** the Ember Coast Trader (bow and stern were the same picture, with a rudder on the bow) and
  the barge (the stern view had the cargo where the shelter stands). What is still wrong is in each spec's slips.
- **For the game step:** a boat asks for a ring of clear water of `hullRoomM` 5 m (`afloat` in `docs/js/world.js`).
  A 19 m hull needs about 9.5 m, or it will put its ends through the bank.
- **For the game step:** `specOf` in `docs/js/traffic.js` gives a card's own model to trains and airships only; ships need
  the same line. The barge has no card, so its model goes on the barge's look, not on a vehicle.
- **Far copies are new.** No vehicle has a light copy yet, so the page has to learn to swap to one.
- `elevenlabsusercontent.com` is refused to a cloud session; the `storage.googleapis.com` link beside it works.
