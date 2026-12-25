# ships-1: the five ships and the river barge

Kind: vehicles (Gullwing VEH-04, Saltreach Pride VEH-05, Ember Coast Trader VEH-06, The Red Lantern VEH-14,
The Carrion Queen VEH-15), and the river barge, which has no card. Started 26 Dec 2026. The designer said
*go ahead* to look sheets for the ships and barge; building and putting them in the game each wait for a yes.

![The six look sheets](ships-1-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 26 Dec 2026 | |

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
