# data/

Every rule that is a *number* or a *list* lives here, not in prose. The design docs
in `docs/` explain intent; these files are what the game actually runs on, and what
the web prototype and any future card/tile generator read.

## Files

| File | Collection | What it holds |
| --- | --- | --- |
| `manifest.json` | — | Index of every dataset, plus the cross-file reference checks |
| `rules.json` | — | Tunable constants: round phases, effort, food, carrying, rest, hirelings, market, victory |
| `commodities.json` | `commodities` | Every storable, tradeable good |
| `tools.json` | `tools` | Equipment that gates recipes and wears out |
| `buildings.json` | `buildings` | Everything constructable, including roads and rail |
| `recipes.json` | `recipes` | Every job worker effort can be allocated to |
| `terrain.json` | `terrains` | Tile types with letter codes, movement and build multipliers |
| `travel.json` | — | Speeds by mode, terrain code and time of day; night, light, caves |
| `discovery.json` | `tables` | The d20 discovery tables, one per terrain code plus overlays |
| `deposits.json` | `deposits` | Finite mineral sources hidden under tiles |
| `transport.json` | `modes` | Cargo modes, route rules, board figures |
| `peoples.json` | `peoples` | Playable peoples, worker types, professions, mana storage, carrying capacity |
| `events.json` | `cards` | The event deck |
| `items.json` | `items` | Clothing, armour, weapons, potions, lights, talismans — each with its mass in kg |
| `arcana.json` | `spells` | Elements, mana rules, the spell list |
| `monsters.json` | `monsters` | The monster deck, with encounter options |
| `vehicles.json` | `vehicles` | The vehicle deck, and the card-code scheme |
| `characters.json` | `characters` | The character deck: health, burden and mana |
| `quests.json` | `quests` | The quest deck: mini-quests and campaigns |
| `campaigns.json` | `campaigns` | The two modes (free play, campaign), the campaigns, and the campaign deck read in order — first, Homer's Odyssey |
| `components.json` | `decks` | How a component is built — card stock, frames, bars, board, backs, tokens |
| `playerboard.json` | `tracks` | The player board: its five numbered tracks, its card slots, its turn reference |

`schema/game.schema.json` documents the shape of each entry. It is for editors and
for humans — it deliberately does not try to validate across files.

**One file per system, on purpose.** The rules have grown past what one file — or one
reading — can hold. A new system is a new file plus a `manifest.json` entry, never a
new wing on an existing file; that is what keeps any single change reviewable and any
single file readable without loading the rest. Decks that are meant to grow (events,
monsters, quests, vehicles, characters) grow by appending entries.

### Everything carried is weighed in kilograms

There is one measure of weight and it is the kilogram, everywhere: a commodity's
`massKg`, an item's `massKg`, a coin's `rules.json currency.massKgEach`, a
stockpile's room, a vehicle's `capacity` and a figure's Burden. They add together
with no conversion. **Bulk** is retired, and so is every other count of carrying
that is not a weight: the designer confirmed on 2026-12-14 that nothing carried has
an arbitrary unit, anywhere. A new entry that carries something says how many
kilograms it holds or weighs, never "how many".

## Rules of the road

1. **Ids are kebab-case and permanent.** Renaming one means updating every file that
   references it. The validator will tell you exactly which.
2. **Add a dataset to `manifest.json` or it does not exist.** The validator, the web
   bundler and the reference checks all read the manifest.
3. **Prose belongs in `summary`, `notes` and `effect`.** Anything a program should be
   able to act on belongs in a typed field. When you find yourself writing a rule into
   `effect` twice, that is the signal to add a field for it.
4. **Numbers here are dials.** None of them are balanced yet. `rules.json` is the first
   place to turn when the game feels wrong.

## Working on the data

```bash
node tools/validate-data.mjs   # referential integrity + design smells
node tools/build-data.mjs      # regenerate docs/data/bundle.js
```

The validator checks more than broken references. It also flags:

- commodities nothing produces (unless tagged `import-only`)
- commodities nothing consumes — a dead end in the economy
- tools and recipes that disagree about which enables which
- buildings with worker slots that no recipe can use
- an item with no mass, or a character whose carry limit is off the burden bar's step
- a character who starts with more gear than they can lift

Those warnings are design feedback, not just lint. A commodity nothing consumes is
usually a missing recipe rather than a mistake in the file.
