# The cathedral organ: design spec

**Status: waiting for the designer.** Nothing here is built yet. The look sheet is
`docs/art/sheets/cathedral.md`. No Blender work starts until both are approved, and the
organists and the bellows pumper wait until the Barrow Troll bake-off has picked how
people and creatures are modelled.

## What it is for

A sense of awe, and the feeling that the whole building is one instrument. The cathedral is
non-denominational: no cross, crucifix, altar figure or other religious sign anywhere.
Its glass is geometric (circles, petals, stars), its finials plain stone.

## Sound and sight: two files per piece

| Part | What it does | Where it comes from |
| --- | --- | --- |
| **Recording** | The sound you hear: a real organ in a real stone room. | A recording that is public domain *as a recording* (PDM or CC0), the same rule as `data/music.json`. |
| **Note file** | What the building does: which pipe sounds, when, on which keyboard. Never heard. | A public-domain MIDI of the same piece, lined up to the recording. |

The recording plays through the mixer's Music channel. The note file, once lined up, is a
list of `(start, end, pitch, manual)` in the recording's own seconds, read against the
recording's playing position, so the pipes can never drift from the sound.

### Lining up a note file to its recording

`tools/organ/align.py NOTES.mid RECORDING OUT.json --check CHECK.wav` does it. It was tested
on made-up music where the right answer is known (530 notes, rubato of up to 18%, two held
pauses, a 4.5 s cathedral echo, a different organ voice, and an echo on the recording that is
not the one the tool assumes); `align-test.py` is the first, simpler version of that test.

1. Render the note file with a plain organ voice **and give it a cathedral echo.** Without
   this step half the notes land more than 145 ms out.
2. Turn both into features every 12 ms: pitch colour (chroma), attack strength, and the pitch
   colour of whatever has just got louder. The last one finds a note's start through the echo;
   without it 1 note in 10 is more than 220 ms out.
3. Let dynamic time warping (DTW) find the best path between them: a coarse pass over the
   whole piece, then 40 s windows pinned to it, so a 10-minute piece fits in memory.

| Result (made-up music) | Value |
| --- | --- |
| Middle error | 21 ms |
| 9 in 10 notes within | 70 ms |
| Within 100 ms | 95% of notes |

Under about 80 ms the eye takes a light and a sound as one event, so this is good enough for
pipes. A real recording is the real test: the tool's `--check` file has the recording on the
left and a click on every aligned note on the right, for the ear to judge. Nudging each note
to the nearest attack heard was tried and made it worse, so it is out.

## How the pipes answer the notes

- **Pipe = pitch.** The case's front pipes are laid out by pitch, longest (bass) at the
  sides, rising to the middle, the way real cases are. Each sounding note lights its pipe.
- **Light.** A sounding pipe's mouth glows warm gold and the glow climbs the pipe for its
  length of note, then fades with the room's echo (about 1 s), so a fast run is a ripple of
  light across the case and a held chord is a steady wall.
- **Shimmer.** Air just above the mouth wavers (a heat-haze shader), stronger for loud
  stops, so the bass pipes visibly breathe.
- **Pedal.** Notes under C3 (the pedal line) shake dust motes in the light shafts and give a
  low rumble to the floor (a small camera tremor, off by a setting).
- **Pipes do not move.** Real pipes are still; moving them would read as a toy.

## Two organs and the duet

| Organ | Where | Plays |
| --- | --- | --- |
| **Great organ** | West gallery, over the main door, its case filling the west wall under the rose window. | The solo pieces: Toccata and Fugue in D minor (BWV 565), Fantasia in C minor (BWV 537). |
| **Transept organ** | Its own gallery in the south transept, smaller case. | Answers the great organ in a duet. |

A **duet** is one recording plus a note file with each line marked for one organ (in a
fugue, the voices split between the two: the answer comes from the other side). Each case
lights only its own notes, so the sound seems to move across the building. Stereo placement
of one recording cannot really come from two places, so the duet leans on the light; the
mixer pans a little toward whichever case is busier.

In the note list this is the field `organ` on each note: `"great"` or `"transept"` (no field means `"great"`). `render.py --duet`
writes it: the right-hand line (`track` 1) is great, the left hand (2) and pedal (3) are transept. The first two duets are Trio
Sonatas V (BWV 529) and IV (BWV 528); see `docs/world/music/organ/README.md`. Brief for the eight-piece batch:
`tools/organ/briefs/organ-eight-render-brief.md`.

## The organists (wait for the bake-off)

One figure on each organ bench, hands moving over the keys in time with their own notes
(left hand for low notes, right for high, feet on the pedals for the pedal line), body
leaning into loud passages. The animation is driven by the same note list, not a canned loop.

## The bellows room: a building-sized instrument

- **Where:** in the base of the north-west tower, under the great organ's gallery, through a
  low oak door in the nave.
- **Inside:** three great wedge bellows in a row, stone weights on their lids, a pumper
  (figure, waits for the bake-off) working a long lever; a square wooden wind trunk runs up
  the wall into the organ above.
- **Tied to the music:** the bellows lids sink while the organ draws hard (many notes, low
  notes) and rise between phrases; the wind trunk creaks; you hear the music muffled through
  the wall. This is where the player understands the size of the thing.
- **Climb up:** a stair in the tower goes to the gallery behind the case, where the player
  walks among the pipes (largest ones taller than a house) and sees them light from inside.

## How the player gets there

1. The cathedral is a building in a town, entered through its centred west door like any
   other building (`BuildingForm.interior`).
2. Inside: the nave, a long walk to the light; the music starts when you enter, or when you
   sit on a bench (a setting).
3. Side doors: the bellows room (north-west), the transept gallery stair (south transept).

## What it costs to finish (rough)

| Step | Rough cost |
| --- | --- |
| Get real files, real alignment test, clean the note files | $30–50 |
| Cathedral Blender model (outside + inside, two cases, bellows room) | $120–180 |
| Pipe light and shimmer shader, note player, mixer hooks | $60–90 |
| Duet note files (split voices) | $20–40 |
| Organists and pumper (after the bake-off) | $60–100 |
| **All** | **about $290–460** |
