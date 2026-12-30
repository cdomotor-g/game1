# Library: look sheet, rooms and spec

![Front, right side and back of the library](library.png)

Drawn 27 Dec 2026 from a plain model with a hand-drawn finish, so the three views and the rooms agree with each
other. No picture credits were used. Left to right: front, right side, back.

**Status: live, 29 Dec 2026** (*"Put both live now"*). *"Build both like this"*, the designer, 29 Dec 2026, of the outside modelled in the castle's own
materials. The outside, the rooms and the books, the letter, the map, the scroll and the cyclops's book are made (`world.college.live` in
`data/components.json`; `?college=off` shuts the insides on one screen). The card and tile pictures are not drawn yet: they need picture credits. The print is in
[docs/models/buildings](../../models/buildings/). The drawings above were not approved for their look (*"The style/look of these is different to everything we have already"*, 27 Dec 2026).
They still hold for the plan, the rooms and what stands where; the look is the model's, below.

Age: established. Added for the University's books and in daily use for fifty years, long enough for its copper dome to go green.

![The library modelled: front corner, front, back corner and close up](library-rooms/modelled-outside.jpg)

Made by `tools/blender/build_library.py` with `tools/blender/college_kit.py`; pictures by `tools/blender/preview_look.py`.

![The library from the air](library-rooms/from-the-air.jpg)

## What it is

A building a town can put up, that players walk into to read. The picture book the castle has, *Nobody: The Cave of the
Cyclops* (P-123), is on a stand here too, and prints from here the same way.

| | |
| --- | --- |
| What it does in the rules | Nothing yet. Keeping copies of studies (P-42) is proposed, not adopted, and stays a separate choice. |
| Cost, a first guess | 8 stone, 4 lumber, 3 glass, 3 copper, 3 parchment; 24 build points; tier 3. |
| Workers | 1, the copyist, with the rules. None before. |
| Tile | Worked out by the game from the build points and the yard, never typed here: three hexes. |

## Floor plan

![Floor plan of the library](library-rooms/floor-plan.png)

| Room | What is there |
| --- | --- |
| ![Reading room](library-rooms/reading-room.jpg) | **Reading room**, under the dome. Books on two floors, a gallery all the way round, a ladder, and a round table with a globe. |
| ![Story corner](library-rooms/story-corner.jpg) | **Story corner**, at the back. A fire, an armchair and cushions, the book on its stand, and a low shelf with one place filled and room for more stories. |
| ![Copy room](library-rooms/copy-room.jpg) | **Copy room**, the left wing. Sloping desks, quills, and finished pages drying on a line. The visitor inks the big first letter of a page and it is hung up to dry. The copyist works here. |
| ![Map room](library-rooms/map-room.jpg) | **Map room**, the right wing. The land's map on the wall, a chest of maps, a model of the lighthouse at Alexandria, and shelves of scrolls. |

## What there is to do

| Where | The visitor does | What it says |
| --- | --- | --- |
| Story corner | Opens the book, reads it, prints it | The story of Nobody and the Cyclops, retold from Homer. |
| Copy room | Inks a letter, stroke by stroke | Before printing, every copy of a book was written by hand. A copy costs time and parchment, and the first book is still there afterwards. |
| Map room, the wall | Looks at the great map | The land being played, the same map as the game's own. |
| Map room, the scrolls | Takes down a scroll | What really happened to the library at Alexandria. |

**Told honestly.** The famous story is that the great library at Alexandria burned in one night. It mostly faded away over
hundreds of years, as money and care for it ran out. Caesar's fire in 48 BCE did some harm, but the library went on
after it, and the tale that a caliph burned the books was made up long afterwards. It did take books off visiting ships
to copy them, and it kept the originals.

## Spec

The spec wins over the drawings. Metres are first guesses.

| Part | What it is |
| --- | --- |
| Shape | An eight-sided reading room under a dome, with a low wing on each side, a story corner at the back and a porch at the front. |
| Size | 19 m wide, 16 m deep. Reading room 10 m across, walls to 7.6 m, about 17 m to the top. Wings and story corner about 5 m. |
| Walls | Warm honey limestone in level courses, paler stone round doors and windows and up the eight corners. |
| Roof | An eight-sided dome in green weathered copper, with a small glazed lantern room on top. Blue-grey slate with red ridge tiles on the rest. |
| On top | An open book in brass. |
| Door | One rust-red double plank door, centred in the front of the porch, under a carved open book. |
| Front | Two arched windows in each wing, a lantern each side of the door, two clipped bushes in stone tubs. |
| Sides | Tall arched windows on two floors of the reading room. The left wing has a window in its end; the right wing has only a small round one, to leave its wall for the map. |
| Back | A stone chimney with two red pots, in the middle of the story corner's gable. |
| Doors inside | Porch to the reading room; archways from the reading room to the two wings and the story corner. |
| Moving pieces | `door-l`, `door-r`. |
| Who is there | The copyist, in the copy room. |
| Plot | Keep to the plot (`tools/blender/GUIDE.md`): the ground patch goes no more than 0.8 m past the walls, and every prop stays inside the tile. |

## Slips in the drawings (the spec wins)

1. **Books**: drawn as plain blocks of colour. In the game they come from the same shelf rule as the castle's library.
2. **The wall map**: a made-up coast stands in for the game's own map.
3. **The gallery**: no stair is drawn. The ladder is the way up.

## More stories

There is room on the shelf, and which stories come next is the designer's choice. Ideas that are free to retell:
Theseus and the Minotaur, Gilgamesh, Beowulf, the Monkey King. None is started.

## Where the facts came from

Checked on 27 Dec 2026: World History Encyclopedia on the library of Alexandria. The scroll's three readings are
checked again when they are written.
