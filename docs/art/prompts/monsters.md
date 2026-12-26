# The monsters — A4 plates (monster-cinder-wolf … monster-minotaur)

Twenty-one full-page studies, one per monster card, in deck order (MON-01 … MON-21).
MON-15 to MON-19 are the monsters of Homer's Odyssey (`data/campaigns.json`) and are
drawn exactly as the rest are: observed, at a wary distance, doing what they do.
Drawn like plates from a **field bestiary**: the creature observed from a safe
distance and recorded honestly, not a battle scene. One creature per plate, in
its home ground, with one small mundane object for scale where noted.

The four elements keep the palette honest: fire subjects carry rust red, earth
dusty grey-green, water cold slate blue, air the near-neutral pale tints. No
glow anywhere, ever — a fire monster is drawn hot the way an engraver would
draw it: hatching, smoke, and heat-shimmer lines, never light effects.

A4 portrait page. How many pixels is not stated here: the marker under each heading carries the figure, derived from the card's safe area at the print scale `data/mint.json` declares, and a number typed into this file fails `node tools/build-prompts.mjs --check`.

## Shared preamble — paste ahead of every prompt below

```text
This is a PLATE: one whole drawn page of artwork, and nothing else. It
is NOT a card. The card frame, the title, the card code, the stat icons,
the rules text and the flavour text are all set by machine afterwards,
from the data, over a crop of this page. Draw the picture alone, edge to
edge - no panel, no banner, no border rule, no box, and no lettering of
any kind anywhere on the page.

Fine pen-and-ink drawing on aged paper, finished by hand with thin
watercolour washes: a plate from an illustrated bestiary. Drawn with a
nib - a fine, springy, varied line, only a little heavier round the
outside of a form than within it, thinning and breaking where the light
catches an edge. Never a thick uniform outline.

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

A full-page bestiary plate: one creature filling the page, full length,
drawn from observation at a wary distance, standing in a strip of its
own terrain on a short ground line. The pose is characteristic
behaviour, not attack. The page is worn from travel - creases, a thumbed
corner, faint foxing - but the drawing is careful. The silhouette reads
clearly.

Strictly no gradients, no glow, no drop shadows, no soft airbrushed
shading, no lens effects, no magic particles. No text, no letters, no
border rule.
```

## Negative prompt — for all of them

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
matte, mount, chibi, cute, magic particles, glowing runes, fire glow,
light rays, battle scene, multiple creatures, human figures
```

## monster-cinder-wolf — Cinder Wolf *(fire, MON-01)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-cinder-wolf.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A lean grey wolf, ribs prominent, mid-prowl across dry grass - and behind its
ribcage the hatching deepens to a banked-coal darkness, with thin trails of
drawn smoke rising off its spine. Where it has walked, the grass is rendered
as burnt stubble in a neat trail of rings. Scale object: a scorched shepherd's
crook abandoned on the ground line. Wash: rust red inside the ribcage and on
the burnt trail, flat, no glow.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
Head, ribcage and the shepherd's crook inside the middle 39% of the page
height; the full width survives the crop. The burnt trail and the smoke off
the spine may run to the margins. Head low, turned three-quarters toward the
centre of the page.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-ash-drake — Ash Drake *(fire, MON-02)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-ash-drake.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A wingless drake the size of an ox, low-slung like an eel crossed with a
crocodile, swimming half-submerged through loose scree - stones piling in a
bow-wave at its chest. Plated hide drawn as overlapping ash-grey scutes,
cracked at the joints where the hatching goes coal-dark. A thin line of smoke
from each nostril. Scale object: a miner's abandoned pick bent double.
Wash: rust red in the hide cracks, grey-ochre on the scree, flat.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
Head, the bow-wave at the chest and the bent pick inside the middle 39% of the
page height; the full width survives the crop. The tail and the outer scree
may run to the margins. Head at the near end, low and turned toward the
centre.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-forge-wight — Forge Wight *(fire, MON-03)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-forge-wight.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A figure the shape of a smith at work, but made entirely of riveted black
iron plates that no smith ever forged, kneeling in an old mine tunnel to mend
a broken cart rail with its bare hands. The seams between its plates are
hatched deep-dark with a heat that is drawn, never glowing. Its head is a
smith's hood with nothing visible inside. Around it: neat rows of mended
tools, laid out like offerings. Wash: rust red on the seams and the mended
iron, cold slate on the tunnel stone, flat.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
The hood, both hands and the mended cart rail inside the middle 39% of the
page height; the full width survives the crop. The tunnel roof and the outer
rows of tools may run to the margins. Hood turned down to the work.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-barrow-troll — Barrow Troll *(earth, MON-04)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-barrow-troll.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A massive troll seated half-out of a broken burial mound like a man getting
out of bed, turf and stone slabs shed from its shoulders. Its hide is drawn
as packed earth and root: grass grows in its elbow creases and a small thorn
bush from one shoulder. Ancient grave-goods - a torc, a broken sword - hang
tangled in its chest hair. The face is heavy, patient and very hungry.
Scale object: a toppled standing stone. Wash: dusty grey-green on the turf
and hide, ochre on the bared earth, flat.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
Face, both shoulders, the grave-goods at the chest and the toppled standing
stone inside the middle 39% of the page height; the full width survives the
crop. The mound and the shed slabs may run to the margins. Face level and
turned toward the reader.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-stone-boar — Stone Boar *(earth, MON-05)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-stone-boar.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A boar the size of a plough-ox with a hide of rounded river-boulder lumps,
moss in the seams, rooting peaceably at the base of an oak - the furrow it
has turned is drawn deep and neat as plough-work. Small bright eye, tusks
like worn pick-heads. Scale object: an upturned foraging basket spilling
mushrooms beside the furrow. Wash: dusty grey-green moss over grey hide,
ochre in the turned earth, flat.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
Head, tusks, the turned furrow and the spilled basket inside the middle 39% of
the page height; the full width survives the crop. The oak's crown and the far
end of the furrow may run to the margins. Head down to the ground, the eye
still visible.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-gravel-wyrm — Gravel Wyrm *(earth, MON-06)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-gravel-wyrm.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A blind legless wyrm, thick as a barrel and long as a wagon train, breaching
out of a scree slope in an arch - head like a battering ram of plated shale,
no eyes at all, mouth a ring of grinding stones mid-crush around a boulder.
Its castings - neat cairns of crushed, sorted ore - trail down the slope
behind it. Scale object: a surveyor's tripod, flattened. Wash: cold slate on
the plates, ochre on the castings, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-mire-strangler — Mire Strangler *(water, MON-07)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-mire-strangler.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A fen horror mostly implied: a dry, inviting path through black-water marsh,
and beneath the drawn ripples either side a tangle of pale root-like limbs
converging on it, one breaking the surface in a slow arch of many joints. At
the path's end, hung neatly on a dead willow branch: a traveller's hat and
satchel it has no use for. Wash: cold slate on the water, dull grey-green on
the reeds, the limbs bare paper, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-reef-serpent — Reef Serpent *(water, MON-08)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-reef-serpent.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A great serpent coiled twice around a harbour marker-post in easy loops, head
level with a moored fishing boat's gunwale, accepting a fish laid on the
transom - the fisherman's arm just entering frame, offering it. Scales drawn
as overlapping engraved crescents, barnacles on the older coils. The sea is
ruled wave lines. Wash: cold slate blue on the sea and the deep coils, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-deepwater-maw — The Deepwater Maw *(water, MON-09, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-deepwater-maw.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Open sea drawn in ruled wave lines, a two-masted trader heeled hard over in
the foreground - and beneath it, filling the whole lower page, the Maw rising:
a mouth wider than the ship is long, ringed with baleen-like teeth drawn as
ranked portcullises, old anchors and a church bell tangled in the gum line.
Only the mouth and one vast eye are shown; the rest is hatched depth.
Wash: cold slate blue graded by hatch density only, never by tone, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-rime-harpy — Rime Harpy *(air, MON-10)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-rime-harpy.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A gaunt bird-woman perched on a wind-carved ice cornice, wings half-folded,
feathers drawn as overlapping icicle shapes with frost hatching at the edges.
She is examining a stolen brass compass in one clawed foot with the intensity
of a magpie. Around the nest below: a hoard of buckles, coins, a spyglass, a
locket, all drawn small and precise. Wash: pale slate on the ice and
feathers, one ochre note on the hoard's brass, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-dust-devil — Dust Devil *(air, MON-11)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-dust-devil.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A standing spiral of wind made visible only by what it carries: grit, straw,
a snatched hat, torn sacking, drawn as a tight column of hatched motion lines
from ground to head height, leaning with intent. In the spiral's core, faint
and easy to miss, the suggestion of a face in profile. It crosses a desert
track past a laden, buckling handcart. Wash: warm ochre in the carried dust
only; the wind itself is bare paper and line, flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-storm-roc — Storm Roc *(air, MON-12)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-storm-roc.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An immense eagle mantling on a sea-cliff pinnacle, wings half-spread the full
width of the page, feathers drawn as ranked engraved barbs with storm-cloud
hatching massed behind and below it - the weather is arriving with the bird.
In one talon, held gently, a full-grown ram, looking resigned rather than
harmed. Far below at the cliff base, a tiny climber on a rope, mid-ascent,
lunch in a shoulder bag. Wash: cold slate on the storm and wing shadow,
flat.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-vhalrik-the-cinder-crowned — Vhalrik, the Cinder-Crowned *(fire, MON-13, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-vhalrik-the-cinder-crowned.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An enormous four-limbed dragon at rest on a mountain hoard, coiled rather than
rearing, chin down on crossed forelimbs so the head is level with the viewer
and unmistakably awake and thinking. Long neck, folded ribbed wings drawn
tight to the flanks, scales as overlapping plates hatched heavier along the
spine. A crown of blunt fused horns crusted with cooled slag - the cinder
crown, drawn as rock, never as fire. The hoard is coin, plate, chain and
broken harness, hatched as a slope he is lying on rather than a pile beside
him. Between the plates of his chest the hatching deepens to banked coal.
Scale object: a full-sized wagon wheel among the coin, no taller than one of
his claws. Wash: rust red between the chest plates and along the hoard, ochre
on the coin, flat, no glow.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
Head, crown, both forelimbs and the wagon wheel inside the middle 39% of the
page height; the full width survives the crop. The tail and the far wing may
run to the margins. Head turned three-quarters toward the centre of the page.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-hoarwyrm — The Hoarwyrm *(air, MON-14)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-hoarwyrm.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A long wingless serpentine dragon riding the air above a tundra ridge, its
body drawn in three great horizontal undulations across the page with the
head at the near end, low and forward. White-scaled: almost all bare paper,
with the form built from the sparest contour hatching, so it reads as pale
against the darker hatched sky rather than as an outline. A ruff of fine
spines along the neck, each rimed with a hard crust of frost drawn as short
crisp ticks. Long narrow head, no horns, eyes set forward. Beneath it the
ground goes white in a widening band where the cold has come with it, and a
herd of reindeer, drawn very small, moves out of that band. Wash: cold slate
in the sky only, a single pale grey-green note on the frost; the wyrm itself
takes no wash at all.

FRAMING. A4 portrait plate, whole page drawn edge to edge.
The card window this plate will be cut down to is WIDE AND SHORT: it keeps the
full width of the page but only the middle 39% of its height. So the head, the
neck ruff and the first undulation of the body must ALL sit between 20% and
80% down the page - outside that band nothing can be relied on. Head in the
upper half of that band, low and forward. The far coils, the reindeer and the
sky may run to the margins. Horizon about three-quarters down the page.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-polyphemus — Polyphemus the Cyclops *(earth, MON-15, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-polyphemus.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An enormous one-eyed shepherd, drawn as a man the size of a hillside rather
than a beast, sitting in the mouth of his cave milking a ewe into a wooden
pail with careful hands; racks of drying cheeses and pens of lambs and kids
behind him in the cave's shadow, and a flat stone the size of a cart leaning
beside the entrance. The one eye is large, mild and open, under a shaggy brow -
not glowing, not bloodshot. Scale object: a full-grown ram beside his foot,
no bigger than his hand. Wash: dusty grey-green on the cave rock and the
fleece, ochre on the cheeses, flat.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-laestrygonian — Laestrygonian *(earth, MON-16)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-laestrygonian.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A giant, twice the height of a man and proportioned like one, standing on the
lip of a cliff above a harbour with a boulder the size of a boat raised over
his head in both hands, looking down and to the left at something off the
page; a plain belted tunic, thick forearms, hair tied back. The cliff drops
away below him to a basin of water in which, small, a single black ship is
drawn. Wash: cold slate on the harbour, warm ochre on the rock, flat.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-scylla — Scylla *(water, MON-17, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-scylla.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Six long dog-like necks reaching down out of a cave mouth halfway up a smooth
sea-cliff, each ending in a narrow head with rows of teeth - drawn as an
observed animal, mouths half-open like a hunting dog's, no snarl and no
drool - the body hidden in the dark of the cave, twelve dangling feet just
visible. Below, a strip of grey sea against the cliff foot. Scale object: a
ship's oar, floating. Wash: cold slate on the sea and the cliff, flat, no
glow.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-charybdis — Charybdis *(water, MON-18, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-charybdis.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A whirlpool the width of the page seen from a little above, the sea drawn
down into a funnel of hatched rings with the black sand of the seabed just
showing at its throat, foam and broken timbers riding the rim; above it, on a
rock at the top of the page, a fig tree in full leaf leaning out over the
water. No face, no creature, no eyes in the water. Scale object: a ship's
mast and keel lashed together, riding the outer ring. Wash: cold slate on
the water, deeper toward the throat, grey-green on the fig, flat.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-sirens — The Sirens *(air, MON-19, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-sirens.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Two women sitting side by side in a flowering meadow at the top of a low
shore, singing - mouths open, hands in their laps, drawn from a little
distance and quite still, dressed plainly; the meadow around them is heaped
with bleached human bones and shrivelled skin among the flowers, drawn as
matter-of-factly as the flowers. Wings only if small and folded, feathered
like a gull's, never spread. Behind them, small on the water, a ship with its
oars raised passing by. Wash: pale ochre on the meadow, grey-green on the
sea-grass, cold slate on the water, flat.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-great-squid — The Great Squid *(water, MON-20)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: A4 portrait. At least **1260 px on the long side** (a portrait card window of 53.3 x 80 mm printed at 2 x card size, 200 dpi); 1890 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/monster-great-squid.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A giant squid drawn as a naturalist's plate, in the dark water of the deep:
a long tapering mantle with two broad fins at its tip, one enormous eye the
size of a plate, eight arms and the two much longer feeding arms trailing
behind, suckers ringed and drawn true. It is swimming away, mantle first,
unhurried. For scale, small in the upper part of the page, the brass hull of
a submarine with its row of lit round ports, which the squid is passing.
A thin cloud of ink unfurls behind it as hatching. No gore, no ship in its
arms, nothing staged as an attack. Wash: rust red and ochre on the squid,
cold slate water, flat.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```

## monster-minotaur — The Minotaur *(earth, MON-21, unique)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/monster-minotaur.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

The Minotaur sitting alone on a low stone step at a turning of the
Labyrinth, seen from a wary distance, three-quarter view facing right: heavy
shoulders stooped, forearms resting on his knees, his great dark bull's head
lifted a little to look at a thin shaft of daylight that falls from high on
the wall. One horn, his left, is broken off short. A plain bronze ring in the
nose, tired amber eyes, a ragged rust-red kilt with a wide leather belt, and
on his left wrist a broken bronze cuff with two loose links. Pale stone walls
curve away behind him with no door in sight. Scale object: a dropped ball of
dull red thread by his hoof, its end trailing. He is frightening, and sad as
well: he never chose the maze. Wash: dusty grey-green and oatmeal on the
stone, umber on the hide, rust red on the kilt and the thread, flat.

FRAMING. A4 portrait, whole page drawn edge to edge.
The creature's head and the scale object inside the middle 39% of the page
height; the full width survives the crop. Terrain and sky may run to the
margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 39% of its height - everything that matters
must sit between 30% and 70% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 340.5 x 200, on the 1280 x 1920 page this deck is drawn at. It
is not a rule of thumb.)
```
