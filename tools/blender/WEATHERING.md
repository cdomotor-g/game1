# How old does it look? Weathering for Blender models

Asked for by the designer, 29 Dec 2026: *"This might work when something is freshly built, but for
anything established or something that's built for a long time, it will need to look weathered, and
we've done a bit of that work with the castle."* and *"A bit of agent discretion is okay."*

For every new model: buildings, vehicles, ships, props, and what people and creatures wear or
carry. Models already in the game stay as they are until the designer asks.

## 1. Choose the age first

Write one line in the model's spec before painting: `Age: established. A working mill, forty years old.`

| Age | When | How it looks |
| --- | --- | --- |
| **New** | Just built or just made, and the story says so | Clean. Fresh timber, crisp joints, dark only where it meets the ground |
| **Established** (use this if nothing says otherwise) | In daily use for years | Clearly used and looked after: faded, darkened, a repair or two |
| **Old** | Generations old | The castle's level: worn corners, stains, moss, lichen. Lived in, not a ruin |
| **Ruined** | Only if the spec says so | Broken and overgrown |

## 2. Put wear where something caused it

Even dirt all over reads as damage. Wear in the right places reads as use.

| Cause | Where it shows |
| --- | --- |
| Rain | Dark streaks under battlements, sills and ledges. None under deep eaves, which keep a wall dry |
| Damp | Moss in the joints and dark stone at the foot, up to about 2 m on the castle |
| Sun | Silvered timber, faded paint and cloth on the side that faces up |
| Smoke | Soot at chimney tops, flues, forges and lamps |
| Hands and feet | Pale, smooth door edges, handles, steps and rails |
| Work | Bare metal on working edges, mud low on wheels and hulls, scuffed corners |
| Repairs | A newer board, an odd slate, a patch, a rope binding |

## 3. By material

| Material | Established | Old, add |
| --- | --- | --- |
| Stone | Uneven colour, a little damp at the foot | Rounded corners, open joints, pits, streaks, moss, lichen |
| Timber | Silvered ends, darker grain | Splits, a replaced board, worn edges |
| Slate, tile | A few odd ones, light stains | Light lichen, dark runs |
| Thatch | Old and bleached straw mixed | Moss, a patched area |
| Plaster | Darker at the foot, faint stains | Hairline cracks, a small patch showing what is under it |
| Iron, brass, copper | Dull, bright where used | Rust at joints, green on copper and brass |
| Painted wood, hulls | Faded, chipped at edges | Bare wood on corners, weed and stain at the waterline |
| Cloth, leather | Faded, dusty hems, creases | A patch, frayed edge, dark worn leather |

People and creatures: this covers clothes and gear. Skin, fur and faces follow their own sheets.
Plants: only what is built (planters, stakes, walls). A plant's own age is its species' business.

## 4. How to do it

- **Paint, not shape.** Texture and vertex colours carry it. The castle moved no surface more than
  2 cm (measured on its model, before against after).
- **Reuse the tools that are here**, in `tools/blender/`:

| Tool | What it does |
| --- | --- |
| `castle_stone.py` `old_stone(..., wear=)` | Old stone. The castle's outside uses 1.0, its rooms 0.42, the maze 0.6 to 0.95. `wear` does not turn down the moss or the rain streaks: those come with the tile (`kind="moss"`, `"runs"`), so for less of them use fewer of those tiles |
| `age.py` and `ages.json` | Ages a finished building's `.glb`, no Blender needed: repaints its sheet and vertex colours only. Each building's age, why and how worn is in `ages.json`. After rebuilding one of those models, run it again on the fresh file; `tools/check-aged.py` proves the shapes are the same |
| `castle_stone.py` `old_slate` | Lichen, odd slates and dark runs on a slate roof |
| `common.py` `weather(B, extra)` | Darkens the foot and silvers timber ends. Soot, stains and anything else are yours to add, in the `extra` function you give it |
| `characters/villager_paint.py` `cloth`, `hide`, `rubbed`, `dirt`, `patch` | Worn cloth and leather |

- **Inside is gentler:** the same materials, less worn, with no moss, streaks or lichen.
- **Vary it.** Neighbours should not share the same stain in the same place.

## 5. Limits

- It must still read at game distance: the outline, the door and the main colour stay clear. Wear
  that only shows close up does not count either.
- Stay in the game's palette, and never draw ring stains (`CLAUDE.md`).
- The approved look sheet and spec win. If the sheet shows it clean and the age says otherwise, say so.
- Triangle, texture and file size limits do not change. Paint never reaches the print file (STL), so
  ageing a model does not change its print.

## 6. Check before showing it

1. Put it beside the castle, or its nearest finished neighbour, in the same light. Does it look factory new next to it?
2. Look at it at game distance and close up.
3. Report the age chosen and why, in one line, with the picture.

The model maker chooses the age and the amount. Ask only if the age would change the thing's story.
