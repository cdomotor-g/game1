# Plates that break the look (audit, 17 Dec 2026)

A list only: nothing here has been redrawn or changed. Each line is a plate drawn before
[`LOOK.md`](LOOK.md) existed, checked by eye against it. **Small** means you notice it if
you look for it; **obvious** means it is the first thing you see.

## Count

| Looked at | Plates | Break the look |
|---|---|---|
| Building tiles (`tile-*`) | 45 | 9 |
| Event cards (`event-*`) | 38 | 5 |
| Port cards (`port-*`) | 47 | 0 (all map pieces, no buildings) |
| **All** | **130** | **14** |

The two Blender models (`house-timber-thatch`, `hut-log-thatch`) also break rule 1: both
doors are on a long side under the low eave. That is being fixed separately and is not
counted above.

## The worst

| Plate | What breaks | How bad |
|---|---|---|
| `tile-granary` | Not the house style at all: woodcut look, bold outlines, flat colour, yellow ground, a mark like a signature. (Door on the gable is right.) | Obvious |
| `tile-warehouse` | Not the house style: woodcut look, flat blue, heavy black, white ground. (Door on the gable is right.) | Obvious |
| `tile-barracks` | Not the house style: flat colour, cold blue walls, green ground, a frame border. | Obvious |
| `tile-timber-house` | Door on the long side just under the eave, one storey (the data says two). Same fault as the Blender house. | Obvious |
| `tile-brewery` | Door on the long side under a low eave, one storey. | Obvious |
| `tile-dairy` | Door on the long side under a low eave. | Obvious |
| `event-blood-moon` | Thatched stone barn, door on the long side under a low eave. | Obvious |
| `event-raiders` | Thatched stone cottage, door on the long side under a low eave. | Obvious |

## The rest

| Plate | What breaks | How bad |
|---|---|---|
| `tile-farm` | Barn doors on the long side under a low eave. | Small |
| `tile-rail-depot` | Double doors on the long side under a low eave. | Small |
| `tile-hut` | Door on the gable is right, but it shows a stone stovepipe through the ridge and no window. `LOOK.md` says a smoke hole in the back gable and one window, as the Blender hut has. | Small |
| `event-marsh-ague` | Cottages in the scene with doors on the long side under the eave. | Small (background) |
| `event-long-summer` | Barn with its door on the long side. | Small |
| `event-glut` | Warehouse loading doors on the long side. | Small (background) |

## Passed

Doors on a gable, or two storeys, or under their own porch: `tile-bakery`, `tile-brick-house`,
`tile-embassy`, `tile-manor`, `tile-mill`, `tile-tailor`, `tile-town-hall`,
`tile-trading-house`, `event-dragon-sighting`, `event-festival`, `event-grey-pox`,
`event-plague`. Every other tile and event shows no building, or one too small to judge.

## Not checked

- **Tiles not drawn yet** (nothing to check): brickworks, glassworks, blacksmith, carpenter,
  weaver, tannery, guildhall, bank, inn, infirmary, watchtower, road, rail, bridge. Their
  briefs in `docs/art/prompts/buildingtiles.md` should follow `LOOK.md` before they are drawn.
- **Decks with no buildings in them**: characters, monsters, items, tools, spells,
  talismans, vehicles, modifications, people.
- Checked from the small copies in `docs/book/art/`, not the full plates.
