# University: look sheet, rooms and spec

![Front, right side and back of the university](university.png)

Drawn 27 Dec 2026 from a plain model with a hand-drawn finish, so the three views and the rooms agree with each
other. No picture credits were used. Left to right: front, right side, back.

**Status: live, 29 Dec 2026** (*"Put both live now"*). *"Build both like this"*, the designer, 29 Dec 2026, of the outside modelled in the castle's own
materials. The outside, the rooms and six experiments you work by hand are made (`world.college.live` in
`data/components.json`; `?college=off` shuts the insides on one screen). The card and tile pictures are not drawn yet: they need picture credits. The print is in
[docs/models/buildings](../../models/buildings/). The drawings above were not approved for their look (*"The style/look of these is different to everything we have already"*, 27 Dec 2026).
They still hold for the plan, the rooms and what stands where; the look is the model's, below.

Age: old. The town's first school, as old as the castle and in use for generations: moss at the foot, dark rain streaks under the ledges.

![The university modelled: front corner, front, back corner and close up](university-rooms/modelled-outside.jpg)

Made by `tools/blender/build_university.py` with `tools/blender/college_kit.py`; pictures by `tools/blender/preview_look.py`.

![The university from the air](university-rooms/from-the-air.jpg)

## What it is

A building a town can put up, like the observatory, that players walk into. Inside are six famous experiments, and
the visitor works each one by hand. No quiz, no gate, and no bonus to a number (design note 18).

| | |
| --- | --- |
| What it does in the rules | Nothing yet. The studies (P-42) and proof by trial (P-43) are proposed, not adopted, and stay a separate choice. |
| Cost, a first guess | 10 stone, 4 lumber, 3 glass, 2 copper, 2 parchment; 24 build points; tier 3. |
| Workers | 1, the scholar, with the rules. None before. |
| Tile | Worked out by the game from the build points and the yard, never typed here: three hexes. |

## Floor plan

![Floor plan of the university](university-rooms/floor-plan.png)

| Room | What is there |
| --- | --- |
| ![Courtyard](university-rooms/courtyard.jpg) | **Courtyard.** Through the gate tower. A shadow stick on a round of stone marks, a bench, and a small table with a curved brass strip and two little sticks. |
| ![Air room](university-rooms/air-room.jpg) | **Air room**, the left wing. The air pump with its glass jar, and two mercury tubes on a white board. |
| ![Dark room](university-rooms/dark-room.jpg) | **Dark room**, the right wing. Red shutters shut, one with a small hole; a prism, a white board, and a glass to bring the colours together. The front window is curtained. |
| ![Great hall](university-rooms/great-hall.jpg) | **Great hall**, across the back. The bean machine, the swan-necked flasks, a board of six framed studies, bookcases and the scholar's desk. |

## The six experiments

| # | The visitor does | They see | The true story |
| --- | --- | --- | --- |
| 1 | Works the handle of the air pump, then opens the tap | A limp, tied bladder in the jar swells up fat, and goes limp again when the air comes back | Robert Boyle, 1660, with a pump Robert Hooke made for him. Otto von Guericke had invented the air pump first. |
| 2 | Tips a tube of mercury over to one side | The mercury runs further up the leaning tube, but stops at the same height as in the upright one: about 76 cm | Evangelista Torricelli, about 1643 or 1644. The air outside is holding it up. |
| 3 | Turns the prism, then slides the glass in | White light opens into colours, and the glass brings them back to white | Isaac Newton bought his prism in 1666 and darkened his chamber with one small hole in the shutter. |
| 4 | Snaps the neck of one of two flasks of broth and lets the days pass | The broken one clouds; the one with the swan's neck stays clear | Louis Pasteur, who showed it in a lecture in 1864. Life in the broth came in on the dust. |
| 5 | Pours beans through rows of pins | Each bean falls left or right by chance, and together they always pile up into a hump | Francis Galton's machine, shown in London in 1874. The game's dice do the same: seven is the commonest. |
| 6 | Turns the day to noon on the longest day, then sets two little sticks on a curved strip | One stick has no shadow while the other has one, because the ground between them is curved | Eratosthenes, about 240 BCE. The angle was 7.2 degrees, a fiftieth of a circle, so the Earth is fifty times the distance between the two towns. |

**Told honestly.** Nobody knows quite how long Eratosthenes' unit, the stade, was, so nobody knows how near he came: the
usual guesses run from very close to a tenth out or more. Mercury is poisonous, and the sign beside the tubes says so.
A courtyard this narrow only gets noon sun when the sun is high, so the visitor turns the day to the longest day first.

## Spec

The spec wins over the drawings. Metres are first guesses.

| Part | What it is |
| --- | --- |
| Shape | A square of buildings round a small open court: a gate tower in the middle of the front, a wing down each side, and a great hall across the back. |
| Size | 15 m wide, 15.5 m deep. Tower 4 m square, walls to 10 m, about 16 m to the top of its sun vane. Wings to 6.6 m, hall to 9.5 m at the ridge. |
| Walls | Warm honey limestone in level courses, paler stone round doors and windows. |
| Roof | Blue-grey slate, red ridge tiles. A steep slate spire on the tower with red ridges. |
| Door | One rust-red double plank gate, centred in the front of the tower, under a carved sun. |
| Front | A clock on each face of the tower, openings with slats above it for the bell; a tall arched window and a small round one on the gable of each wing; two stone benches; a lantern each side of the gate. |
| Right side | Three red shuttered windows in the wing, the middle one with a small hole ringed with brass; a big arched window and a round one in the end of the hall. |
| Left side | The same, but the wing's three windows are arched and glazed. |
| Back | Five tall arched windows between buttresses, and two small slate-capped vents on the ridge. |
| Doors inside | Gate through the tower to the court; court to the hall; court to each wing. |
| Moving pieces | `door-l`, `door-r`, `vane`, and the clock's `hand-hour` and `hand-min`. |
| Who is there | The scholar, at the desk in the great hall. |
| Plot | Keep to the plot (`tools/blender/GUIDE.md`): the ground patch goes no more than 0.8 m past the walls, and every prop stays inside the tile. |

## Slips in the drawings (the spec wins)

1. **Clock**: the drawn hands are only a sign for a clock. The model's hands show the game's time.
2. **Bean machine**: drawn with few pins. A good hump needs more rows and a few hundred beans.
3. **Colours**: the fan of light is drawn as solid bands. In the game it fades softly from one colour to the next.

## Where the facts came from

Checked on 27 Dec 2026: Boyle's own *New Experiments Physico-Mechanicall* (1660), experiment 4 (Max Planck Institute's copy);
the Museo Galileo on Torricelli; Newton's letter of 1672, *New Theory about Light and Colours* (Wikisource);
OpenStax *Microbiology* on Pasteur; Wikipedia on the Galton board; the Linda Hall Library and MacTutor
(St Andrews) on Eratosthenes. Each lesson's three readings are checked again when they are written.

## For later

A long pendulum swinging in the tower, to show the Earth turning.
