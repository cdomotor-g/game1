# ships-1: the five ships and the river barge

Kind: vehicles (Gullwing VEH-04, Saltreach Pride VEH-05, Ember Coast Trader VEH-06, The Red Lantern VEH-14,
The Carrion Queen VEH-15), and the river barge, which has no card. Started 26 Dec 2026. The designer said
*go ahead* to look sheets for the ships and barge; building and putting them in the game each wait for a yes.

![The six look sheets](ships-1-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 26 Dec 2026 | *Barge and Gullwing*: those two first, models and prints. The other four wait. |
| B - models and prints | 26 Dec 2026 | |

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

## Models

Built from [the brief](../../../tools/blender/briefs/ships-1.md) in `tools/blender/ships/`, staged there and in nothing the game reads.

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
