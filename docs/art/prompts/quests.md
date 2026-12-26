# The quests — places with something unfinished in them (quest-millers-debt … quest-drowned-bell)

Eight plates, one per quest card (`data/quests.json`), in deck order. Six are
mini-quests and two are campaigns; the plate does not say which, and does not
try to draw three stages at once — a campaign gets the picture of **where it
starts**, because that is the only part a player is looking at when they take
the card.

A quest plate is a **threshold**. The events deck draws the aftermath — the
thing has happened, here is the wreckage. A quest draws the approach: the errand
is still to be run, and the picture is the invitation. So every one of these has
one plain unfinished thing in it, drawn precisely and set where the eye lands —
a hopper standing empty, a lantern hook with no lantern on it, a grove rooted
up, a track going into the lagoon and not coming out. The rest of the page is the
ordinary place it sits in, at middle distance, from the road, in ordinary
weather.

Nobody is the subject. Any people are small, distant, at their own work and
facing away. No quest-giver, no pointing, no party of adventurers, no sunset.

A4 landscape, 3:2 — the card crops a wide band from the middle. How many pixels is not stated here: the marker under each heading carries the figure, derived from the card's safe area at the print scale `data/mint.json` declares, and a number typed into this file fails `node tools/build-prompts.mjs --check`.

The FRAMING band below is the house figure and not yet a measurement — this deck
has no built card to read a window off, so `tools/build-prompts.mjs` cannot heal
it. The first accepted plate builds the first card, and the run after that writes
the real WINDOW block into every section here.

## Shared preamble — paste ahead of every prompt below

```text
This is a PLATE: one whole drawn page of artwork, and nothing else. It
is NOT a card. The card frame, the title, the card code, the stat icons,
the rules text and the flavour text are all set by machine afterwards,
from the data, over a crop of this page. Draw the picture alone, edge to
edge - no panel, no banner, no border rule, no box, and no lettering of
any kind anywhere on the page.

Fine pen-and-ink drawing on aged paper, finished by hand with thin
watercolour washes: a plate from an illustrated traveller's account.
Drawn with a nib - a fine, springy, varied line, only a little heavier
round the outside of a form than within it, thinning and breaking where
the light catches an edge. Never a thick uniform outline.

All tone is hatching: short feathered strokes laid along the form and
crossed over one another in the darks, fine and dense enough to read as
continuous shadow at arm's length and still be separate strokes close
up. Nearly every surface carries some. Bare paper is kept for the
brightest highlights only.

Thin translucent watercolour is washed OVER the finished ink, so the
hatching reads through the colour everywhere: it tints the drawing, it
never fills it. The washes are uneven - a little darker where they pool
against an edge, stopping short of the line as often as they cross it.
Muted and desaturated throughout, warm ochre, rust red, dusty
grey-green, cold slate blue. Paper is warm aged oatmeal, never white.
Ink is warm near-black, never pure black.

The mood is workaday and observed, never theatrical. This is a world of
trade, weather and repair: ordinary daylight, ordinary ground, and
nothing staged to look frightening or heroic. A dangerous animal is
drawn the way a naturalist draws one - at a wary distance, doing what it
ordinarily does - rather than the way a poster sells a fight.

A wide landscape plate of ONE place with something UNFINISHED in it,
drawn at middle distance from the road - the approach to it, never the
arrival - looked down on a little, so the horizon sits HIGH, in the top
third of the page, and the ground fills the rest and runs out to both
edges. Where an event plate is the aftermath, this is the threshold: the
errand is still to be run and the picture is the invitation. The
unfinished thing is a plain object or a plain mark on the ground, drawn
precisely - a hopper standing empty, a lantern hook with no lantern on
it, a coppice rooted up, a track leading into the fen - and it sits
where the eye lands.

Any people are small, distant and at their own work; nobody is the
subject, nobody is heroic and nobody is looking out of the page. Draw
only the things named here, each on its own ground; anything not named -
an extra prop, tool, barrel, crate or piece of furniture - stays out of
the picture. Ordinary daylight and ordinary weather. The tone is a note
in a travelling ledger - here is the place, here is what is wanted -
never an adventure poster.

Strictly no gradients, no glow, no drop shadows, no soft airbrushed
shading, no lens effects. No text, no letters, no signage, no map
lettering, no border rule.
```

## Negative prompt — for all eight

```text
coffee ring, cup ring, water ring, tea stain, circular stain, ring
stain, watermark, blot, gradient, glow, bloom, lens flare, drop shadow,
soft shading, airbrush, blur, depth of field, neon, saturated colours,
pure white background, pure black, photorealistic, 3d render, octane,
unreal engine, digital painting, oil painting, concept art, anime, cel
shaded, sparkles, signature, text, letters, logo, UI, frame border,
woodcut, linocut, block print, flat vector, vector illustration, flat
colour fill, solid colour block, thick uniform outline, heavy black
outline, bold outline, infographic, diagram, icon, minimalist, clip art,
screen print, poster art, comic, cartoon, colouring book, menacing,
sinister, ominous, horror, gothic, demonic, hellish, glowing eyes,
burning eyes, snarling, bared fangs, blood-red sky, ruined castle, dead
trees, wasteland, hellscape, brimstone, epic, dramatic lighting, high
contrast, movie poster, book cover, card frame, card border, card
layout, trading card, game card, title bar, name banner, title banner,
stat block, stat icons, rules text box, flavour text, caption box,
panel, plate number, rounded corners, inset picture, picture window,
matte, mount, close-up portrait, face, facing the viewer, quest giver,
pointing figure, adventuring party, heroic pose, silhouetted hero,
sunset, sunburst, god rays, epic vista, castle on a hill, glowing
objective, waypoint marker, map, cartouche, compass rose, signage,
scroll, wax seal, magic particles, storyboard panels, multiple
vignettes, split scene
```

## quest-millers-debt — The Miller's Debt *(mini, QST-01)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-millers-debt.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A working watermill on a canal at the edge of a Nile-delta harbour town,
flat-roofed houses and a few date palms beyond, seen from the road at middle
distance: wheel stopped, launder dry, the tail race running clear because
nothing is being ground. The mill door stands open and the hopper inside is
plainly empty - drawn so it reads as empty from across a table, a clean-swept
timber funnel with the light going all the way down it. Three sound sacks are
folded flat and stacked on the step, waiting for grain that has not come. A
tally board hangs by the door, blank. High horizon in the top third, ordinary
overcast daylight.
Wash: warm ochre on the mill timber, dusty grey-green on the bank, cold slate
on the water, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The mill door, the empty hopper and the folded sacks well inside the middle 90%
of the page height; the full width survives the crop. The wheel, the race and
the far bank may run to the margins.
```

## quest-lanterns-for-ghadames — Lanterns for Ghadames *(mini, QST-02)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-lanterns-for-ghadames.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A walled oasis town on the edge of the desert at dusk, seen from the caravan
track at middle distance. Beside the town gate stands an iron lantern post with
its glazing frame open and NOTHING IN IT - the hook bare, the frame empty, the
whole post drawn precisely and set where the eye lands. Below it, in the sand
by the track, the corner of a camel's pack saddle sticks up out of a drift at an
angle. Two camels are couched by the wall, well kept, loads lashed. A window or
two lit far back in the white-walled town, small, with palm tops behind. High
horizon in the top third.
Wash: pale sand and warm ochre on the walls and dunes, cold slate in the dusk
sky, rust red on the saddle cloth, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The empty lantern frame, the post and the buried saddle all well inside the
middle 90% of the page height; the full width survives the crop. The wall, the
camels and the town may run to the margins.
```

## quest-boar-of-sardinia — The Boar of Sardinia *(mini, QST-03)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-boar-of-sardinia.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A stand of worked cork oaks on a Sardinian hillside, seen from the track at
middle distance - and a wide swathe of the ground under them rooted up: low
maquis bushes torn out whole with the soil still on them, stripped cork bark
scattered off its stacks, the ground turned over in long troughs. The damage is
fresh and the earth is dark. A charcoal burner's rake and an axe are left
standing against a stack of bark that was being tied when the work stopped.
Deep cloven slots in the soil lead away into the standing scrub. The animal is
not in the picture. High horizon in the top third.
Wash: dusty grey-green on the oaks and the scrub, warm ochre on the stripped
trunks and the bark, rust red in the turned soil, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The rooted-up ground, the torn bushes and the abandoned stack well inside the
middle 90% of the page height; the full width survives the crop. The standing
oaks and the track may run to the margins.
```

## quest-word-to-siwa — Word to Siwa *(mini, QST-04)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-word-to-siwa.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A desert post road going away from the viewer into dry country, seen at middle
distance from a way-station wall: a stone milepost, a dead thorn, wheel ruts
drifting over with sand, and the road losing itself in haze at the horizon.
In the near foreground, on the flat top of the milepost, lies a single folded
letter under a stone - drawn precisely, the wax seal on it unbroken and pressed
with a plain device, the paper crisp and new against everything else in the
picture, which is worn. Nobody has picked it up. High horizon in the top
third, hard flat daylight.
Wash: warm ochre and pale sand throughout, cold slate in the far haze, rust red
on the wax, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The sealed letter, the milepost and the road running away all well inside the
middle 90% of the page height; the full width survives the crop. The sand, the
thorn and the horizon may run to the margins.
```

## quest-strangler-in-the-mire — The Strangler in the Mire *(mini, QST-05)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-strangler-in-the-mire.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

The head of a lagoon causeway on the edge of Venice, seen from the last dry
ground at middle distance. The path is closed: a rough timber bar lashed across
it at waist height, new rope on old posts, and beyond the bar the causeway runs
two hundred paces into flat reed and standing water and stops being a path at
all. Cut reed is stacked in half-tied bundles on the near side with the sickles
still in the bank, left where the work was abandoned, and a flat-bottomed boat
is tied up empty. The city is a faint low line of roofs and one bell tower far
off on the horizon. Reflections in the water are drawn flat and quiet; there is
nothing in them. High horizon in the top third, still grey light.
Wash: dusty grey-green on the reed, cold slate on the standing water, warm ochre
on the cut bundles, rust red on the boat, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The barred causeway head, the abandoned reed cutting and the path going into
the lagoon all well inside the middle 90% of the page height; the full width
survives the crop. The reed beds and the water may run to the margins.
```

## quest-draught-for-marseille — A Draught for Marseille *(mini, QST-06)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-draught-for-marseille.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A sickhouse of lime-washed stone outside a harbour town, seen from the lane at
middle distance with the flat Camargue marsh behind it: a low building, a stone porch, shutters propped, a
drying rail of clean folded sheets along the wall. Beside the porch stands a
plain medicine shelf brought outside to be scrubbed, and it is EMPTY - every
bottle stop and ring on it bare, one square of unfaded lime-wash on the wall
where a full shelf used to stand. A written list is pinned to the porch post,
drawn as a small pale rectangle with no legible lettering on it. High horizon in
the top third, thin morning light and mist off the marsh.
Wash: warm ochre on the lime-wash, dusty grey-green on the marsh, cold slate in
the mist, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The empty medicine shelf, the porch and the pinned list all well inside the
middle 90% of the page height; the full width survives the crop. The sickhouse
roof, the drying sheets and the marsh may run to the margins.
```

## quest-alpine-road — The Alpine Road *(campaign, QST-07)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-alpine-road.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

The approach to a high Alpine pass, seen from the last of the made road at
middle distance: two shoulders of grey rock with a saddle of snow-streaked
scree between them, and the road climbing to it as a cart track that gives out
into a footpath and then into nothing. In the near foreground a surveyor's
tripod stands set up and unattended on a levelled patch, its plumb bob hanging
still over a driven peg, and a coil of chain lies beside it - the survey begun
and not finished. Further up, a dark square of old tunnel mouth in the rock,
boarded across. High horizon in the top third, cold clear light.
Wash: cold slate blue on the rock and snow, warm ochre on the road and the
tripod timber, rust red on the boarding, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The tripod, the peg, the road giving out and the boarded tunnel mouth all well
inside the middle 90% of the page height; the full width survives the crop. The
peaks and the scree may run to the margins.
```

## quest-drowned-bell — The Drowned Bell of Thessaloniki *(campaign, QST-08)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-drowned-bell.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

The quiet end of a harbour town's waterfront on a flat-calm gulf at slack water,
seen from the shore road at middle distance. The chapel stands above the strand and its bell tower
is OPEN AND EMPTY - the headstock still in place across the opening with the
gudgeons in it and no bell hanging from them, drawn precisely and set where the
eye lands. On the water below, a line of channel withies leans out towards the
open gulf, and one of them is snapped off short. A long mountain stands faint
across the water. A rowing boat is drawn up
on the shingle with a net and a grapnel folded into it. The gulf is glassy and
gives back the sky. High horizon in the top third, still evening light, no
sun in the picture.
Wash: cold slate blue on the gulf, warm ochre on the chapel stone, dusty
grey-green on the headland, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The empty headstock in the tower opening, the chapel and the snapped withy all
well inside the middle 90% of the page height; the full width survives the crop.
The gulf, the headland and the far mountain may run to the margins.
```

## quest-seed-corn — Seed Corn *(mini, QST-09)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-seed-corn.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A small farming village at the end of a cart road in early spring, seen from
the road at middle distance. In the foreground a ploughed field lies ready in
straight brown furrows with NOTHING SOWN in it, the drill standing idle at the
headland. By the field gate a granary on staddle stones has its door open, and
the floor inside is swept bare. An empty seed basket hangs on the gatepost. A
few rooks walk the furrows. Hedges and low thatched roofs beyond. High horizon
in the top third, ordinary grey spring daylight.
Wash: warm umber on the furrows, warm ochre on the granary timber, dusty
grey-green on the hedges, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The bare furrows, the open empty granary and the basket on the gatepost well
inside the middle 90% of the page height; the full width survives the crop. The
hedges and the roofs may run to the margins.
```

## quest-beams-for-a-barn — Beams for a Barn *(mini, QST-10)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-beams-for-a-barn.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A farmyard the morning after a storm, seen from the lane at middle distance. A
timber barn stands with its roof half gone: the rafters on one side snapped and
hanging, the ridge beam broken in the middle and sagging, slates and thatch
scattered on the ground below. Trestles are set up in the yard with nothing on
them, a cross-cut saw hanging from one. A few hay bales are covered with a
weighted tarpaulin. Puddles on the cobbles reflect a clearing sky. High horizon
in the top third, fresh washed daylight.
Wash: warm ochre on the timber, cold slate on the puddles and the sky, dusty
grey-green on the yard edges, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The broken ridge beam, the snapped rafters and the empty trestles well inside
the middle 90% of the page height; the full width survives the crop. The yard
walls and the sky may run to the margins.
```

## quest-meat-for-the-wake — Meat for the Wake *(mini, QST-11)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-meat-for-the-wake.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

The outside of a stone cottage in a hill valley at dusk, seen from the track at
middle distance. A long trestle table has been carried out and laid with a white
cloth, benches either side, cups set out in a row - and the great serving board
in the middle of it is EMPTY, drawn clearly and set where the eye lands. A spit
stands over a laid but unlit fire beside the table. A shepherd's crook leans
against the door with a sprig of rosemary tied to it. Sheep graze the slope
beyond. High horizon in the top third, low evening light, no sun in the picture.
Wash: warm ochre on the stone and the table, dusty grey-green on the slope,
cold slate in the sky, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The laid table, the empty serving board, the cold spit and the crook by the door
well inside the middle 90% of the page height; the full width survives the crop.
The slope and the sheep may run to the margins.
```

## quest-mend-the-road — Mend the Road *(mini, QST-12)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-mend-the-road.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A country cart road leading out of a small town, seen along its length at middle
distance. The road is deeply rutted and pot-holed, the ruts full of rainwater,
and a farm cart stands tilted with one wheel sunk to the hub. At the roadside a
pile of broken stone waits beside a rammer and a shovel stuck upright in the
pile. One short stretch nearer the town has been mended - level, cambered,
edged with kerb stones - and stops abruptly where the ruts begin. Fields and a
milestone either side. High horizon in the top third, ordinary daylight.
Wash: warm umber on the mud, pale stone grey on the mended stretch, dusty
grey-green on the fields, cold slate in the puddles, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The sunk cart wheel, the stone pile with the rammer and the edge where the
mended stretch stops well inside the middle 90% of the page height; the full
width survives the crop. The fields may run to the margins.
```

## quest-beast-on-the-road — The Beast on the Road *(mini, QST-13)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-beast-on-the-road.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A lonely stretch of drove road between stone walls at dusk, seen at middle
distance. A gap has been torn in the wall, stones spilled across the road, and
tufts of wool are caught on the broken edge. Deep clawed tracks, larger than any
dog's, cross the mud from the gap and off into the bracken. A drover's
abandoned crook lies in the road and a lantern on a post beside the gap is
unlit. The hills beyond are empty of sheep. High horizon in the top third, grey
dusk, no sun in the picture.
Wash: dusty grey-green on the bracken, warm umber on the mud, cold slate in the
sky, pale grey on the wool, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The torn wall, the wool on its edge, the clawed tracks and the dropped crook
well inside the middle 90% of the page height; the full width survives the crop.
The hills may run to the margins.
```

## quest-into-the-dark — Into the Dark *(mini, QST-14)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-into-the-dark.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

The mouth of a limestone cave in a wooded hillside, seen from a little below at
middle distance. The entrance is a tall dark cleft, its first few yards lit by
daylight and then a bend into black. Just inside, a row of small stones has been
laid across the floor as a dare line, and one child's wooden toy horse sits on
the near side of it. A burnt-out torch stub is jammed in a crack of the rock by
the entrance. Ferns and ivy hang over the lip. High horizon in the top third,
ordinary daylight under trees.
Wash: pale stone grey on the rock, dusty grey-green on the ferns, warm ochre on
the toy and the torch stub, deep soot inside the cave, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The cave mouth, the dare line of stones, the toy horse and the torch stub well
inside the middle 90% of the page height; the full width survives the crop. The
trees and the hillside may run to the margins.
```

## quest-the-long-way-home — The Long Way Home *(story, QST-15)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-the-long-way-home.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

The open corner of a harbour inn at evening, seen from the quay at middle
distance. Under the eaves a three-legged stool stands empty beside a wall, and
on it rests a lyre with a worn wooden frame and seven strings, a cloak folded
beneath it - drawn precisely and set where the eye lands. On the quay beyond, a
black-hulled Greek ship with a single square sail furled is moored, oars
shipped, eyes painted on the bow. The sea runs out to islands on the horizon.
High horizon in the top third, warm low light, no sun in the picture.
Wash: warm ochre on the inn wall and the lyre, cold slate blue on the sea, soot
on the hull, dusty grey-green on the islands, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The stool, the lyre and the folded cloak, and the moored ship, well inside the
middle 90% of the page height; the full width survives the crop. The sea and the
islands may run to the margins.
```

## quest-the-bull-in-the-hill — The Bull in the Hill *(mini, QST-21)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/quest-the-bull-in-the-hill.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A bare limestone hillside at dusk, seen from the sheep track at middle distance.
A cave mouth stands black in the slope, taller than a man, its lower lip worn
smooth. On the flat stone before it a shepherd's clay lamp lies on its side,
gone out, beside a crook - drawn precisely and set where the eye lands. The
grass at the entrance is trodden to mud and marked with two or three broad
cloven prints. A few sheep keep well off on the far slope, all facing the cave.
High horizon in the top third, last light on the ridge, no sun in the picture.
Wash: dry ochre on the slope, soot in the cave mouth, cold slate blue on the far
ridge, dusty grey-green on the scrub, flat.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The cave mouth, the lamp and the crook well inside the middle 90% of the page
height; the full width survives the crop. The slope and the far ridge may run to
the margins.
```
