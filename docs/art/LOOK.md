# One look for buildings

One page that the Blender scripts, the card plates and any picture made with a model
(Krea, ChatGPT, anything else) all follow, so a house on the table, on a card and in
the 3D world reads as the same house. Style itself (pen and ink, thin wash) is
[`00-art-direction.md`](00-art-direction.md) and [`data/artstyle.json`](../../data/artstyle.json);
this page is what a **building** looks like inside that style.
[`LOOK-AUDIT.md`](LOOK-AUDIT.md) lists the plates drawn before it that break it.

## 1. The door goes on a gable end

```
   WRONG: door on the long side           RIGHT: door on the gable end
   ______________________________                    /\
  /                              \                  /  \
 /________________________________\  <- low eave   /    \
 |          |  |                  |               /      \
 |          |  |   <- head hits   |              /   __   \
 |__________|__|__________________|             |   |  |   |
                                                |___|__|___|
```

| Rule | Why |
|---|---|
| The front door is **centred on a gable end** (the triangle end). The ridge runs from the front of the building to the back. | A door under a low thatch eave is a door you duck into and drip on. |
| No eave hangs lower than **0.3 m above the door head**, over the door or in front of it. | Same reason. |
| A door **may** be on a long side only when (a) it has its own little gable over it (a porch, a gabled dormer), or (b) the eave above it is a full storey higher (two storeys, so the door is on the ground floor and the eave is at the top of the first floor). | Then nothing low hangs over it. |
| A barn's or a works' wagon doors follow the same rule: gable end, or under their own gable. | |

## 2. Chimney and smoke

| Building | Where | What |
|---|---|---|
| Hut | A round smoke hole in the thatch on one slope, near the ridge, in the back half of the roof (the chosen hut card, 18 Dec 2026). | No chimney stack. |
| Farm | None (the designer's choice, 18 Dec 2026: the drawings put it somewhere different in every view). | No chimney, no smoke. |
| House, one or two storeys | The **gable away from the door**, outside or inside the wall, or through the ridge on the back half. | Stone or brick stack, rising 0.6 to 1 m above the ridge, with a cap. |
| Never | Above the door, or beside it on the door gable. | |

Smoke always leaves from the top of the stack (`smoke_point` in a Blender model).

## 3. Windows by size

| Building | Windows |
|---|---|
| Hut (one room, about 5 x 4 m) | **One** small shuttered window on a long side. None on the door gable. |
| House, one storey | **Two** on the long sides (one each, or both on the sunny side). One more on the door gable beside the door is allowed. |
| House, two storeys and bigger | About **one per 2.5 m of wall on each floor**; upper windows sit over lower ones, tops in a line. |
| Every window | At least 0.5 m from a corner; about 0.6 wide by 0.8 m tall; wooden shutters or small panes. |

## 4. Roof and eaves

| Roof | Pitch | Overhang |
|---|---|---|
| Thatch | Steep, **45 to 50 degrees** | 0.4 to 0.55 m, thick rounded edge |
| Shingle, tile, slate | **35 to 40 degrees** | 0.3 to 0.4 m |
| Hip roof (manor, hall) | 35 to 40 degrees | Door under a gabled porch |

An old ridge may sag a little. Unless its spec says just built or ruined, everything is worn, mended and in use:
the spec gives its age, and [`WEATHERING.md`](../../tools/blender/WEATHERING.md) says how each age looks.

## 5. Materials and colours

The five inks of [`02-palette.md`](02-palette.md), on tallow paper. No colour outside them.

| Part | Ink |
|---|---|
| Thatch, straw | Ochre, thin |
| Timber frame, logs, boards | Soot tints (`#5F564C` to `#A0968A`), grain in pen |
| Plaster, daub | Bare tallow paper, a little warm grey in the shade |
| Stone plinth, chimney | Slate, or soot tints for limestone |
| Brick | Oxide, thin |
| Door | Oxide (rust red), or weathered timber |
| Grass and moss round the base | Verdigris, thin |

## 6. A card picture of one building

| | |
|---|---|
| Shape | The page of its tile: **square** for one and three cells, **3:2** for two and four (`node tools/tile-envelope.mjs <id>`). Set the shape in the tool's own setting, not in the words. |
| Pixels | **1K, not 2K.** Krea's 1K is too small for three and four cells: [`prompts.md`](../../.claude/skills/art-pipeline/prompts.md), *Card*, says what to use there. |
| View | **Front-left three-quarter**: about 35 degrees round from the door gable, eye a little above the eaves. Door gable faces the viewer's left-front, a long side to the right. |
| Light | From the **upper left**, so the door gable is lit and the long side is in shade. |
| Size | **As large as the hexagon allows.** It fills the safe box `tile-envelope` prints, right up to the edges: about 65 % of the width for one cell, 50 % for two and three, 60 % for four. The bare ground beyond is paid for and cut off. |
| Ground | A short patch of grass and a path to the door, fading out to **plain paper**. No scenery behind. |
| Never | Text, a frame or border, a card layout, a signature, ring stains, a 3D render look. |

## 7. Prompt template (Krea, `krea-3`)

Fill the blanks, keep it to about 80 words, and set the shape (section 6) in the model's own
setting. **The style is in the words: attach no style picture.** The one picture to attach is the
building's own approved sheet. Settings and prices are in the art-pipeline skill's
[`prompts.md`](../../.claude/skills/art-pipeline/prompts.md). Krea follows what it is told to draw better than what it is told to avoid, so every
line says what **is** there.

```
A [BUILDING, e.g. small timber-framed cottage] drawn in fine pen-and-ink with hatching,
tinted with thin translucent watercolour washes on warm cream paper, seen from the
front-left three-quarter view, large on the page. [WALLS, e.g. pale plaster between dark oak beams] on a
low stone plinth, steep [ROOF, e.g. ochre thatch] roof. A rust-red plank door centred
on the gable end facing us, [WINDOWS, e.g. two small shuttered windows] on the long
side, a [CHIMNEY, e.g. stone chimney] on the far gable with a thread of smoke. Soft
light from the upper left, a short grass path to the door fading into bare paper.
Quiet, lived-in, worn but cared for.
```

A filled example, the hut:

```
A small log hut drawn in fine pen-and-ink with hatching, tinted with thin translucent
watercolour washes on warm cream paper, seen from the front-left three-quarter view,
large on the page. Walls of stacked round grey logs with notched corners, a steep ochre thatch roof with a
thick rounded edge. A plank door centred on the gable end facing us, one small shuttered
window on the long side, a round smoke hole in the thatch near the far end of the ridge with a thin wisp of smoke.
Soft light from the upper left, a short trodden path fading into bare paper. Humble,
quiet, lived-in.
```

## 8. Blender models

The same rules hold for a model made in Blender: door on a gable end (the gable faces the
model's front, `-Y`), chimney on the far gable, windows by the table above, roof pitch by
the table above. How to build and export one is [`tools/blender/GUIDE.md`](../../tools/blender/GUIDE.md).

### The look sheet is the master

A card shows one side of a thing, so a model or a second picture drawn from the card alone
has to guess the back and the ends. So for anything **new** (a building, a vehicle, a
piece, any other element) the look sheet comes first and everything else is drawn from it:

1. **Spec.** Write a short spec: the door, the windows on each wall, the chimney or smoke
   hole and which side it is on, the roof and the materials (for something that is not a
   building, its own equivalents: shape, parts, colours, materials).
2. **Look sheet.** From the spec, draw the front, side and back in one picture (a
   turnaround sheet), in the card style, which the prompt **describes in words**: no other
   building's card or sheet is attached (the designer, 27 Dec 2026). One picture keeps the views in step with each other.
   Check every view against the spec and redraw only a view that breaks it. A small slip
   that is left is noted, and **the spec wins**.
3. **Approval.** The designer approves the sheet and the spec.
4. **Card.** The card picture is drawn with the approved sheet as its one reference.
5. **Model.** The Blender model matches every side of the approved sheet and spec.

A thing that already has an approved card (the timber house and the hut, 18 Dec 2026)
goes the other way for its sheet: its own card plate is the reference for the sheet, then
steps 3 and 5 follow as above.

Sheets and specs live in [`sheets/`](sheets/), one `<building>.png` and `<building>.md` each.
**Every turnaround sheet is stored there**, committed the day it is drawn, approved or not (the
designer, 20 Dec 2026): a sheet that lives only in a chat or a flow is lost.

## 9. In the game, a building shows its card

The digital game shows the board game's cards (CLAUDE.md, *Every thing with a card
shows its card*). A building's sheet in the 3D world, the list of buildings you can
found, and the moment you found one all show the building's own card from the box,
and a tap opens it big and turns it over. So the card picture (section 6) is not
only for print: it is what a player sees first when they open a building on screen.
The same holds for every other thing with a card - a hero, a spell, a potion, an
item, a monster, a ship - and for anything new: give it a card, and the game shows
it through `docs/js/cardview.js` with no picture of its own.
