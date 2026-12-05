# The vehicles — plates (vehicle-veh-01 … vehicle-veh-23)

Twenty-three plates, one per vehicle card (`data/vehicles.json`), in deck order.
Drawn like pages from a **carrier's trade catalogue**: the machine in full
profile, working, crewed lightly or not at all, with the wear its story earns
it. A4 landscape proportion — the card crops a wide band from the middle.

How many pixels is not stated here: the marker under each heading carries the figure, derived from the card's safe area at the print scale `data/mint.json` declares, and a number typed into this file fails `node tools/build-prompts.mjs --check`.

## Shared preamble — paste ahead of every prompt below

```text
This is a PLATE: one whole drawn page of artwork, and nothing else. It
is NOT a card. The card frame, the title, the card code, the stat icons,
the rules text and the flavour text are all set by machine afterwards,
from the data, over a crop of this page. Draw the picture alone, edge to
edge - no panel, no banner, no border rule, no box, and no lettering of
any kind anywhere on the page.

Fine pen-and-ink drawing on aged paper, finished by hand with thin
watercolour washes: a plate from an illustrated book of conveyances.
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

One vehicle in full working profile, filling the width of the page, on a
short strip of its own ground - rail, water, or road. Every strap,
rivet, lashing and repair visible and true; in daily use, well
maintained, never ruined. The page is worn from the road: creases, a
grimy corner, faint foxing. The silhouette reads clearly.

Strictly no gradients, no glow, no drop shadows, no soft airbrushed
shading, no lens effects. No text, no letters, no livery lettering, no
border rule.
```

## Negative prompt — for every plate below, except where a plate says otherwise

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
matte, mount, numbers, grimdark, ruined, wrecked, apocalyptic, modern
vehicle, diesel, car, truck
```

## vehicle-veh-01 — The Reach Flyer *(train)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-01.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An express steam locomotive with polished brass domes and two elegant
coaches, drawn at speed with hatched motion in the smoke laid flat along the
boiler. Mail sacks visible through a coach door; a long-necked oil can
holstered on the footplate. Slim driving wheels taller than a man.
Wash: rust red frames, ochre brass, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-02 — Steppe Hauler *(train)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-02.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A massive freight locomotive with twelve laden trucks curving away to the
page edge, standing at a water tower taking on water, steam feathering from
the safety valve. Coal piled high and boarded; chains and load-binders on
every truck. Wash: cold slate boiler, ochre on the timber loads, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-03 — Old Smoke *(train)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-03.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An elderly little locomotive of an earlier pattern, every panel from a
different decade, boiler bands mismatched, chimney extended with a riveted
collar, one buffer replaced in timber. Steam leaks drawn as small honest
wisps at three joints. She pulls two trucks and does her best. A young
engineer leans out, fond and resigned. Wash: rust red patches over grey,
flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-04 — Gullwing *(ship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-04.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A slim two-masted courier sloop heeled into a drawn wave-line sea, every sail
set and straining, spray hatched off the bow. A storm lantern rigged
prominently at the masthead. Deck cargo lashed low and neat; a narrow hull
built for nothing but speed. Wash: cold slate sea, ochre deck, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-05 — Saltreach Pride *(ship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-05.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A broad three-masted trading ship riding calm water at anchor, hull ribbed
with heavy wales, cargo swinging aboard on a yard tackle. Scars of old
repairs in the planking, each one neat. Boats alongside; gulls drawn as
quick pen loops. Wash: cold slate sea, rust red hull wales, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-06 — Ember Coast Trader *(ship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-06.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A fat, friendly coasting vessel with a patched lateen sail, deck stacked with
barrels, crates and one tethered goat, running close along a drawn dune
shoreline with palms. Fenders of woven rope all down the hull; washing dries
on a stay. Wash: warm ochre sail and dunes, cold slate sea, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-07 — The Dunhaven Column *(caravan)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-07.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A desert caravan of four high-wheeled wagons in file, water butts strapped
three deep on every side, canvas tilts bleached pale, the lead wagon flying a
faded pennant. Draught teams in fringed sun-harness; heat shimmer drawn as
sparse wavy hatching above the sand. Wash: warm ochre throughout, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-08 — The Fenway Wagons *(caravan)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-08.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Three low wagons with absurdly wide barrel-stave wheels crossing a plank
causeway over drawn reed marsh, mud to the axles and no further - the wheels
are winning. Poles, plank bundles and coiled rope lashed to every side for
the next bad crossing. Wash: dusty grey-green marsh, ochre timber, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-09 — The Varl Wagonrow *(caravan)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-09.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Four wagons climbing a hatched upland track in switchbacks, double ox-teams
leaning into the grade, wheel-chocks swinging ready on chains, the last wagon
fitted with a screw brake a crewman rides full-time. Cargo netted low.
Wash: warm ochre track and hides, grey-green upland grass, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The lead ox-team, the last wagon's screw brake and the crewman riding it
inside the middle 84% of the page width; the full height survives the crop.
The upper switchbacks may run to the margins. Low horizon in the bottom
third.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-10 — Bay Courser *(horse)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-10.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall bay riding horse at a flying trot across open grass, tack light and
racing-spare, mane braided against the wind, saddlebags small and tight. The
gait drawn with engraved motion lines at the hooves. Proud, slightly
unreasonable eye. Wash: warm ochre coat, grey-green grass, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-11 — Steppe Pony *(horse)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-11.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A shaggy, thick-necked pony standing untethered in light snow, fully laden
with neat panniers, mail satchel and a rolled tent, digging through the snow
crust with one hoof for grass and finding it. Frost in the fetlocks; an
expression of complete self-sufficiency. Wash: pale slate snow, ochre
panniers, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-12 — Black Malchior *(horse)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-12.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall black gelding walking a moonlit road at an even, certain pace, rider
asleep in the saddle, reins slack. The night is drawn as dense cross-hatch
sky and bare-paper road; the horse's ears are forward, reading the dark. A
shuttered lantern hangs UNLIT from the saddle - he does not need it.
Wash: cold slate blue on the night, flat; the horse nearly all ink.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-13 — Nine and the Drum *(sled)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-13.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A long freight sled on steel-shod runners, low and narrow, lashed under a
canvas with a rope net over the load, drawn large and near at the rear of the
team. NINE dogs harnessed in a single gang line ahead of it - eight in the
traces and the lead bitch out in front of them, nine harnessed animals to be
counted - deep-chested and thick-coated, harness and tug lines drawn taut and
true; the lead dog turning her head back along the line. A TENTH dog runs
loose alongside the gang line, plainly unharnessed and carrying no tug line -
the spare. A driver standing on the runners at the rear, hooded, one hand on
the handlebar and the other on the snow hook. The gang line is NOT a flat
frieze across the page: it recedes, the near dogs drawn large and low and the
lead dog smaller and higher, so the team climbs from the bottom left towards
the upper right. Ground of wind-scoured hard snow with sastrugi ridges hatched
across it, worked right down to the bottom edge. Wash: cold slate on the snow
shadow, ochre on the canvas, rust red on the harness, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The sled, the driver, the loose spare and the lead dog ALL inside the middle
84% of the page width - nothing the card names may sit against the left or
right margin.
The team and its ground FILL THE PAGE. The sled and the near dogs stand in the
bottom half, the lead dog sits no lower than the middle of the page, and no
more than the top quarter is empty sky. A page that is half blank paper is a
rejected page: the card window is 1.34 and takes the whole height, so empty
sky here is empty sky on the card.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-14 — The Red Lantern *(steam junk, ship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-14.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A large ocean-going junk in full profile: high transom stern, flat bow, FIVE
masts, each carrying one fully battened lugsail - five sails to be counted,
the tall ones amidships and shorter ones at the ends. Every batten drawn as a
hard horizontal line across the sail, the sails hauled taut and shown from the
lee side. A squat riveted iron funnel amidships, bolted to a deck plinth and
guyed, plainly fitted to a wooden ship after she was built, trailing a flat
hatched smoke plume laid along the wind. Hull built in bulkheaded sections
with the compartment lines visible above the waterline; a big balanced rudder
shipped through the stern. Deck cargo lashed under matting; a single paper
lantern hung at the break of the poop. Wash: rust red on the sails and the
lantern, ochre on the hull timber, cold slate on the funnel and the sea, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The hull, the funnel, all five sails and the stern lantern inside the middle
84% of the page width - nothing the card names against the left or right
margin.
The ship FILLS THE PAGE: the hull sits across the lower third and the rig
carries to the top quarter, so the sails occupy the height rather than leaving
it as sky. Sea worked right down to the bottom edge. No more than the top
eighth of the page is empty air. A page that is half blank paper is a rejected
page: the card window is 1.39 and takes the whole height, so empty sky here is
empty sky on the card.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-15 — The Carrion Queen *(pirate steamer, ship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-15.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

**This plate overrides the shared negative prompt**: drop `ruined` and
`wrecked` from it. They would otherwise fight the one thing the card is about.
Keep `grimdark` and everything else — she is a working ship with ruined
canvas, not a ghost.

```text
[PREAMBLE]

EXCEPTION TO THE PREAMBLE. The preamble asks for a vehicle in daily use, well
maintained and never ruined. That holds for this ship's HULL, her gun and her
gear - hard-used, but kept, and she is at sea earning. It does NOT hold for
her SAILS, which are ruined and must be drawn ruined.

A rakish three-masted ship in full profile, hull rendered near-solid black
with dense cross-hatching, only the sheer line and the gunports left as bare
paper. Sails black and gone to ribbons - long ragged tears, missing panels,
edges frayed into streamers, patched twice with cloth of a different weave and
patched badly. A tall thin iron funnel wedged in behind the foremast where it
plainly does not belong, guyed with wire, trailing flat hatched smoke laid
along the wind: the boiler was bolted in below by somebody who did not care
what it did to her lines, so the rig must look interfered with rather than
designed. Bow chase gun run out; boarding grapnels racked along the rail. No
flag, and an empty flag halyard drawn slack. Wash: cold slate on the sea and
the smoke, one small note of rust red at the waterline, flat. The hull takes
no wash - the black line does all of it.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
Hull, funnel, bow chase gun and the whole of the ragged rig inside the middle
84% of the page width - nothing the card names against the left or right
margin.
The ship FILLS THE PAGE: the hull sits across the lower third and the rig
carries to the top quarter. Sea worked right down to the bottom edge, and no
more than the top eighth of the page is empty air. A page that is half blank
paper is a rejected page: the card window takes the whole height, so empty sky
here is empty sky on the card.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-16 — The Pilgrim's Patience *(airship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-16.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A large airship in full profile: a long varnished-silk envelope the length of
a chapel, with a lengthwise seam and a hatched net of rigging over the whole
of it, gathered into catenary lines that carry a slender wicker gondola slung
well below. Gondola glazed along its length, a small propeller on an outrigger
at the stern. A CREW OF FOUR aboard and all four visible - four, to be counted
- at the glazing, at the wheel and at the open cargo door. Through that door:
mail sacks, a strapped medicine chest with a cross-braced lid, and one very
well-dressed passenger with a hat box, because she carries mail, medicine and
expensive people and the page should say which. Mooring lines trailing. Wash:
ochre on the envelope, cold slate on the cloud, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
Envelope, gondola, propeller and all four crew inside the middle 84% of the
page width - nothing the card names against the left or right margin.
She FILLS THE PAGE: the envelope spans nearly the whole width of it and the
gondola hangs well below, so between them they occupy the height. The ground
is a hatched cloud bank and a horizon drawn tiny in the BOTTOM EIGHTH - she is
in the air and the page has to say so - and no more than the top eighth is
bare paper. A page that is half blank paper is a rejected page.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-17 — The Sweep of Vossgard *(sweep-rigged airship)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/vehicle-veh-17.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An airship in full profile, smaller and more angular than a passenger craft,
with the sweep rig that is the whole point of the card: down each flank, a
long FIXED upper spar running the length of the gondola, and below it a
HINGED lower spar pivoting at the bow end, with a tall trapezoid of sailcloth
laced between the two. EIGHT crew row her, and the page must show eight: four
at the handles along the NEAR gondola side, drawn full and caught mid-stroke,
and the other four at the far flank's handles with their heads and shoulders
over the gondola coaming, so the count reads as eight rather than four. The
lower spar is swung well aft of the upper one so the sail is raked - it is
being rowed through the air. Draw the hinge, the pivot pin and the guy lines
plainly; this is a mechanism, not a decoration. The far sweep just visible
past the hull. Small propeller at the stern. Wash: dusty grey-green on the
sail, ochre on the envelope, rust red on the ironwork at the hinges, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The gondola, the crew at the handles, and the whole of the near sweep - upper
spar, lower spar, hinge - inside the middle 84% of the page width; nothing the
card names against the left or right margin.
She FILLS THE PAGE: envelope and gondola together occupy the height, the
envelope running nearly the full width. Horizon tiny in the bottom eighth, and
no more than the top eighth bare paper. A page that is half blank paper is a
rejected page.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-18 — The Concordia *(Roman war galley)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/vehicle-veh-18.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A Roman quinquereme in full profile on a calm drawn sea, rowing: three banks
of oars down the near side caught together mid-stroke, every blade in the
water at once, the oarports in three staggered rows along a long low black
hull. A bronze ram at the waterline of the bow, three-finned, green with
verdigris. A large painted eye on the bow planking. Single mast stepped with
the square sail brailed up to the yard; a small steering oar each side of the
curved stern, which rises in a tall fan-like sternpost. Marines with oval
shields stand along the fighting deck; a boarding bridge with a spike
(a corvus) stands upright at the bow, held by its pulley rope. Wash: rust
red hull wales, ochre deck and sail, verdigris on the ram, cold slate sea,
flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The whole vessel, bow to stern, inside the middle 84% of the page width;
nothing the card names against the left or right margin. She FILLS THE
WIDTH; water and sky take the rest, and no more than the top eighth is bare
paper.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-19 — The Lupa *(liburnian galley)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/vehicle-veh-19.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A light, low Roman liburnian galley run up on a shingle beach at a river
mouth, bow on the stones, two short banks of oars shipped and stowed upright
along her side. One mast with a furled square sail; a small beak at the
bow. Her crew of thirty are dragging her the last yard up the beach on two
ropes, feet braced, and a pair of them are already unloading amphorae
handed down over the bow. A she-wolf painted small on the bow planking.
Wash: ochre hull and shingle, grey-green river water, cold slate sea beyond,
flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The whole vessel, bow to stern, inside the middle 84% of the page width;
nothing the card names against the left or right margin. She FILLS THE
WIDTH; water and sky take the rest, and no more than the top eighth is bare
paper.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-20 — Old Tunny *(Mediterranean fishing boat)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/vehicle-veh-20.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A broad, open Mediterranean fishing boat, double-ended, with a single lateen
yard and a patched sail, a painted eye on each bow. Five fishermen haul a
heavy net over the side together; a tunny as long as a man is half over the
gunwale, its tail still in the water, and two more lie in the bilge among
coils of rope and a basket of floats. A clay water jar lashed to the mast
step. Close inshore: a headland with a watchtower drawn small on the right.
Wash: ochre sail, rust red eye and wales, grey-green inshore water, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The whole vessel, bow to stern, inside the middle 84% of the page width;
nothing the card names against the left or right margin. She FILLS THE
WIDTH; water and sky take the rest, and no more than the top eighth is bare
paper.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-21 — The Herring Lass *(northern drift-net lugger)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/vehicle-veh-21.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A tarred two-masted northern fishing lugger at dawn on a grey swell, her
foremast lowered and the mizzen set, lying head to wind at the end of a
long drift net that runs away from her in a line of cork floats across the
whole width of the page. Four crew in oilskins haul the net in over a roller
at the bow, silver herring shaken out of the mesh into the hold in a
glittering heap, gulls wheeling in quick pen loops. Wash: tarred near-black
hull warmed with ochre, dusty grey-green swell, rust red tan sail, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The whole vessel, bow to stern, inside the middle 84% of the page width;
nothing the card names against the left or right margin. She FILLS THE
WIDTH; water and sky take the rest, and no more than the top eighth is bare
paper.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-22 — Drebbel's Folly *(oared wooden submarine)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/vehicle-veh-22.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

An early submarine drawn half above and half below a river's surface in a
cut-away view, the waterline crossing the page: a big rowing boat roofed
over with a curved deck of greased hides, stitched and lashed over hoops.
Below the line, six oars a side come out through leather sleeves tied tight
round each loom; a small glass port in the bow; a pair of tubes rising to
the surface held up by floats. Above the line, a little crowd on a stone
river stair, watching. Through the cut-away, the oarsmen sit in the
half-dark and an inventor in a long coat holds up a stoppered jar. Wash:
dusty grey-green river, ochre hides, rust red on the leather sleeves, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The whole vessel, bow to stern, inside the middle 84% of the page width;
nothing the card names against the left or right margin. She FILLS THE
WIDTH; water and sky take the rest, and no more than the top eighth is bare
paper.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```

## vehicle-veh-23 — The Lantern Fish *(brass steam submarine)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 landscape, 3:2. At least **866 px on the long side** (a landscape card window of 55 x 36.7 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/vehicle-veh-23.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A riveted brass submarine the length of a barge, drawn fully under the sea
in side view a few fathoms down, cigar-shaped with a low conning tower, a
row of thick round glass ports along her flank with lamplight showing
behind them as flat ochre (not a glow), a propeller and cross-shaped rudders
at the stern, diving planes at the bow. Below her the sea floor: rocks,
weed and the broken ribs of an old wreck half buried in sand; a few fish
and a ray drawn as a naturalist would. Surface drawn as a wavering hatched
line near the top of the page. Wash: ochre brass, cold slate sea, grey-green
weed, flat.

FRAMING. A4 landscape plate, whole page drawn edge to edge.
The whole vessel, bow to stern, inside the middle 84% of the page width;
nothing the card names against the left or right margin. She FILLS THE
WIDTH; water and sky take the rest, and no more than the top eighth is bare
paper.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 80% of its height - everything that matters
must sit between 10% and 90% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 242, on the 2112 x 1408 page this deck is drawn at. It
is not a rule of thumb.)
```
