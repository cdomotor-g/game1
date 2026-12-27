# The plants — the whole plant, and a sprig of it (plant-holm-oak … )

One plate for every plant in `data/flora.json`, in that file's order, one per card of the plant deck
(`data/plantcards.json`). A plant's plate has one job no other plate here has: a player names the plant from it, so
it must be **botanically correct**. The whole plant stands at one side in its own country and a large sprig of the
same plant at the other, with everything a flora would use to tell it from its neighbours.

What each picture was checked against, and where that came from, is `data/botany/notes.json`; how the first 128 were
drawn and which were drawn again is in `docs/art/batches/plant-cards-1.md` and `plant-cards-2.md`. A new plant gets
its list of features from a botanical source BEFORE it is drawn, and its picture is compared with the list after.

**These briefs are the source, not the text to send.** On ElevenLabs a plant is drawn from about 80 words with no
reference picture (`.claude/skills/art-pipeline/prompts.md`, *Card*): the few features that name it, taken from its
brief below. Draw three, show them, then the rest.

A4 landscape, 3:2 — the card crops a wide band from the middle. How many pixels is not stated here: the marker under
each heading carries the figure.

## Shared preamble — paste ahead of every prompt below

```text
This is a PLATE: one whole drawn page of artwork, and nothing else. It
is NOT a card. The card frame, the title, the card code, the stat icons,
the rules text and the flavour text are all set by machine afterwards,
from the data, over a crop of this page. Draw the picture alone, edge to
edge - no panel, no banner, no border rule, no box, and no lettering of
any kind anywhere on the page.

Fine pen-and-ink drawing on aged paper, finished by hand with thin
watercolour washes: a plate from an illustrated flora. Drawn with a nib
- a fine, springy, varied line, only a little heavier round the outside
of a form than within it, thinning and breaking where the light catches
an edge. Never a thick uniform outline.

All tone is hatching: short feathered strokes laid along the form and
crossed over one another in the darks, fine and dense enough to read as
continuous shadow at arm's length and still be separate strokes close
up. Nearly every surface carries some. Bare paper is kept for the
brightest highlights only.

Thin translucent watercolour is washed OVER the finished ink, so the
hatching reads through the colour everywhere: it tints the drawing, it
never fills it. The washes are uneven - a little darker where they pool
against an edge, stopping short of the line as often as they cross it.
Muted and desaturated throughout, dusty grey-green, warm ochre, soft
umber, cold slate blue. Paper is warm aged oatmeal, never white. Ink is
warm near-black, never pure black.

The mood is workaday and observed, never theatrical. This is a world of
trade, weather and repair: ordinary daylight, ordinary ground, and
nothing staged to look frightening or heroic. A dangerous animal is
drawn the way a naturalist draws one - at a wary distance, doing what it
ordinarily does - rather than the way a poster sells a fight.

A wide landscape plate of ONE species of plant, drawn twice. At one side
the whole plant stands in the country it grows wild in, at its natural
habit and proportions; at the other, large in the foreground, a sprig, a
flower head or a shoot of the same plant shows the leaf, the flower and
the fruit at a size where each can be checked. The two are one picture
on one ground, with no line between them.

BOTANICALLY CORRECT before it is handsome. Every feature the brief names
is there and can be counted: how the leaves are set on the stem, how
many to a bunch, the shape of the edge, the number of petals, the way
the fruit hangs. Nothing is borrowed from a commoner relation, and only
what is out together in one season is shown together. No other plant is
drawn large enough to be mistaken for the subject, and there are no
people, animals or buildings.

Strictly no gradients, no glow, no drop shadows, no soft airbrushed
shading, no lens effects. No text, no letters, no labels, no Latin name,
no figure numbers, no scale bar, no border rule.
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
matte, mount, wrong number of petals, wrong leaf arrangement, mixed
species, bouquet, vase, flower pot, garden bed, botanical chart, labels,
figure numbers, scale bar, Latin name, specimen sheet, inset circles,
multiple panels, split scene, people, animals, buildings, fantasy plant,
glowing plant, face in the bark, crowd
```

## plant-holm-oak — Holm oak *(plant, PLT-001)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-holm-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with acorns; do not add flowers. At one side a mature holm oak stands on a dry, stony Mediterranean hillside: a broad, dense, domed crown, almost black-green, on a short stout trunk with dark bark cracked into small square plates. At the other side a large sprig: grey-downy twig, eight to ten alternate, leathery, lance-shaped to oval leaves with smooth or faintly wavy edges, glossy dark green above, two turned over to show the pale grey felted underside. Three brown acorns on short stalks, each about one third inside a shallow cup of flat, close-pressed grey-green scales. No deeply lobed oak leaves, no corky bark, no red holly berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-cork-oak — Cork oak *(plant, PLT-002)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-cork-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with acorns; do not add flowers. At one side a cork oak stands in a dry, grassy Portuguese woodland: a wide, uneven, grey-green crown on thick twisting limbs. The lower trunk has been harvested and is smooth and red-brown, with a clean edge where the thick, furrowed grey cork begins above. At the other side a large sprig: seven or eight alternate, stiff, oval leaves with small sharp teeth, dark glossy green above, one turned to show the grey felted underside, and two red-brown acorns half inside grey cups whose upper scales stand up in a shaggy fringe. Beside it, a curved slab of cork. No deeply lobed leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-aleppo-pine — Aleppo pine *(plant, PLT-003)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-aleppo-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side an Aleppo pine leans on a dry limestone slope above the sea: a slightly bent trunk, red-brown and cracked below, silvery grey above, and a thin, airy, light green crown dotted with old cones. At the other side a large branch: silvery grey twig, tufts of very slender yellow-green needles strictly in pairs, each 6 to 12 cm long. Two closed, glossy red-brown, narrow cones, smooth-scaled, on thick short stalks bent so that the cones point back towards the trunk, and one older one open. A bead of golden resin on the twig. Needles in pairs, never threes or fives; no flat umbrella crown, no fat cone.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-stone-pine — Stone pine *(plant, PLT-004)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-stone-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a full-grown stone pine stands alone on a sandy, sunny Mediterranean coast: a tall, bare, straight trunk with orange-brown plated bark, limbs spreading like umbrella ribs to one wide, dense, nearly flat green crown. At the other side a large branch: stout yellow-buff twig, stiff mid-green needles strictly in pairs, 10 to 18 cm long, and two heavy, almost round, glossy chestnut-brown cones with broad, smooth, bulging scales, one closed, one open with two large dark, sooty seeds behind each scale. A few loose seeds below, one cracked to show the cream kernel. Needles in pairs, never fives; no long narrow cones and no winged seeds.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-italian-cypress — Italian cypress *(plant, PLT-005)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-italian-cypress.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a single tall Italian cypress stands on a dry, rocky Mediterranean hill: a dense, narrow, dark green column tapering to a point, with a broader, wild-shaped cypress further off. At the other side a large sprig: cord-like twigs branching in every direction, covered in tiny, blunt, overlapping dark green scales pressed flat. On it two round green cones and two older grey-brown ones, each 2 to 4 cm, made of about ten shield-shaped scales fitted together like a football, each with a tiny point; one is open. Small yellow pollen cones, 3 to 5 mm, at some twig tips. No needles, no flat fern-like sprays, no berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-wild-olive — Wild olive *(plant, PLT-006)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-wild-olive.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with fruit; do not add flowers. At one side a wild olive grows from a dry, rocky Mediterranean slope: a low, dense, tangled, silver-green crown on a gnarled, twisted grey trunk, more bush than orchard tree. At the other side a large sprig: grey, stiff twig ending in a short spine, narrow, leathery leaves in opposite pairs, 2 to 5 cm long, smooth-edged, grey-green above, several turned to show silvery white undersides. Six to eight small oval fruits, about 1 cm, on short stalks from the leaf joints, some green, some purple-black. Fruits must be small and thin-fleshed, not plump table olives; leaves in pairs, never alternate like willow.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-carob — Carob *(plant, PLT-007)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-carob.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early autumn, when new flowers and ripe pods come together. At one side a carob tree stands on a dry, stony Mediterranean terrace: a wide, low, dark dome on a thick, rough brown trunk. At the other side a large piece of old branch: two or three glossy leaves, each with four pairs of rounded, leathery leaflets and no leaflet at the tip. Several flat, dark brown, slightly curved pods, 10 to 20 cm long with thickened edges, hang from the wood. Short spikes of tiny reddish-green flowers without petals sprout straight from the bark. One pod is broken to show shiny brown seeds. No thorns and no pea-shaped flowers.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-greek-fir — Greek fir *(plant, PLT-008)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-greek-fir.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer, with cones. At one side a Greek fir stands on a rocky limestone mountain in Greece: a tall, broad, dark green pyramid with long, level branches, and cones standing upright near the top. At the other side a large branch: smooth, shiny red-brown twig, single flat needles with sharp points standing out all round it, glossy dark green above, some turned to show two whitish bands below. Two cones stand straight up from the branch like candles, slim cylinders 12 to 16 cm tall, brownish with drops of resin and small pointed golden bracts between the scales. Cones never hang; needles never in bundles.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-oriental-plane — Oriental plane *(plant, PLT-009)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-oriental-plane.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer, with fruit. At one side a huge, old oriental plane stands beside a rocky spring in Greece: a very wide, spreading, bright green crown on a short, massive trunk, bark flaking in patches of brown, cream and whitish. At the other side a large sprig: four or five alternate leaves on long stalks, each cut deeply, well past the middle, into five to seven long, narrow lobes with a few large teeth. One hanging stalk carries four round, bristly fruit balls about 2 cm wide, strung one below another, green turning brown. No shallow maple-like leaves, no opposite leaves, no winged seeds and never a single ball.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-white-poplar — White poplar *(plant, PLT-010)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-white-poplar.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late spring, with leaves and ripe female catkins. At one side a white poplar stands by a river in southern Europe: a broad, rounded crown of dark green and white, a pale grey-white trunk with black diamond marks, and a few young shoots rising from its roots. At the other side a large sprig: white-felted twig, five or six alternate leaves with three to five blunt lobes and uneven teeth, dark green above, two or three turned to show pure white, woolly undersides. One drooping greenish female catkin, 8 to 10 cm long, its capsules splitting to show white, cottony seeds. No heart-shaped leaves, no opposite pairs.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-date-palm — Date palm *(plant, PLT-011)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-date-palm.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early autumn, with fruit; do not add flowers. At one side a tall date palm stands beside a desert pool with sand hills behind: one straight, unbranched trunk, rough with cut leaf stubs, and a round crown of long, arching, grey-green feather leaves with heavy bunches of fruit hanging below. At the other side, large: the lower part of one leaf with stiff, narrow, V-folded, pointed leaflets and, nearer the trunk, long sharp spines; beside it a hanging bunch of orange-yellow strands crowded with oblong dates, some yellow, some amber, some wrinkled brown, one split to show a single long grooved seed. No coconuts, no fan-shaped leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-umbrella-thorn — Umbrella thorn *(plant, PLT-012)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-umbrella-thorn.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Dry season, with ripe pods; do not add flowers. At one side an umbrella thorn stands alone on golden East African grassland: a wide, flat-topped, grey-green crown on dark, forking trunks. At the other side a large sprig: grey-brown twig with paired thorns of two kinds, some long, straight and white, some short, brown and hooked; tufts of tiny, feathery, twice-divided leaves with six pairs of side stalks and minute leaflets, no longer than the long thorns; and a bunch of narrow, pale khaki pods tightly coiled like springs. Both kinds of thorn must show. No straight bean pods, no big leaflets, no yellow flowers, no swollen thorn bases.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-english-oak — English oak *(plant, PLT-013)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-english-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

The whole English oak at one side in its own country, and at the other a large sprig of it. What must be right: leaves nearly stalkless, bunched at the twig tip; 4 to 5 deep rounded lobes a side, smooth edge; two small ear-shaped lobes at the leaf base; acorns on a long bare stalk; broad crown, fissured grey-brown bark.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-beech — Beech *(plant, PLT-014)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-beech.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early autumn, with ripe nuts; do not add flowers. At one side a tall beech stands at the edge of a central European wood: a huge, domed crown just turning from green to gold, on a smooth, silver-grey trunk, with bare, leaf-strewn ground beneath. At the other side a large sprig: slim, slightly zigzag twig, six or seven alternate, glossy, oval leaves with wavy edges and about seven pairs of straight side veins, and two long, slim, pointed, red-brown buds. Two woody, bristly cases, one closed, one split into four lobes to show two shiny, three-sided brown nuts. No saw-toothed edges, no acorns, no rough bark, no chestnut burs.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-ash — Ash *(plant, PLT-015)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-ash.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer, with fruit; do not add flowers. At one side a tall ash stands in a green European meadow: an open, airy, domed crown with rising branches, on a straight, pale grey trunk with shallow ridges. At the other side a large sprig: smooth, grey twig with two leaves exactly opposite each other, each with eleven oval, pointed, finely toothed leaflets, five pairs without stalks one at the tip, and a fat, jet-black bud at the twig's end. A thick bunch of hanging green keys, 3 to 4 cm long, each one seed with one flat, narrow wing. Leaves opposite, never alternate; no berries, no paired maple wings.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-sweet-chestnut — Sweet chestnut *(plant, PLT-016)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-sweet-chestnut.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with nuts; do not add catkins. At one side an old sweet chestnut stands in the Italian mountains: a broad crown, green turning yellow, on a massive trunk whose deep cracks spiral round it like twisted rope. At the other side a large sprig: five or six alternate, long, narrow, glossy, single leaves, each with about twenty pairs of straight side veins ending in sharp teeth. Two round husks packed with fine, sharp, green spines, one split open to show three shiny red-brown nuts, flat-sided with a pointed, tufted tip. No hand-shaped leaves with fingers and no smooth, round conkers in thinly spiked cases: that is horse chestnut.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-silver-birch — Silver birch *(plant, PLT-017)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-silver-birch.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer, with ripe seed catkins and next year's closed catkins together. At one side a silver birch stands on open northern heath: a slim, light crown with fine twigs hanging at the ends, on a white, papery trunk with dark cross lines, black and cracked at the foot. At the other side a large sprig: thin, dark, hanging twig with small pale warts, seven or eight alternate, triangular leaves with long points and double teeth, on slender stalks. Two short, fat, hanging, brownish seed catkins, one shedding tiny two-winged seeds, and two slim, closed, greenish catkins at the tip. No downy twigs, no round leaves, no woody cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-scots-pine — Scots pine *(plant, PLT-018)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-scots-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

The whole Scots pine at one side in its own country, and at the other a large sprig of it. What must be right: needles in twisted pairs, 3 to 8 cm, dull grey-green; upper trunk thin, flaky and orange; lower bark thick, plated, grey-brown; small cones, young green and older grey-brown together; open, irregular, flat-tiered crown.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-alder — Alder *(plant, PLT-019)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-alder.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer, when green cones, old brown cones and next year's closed catkins are on the twig together. At one side an alder stands on a European riverbank with its roots at the waterline: a narrow, dark green crown on dark, cracked bark. At the other side a large sprig: brown twig with short-stalked purple-grey buds, six alternate, shiny, dark green, nearly round leaves, each blunt or notched at the tip, with toothed edges. A cluster of four small, egg-shaped green cones on a branched stalk, two old, open, dark brown woody ones, and three slim, closed, hanging catkins. No pointed leaf tips; cones no bigger than a grape.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-white-willow — White willow *(plant, PLT-020)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-white-willow.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Spring, with catkins and young leaves; do not add fruit. At one side a tall white willow stands by a European river: a silvery grey-green, slightly leaning crown, rising branches with drooping tips, and a trunk with deep criss-cross ridges. At the other side a large sprig: slender, bendy, brown twig, eight or nine alternate, very narrow leaves, pointed at both ends and finely toothed, grey-green and silky above, some turned to show silvery white undersides. Three slim, upright, yellow male catkins, about 4 cm long, each on its own short leafy shoot. Not a weeping willow with branches to the ground; no round, furry pussy-willow buds, no opposite leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-norway-spruce — Norway spruce *(plant, PLT-021)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-norway-spruce.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with ripe cones. At one side a tall Norway spruce stands in a snowy Scandinavian forest clearing: a narrow, dark green, pointed cone shape, lower branches drooping, long brown cones hanging near the top. At the other side a large branch: orange-brown, hairless twig, single, stiff, dark green, four-sided needles, 1 to 2.5 cm long, each on its own tiny woody peg and pointing forward, with some bare pegs showing. Two long, hanging, light brown cones, 12 to 15 cm, slim cylinders of thin, overlapping, diamond-shaped scales with ragged tips. Cones hang down, never stand up as on a fir; needles never in bundles, no white bands underneath.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-siberian-larch — Siberian larch *(plant, PLT-022)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-siberian-larch.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early autumn, with ripe cones, needles half green and half gold. At one side a tall Siberian larch stands on an open hillside in the Siberian forest: a straight trunk with thick, cracked, red-brown bark and a narrow, open crown turning bright gold. At the other side a large branch: straw-coloured twig with short knobbly spurs, each spur carrying a soft tuft of about thirty slender needles, 2 to 5 cm long, light green to gold. Three small, egg-shaped, brown cones, 3 cm, stand upright on the twig, their rounded, slightly downy scales curved inward; one older cone is grey. No hanging cones, no stiff needles in twos or fives.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-sugar-maple — Sugar maple *(plant, PLT-023)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-sugar-maple.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with ripe keys and no flowers, which come only in spring. At one side stands a whole sugar maple with a tall straight grey-brown trunk and a dense rounded crown of gold, orange and red, in a hilly woodland. In the foreground at the other side, a large twig carries four long-stalked leaves in two opposite pairs. Each leaf has 5 pointed lobes, smooth edges and rounded U-shaped notches, orange above and paler below. Three pairs of keys hang from thin stalks, brown wings bent in a U. Do not draw saw-toothed edges, which belong to red maple, or leaves set singly.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-white-oak — White oak *(plant, PLT-024)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-white-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early autumn, with ripe acorns and no flowers, which come in spring. At one side a broad old white oak stands in a grassy clearing, its stout trunk pale ash grey with loose scaly plates, its heavy limbs spreading wide. In the foreground at the other side, a large twig carries five leaves set singly, close together near the tip. Each leaf has 7 to 9 deep rounded lobes like fingers, blue-green above and whitish below. Two light brown oblong acorns sit on very short stalks, each with a shallow bowl-shaped warty cap over the top quarter. Do not draw pointed or bristle-tipped lobes, which belong to red oak.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-eastern-white-pine — Eastern white pine *(plant, PLT-025)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-eastern-white-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side a very tall white pine rises on a straight dark trunk above a lower forest beside a lake, its flat layers of feathery blue-green branches curving up at the ends. In the foreground at the other side, a large branch tip carries soft slender needles in bundles of five, never pairs or threes, each needle about 10 cm long with a fine white line. Two slim brown cones, 15 cm long and slightly curved, hang from long stalks, with thin rounded scales and white drops of resin. One smaller green cone hangs beside them. Do not draw short fat cones or prickles on the scales.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-douglas-fir — Douglas fir *(plant, PLT-026)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-douglas-fir.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side a giant Douglas fir stands in a misty, ferny rainforest valley, its thick dark brown trunk deeply cracked and bare for half its height, the crown narrow with drooping lower branches. In the foreground at the other side, a large twig carries flat yellow-green needles set singly all round it, each about 2.5 cm long, and a slender, sharply pointed red-brown bud at the tip. Two light brown egg-shaped cones hang down. From under each rounded scale sticks a thin papery bract with three points, the middle one longest. Do not draw cones standing upright or needles in bundles.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-live-oak — Southern live oak *(plant, PLT-027)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-live-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn, with acorns and no flowers, which come in spring. At one side an old live oak stands on a sandy coast, far wider than it is tall, with a short thick dark trunk and huge curved limbs dipping toward the ground, hung with long grey beards of Spanish moss. In the foreground at the other side, a large twig carries seven stiff oval leaves set singly, with smooth edges, shiny dark green above and pale grey below. One long stalk holds three slender acorns, dark brown to black at the tip, in grey scaly cups. Do not draw lobed oak leaves or a tall narrow tree.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-bald-cypress — Bald cypress *(plant, PLT-028)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-bald-cypress.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side a tall bald cypress stands in dark, still swamp water, its red-brown stringy trunk swelling into a wide fluted base, with a dozen knobbly woody knees rising round it and a little grey moss on its branches. In the foreground at the other side, a large branch carries soft feathery twiglets, each with flat light green needles about 1.5 cm long in two neat rows, set singly and slightly staggered. Three round wrinkled cones the size of a large marble, purplish green, sit near the branch tip. Do not draw needles in exact opposite pairs, bundles of needles or long cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-black-spruce — Black spruce *(plant, PLT-029)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-black-spruce.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Summer. At one side several thin black spruces stand in a mossy northern bog, the nearest one tall, very narrow and a little crooked, with short drooping branches and a dense club-like tuft of cones and twigs at the top. In the foreground at the other side, a large hairy orange-brown twig carries short blunt blue-green needles, about 1 cm long, set singly all round it. Two dark purple young cones, egg-shaped and 2 cm long, hang beside three old grey-brown cones that are open and nearly round. Do not draw a wide Christmas tree, long hanging cones or needles in bundles.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-paper-birch — Paper birch *(plant, PLT-030)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-paper-birch.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side a clump of two paper birches stands by a northern lake among dark conifers, trunks bright white with thin dark sideways dashes, bark curling off in papery sheets that show pinkish orange beneath. In the foreground at the other side, a large red-brown twig carries five leaves set singly, each oval with a pointed tip, rounded base and double-toothed edge, dark green above and paler below. Two slim light brown seed catkins, 4 cm long, hang below the leaves, and three short stiff catkins stand at the twig tip. Do not draw triangular leaves with long tails or black diamond marks.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-big-leaf-mahogany — Mahogany *(plant, PLT-031)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-big-leaf-mahogany.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Dry season, with ripe pods and no flowers. At one side a tall mahogany stands above tropical forest, its straight dark flaky trunk buttressed at the base and topped by a dense rounded crown. In the foreground at the other side, a large twig carries three leaves, each with 4 pairs of glossy pointed leaflets, lopsided at the base and smooth-edged, with no single leaflet at the tip. Two grey-brown woody pods the size of a large pear stand upright on stout stalks. One is splitting from its base into 5 thick valves, showing packed flat brown seeds, each with one long wing. Do not draw hanging pods.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-kapok — Kapok *(plant, PLT-032)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-kapok.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Pod season, with the first new leaves and no flowers. At one side a giant kapok rises far above the rainforest on a smooth pale grey trunk, with thin wall-like buttresses taller than the undergrowth and a wide flat crown of level branches. In the foreground at the other side, a large grey-green branch with a few cone-shaped spines carries two hand-shaped leaves, each with 7 narrow pointed smooth-edged leaflets spreading from the top of one long stalk. Two brown pods, 15 cm long, hang down. One has split into 5 parts and spills silky cream-white fluff dotted with small dark seeds. Do not draw red flowers.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-brazil-nut — Brazil nut *(plant, PLT-033)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-brazil-nut.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a giant Brazil nut tree stands high above the Amazon rainforest, its dark, deeply cracked trunk straight, bare and without buttresses, under a wide crown. In the foreground at the other side, a thick twig carries four long leathery leaves set singly, each about 25 cm long with a wavy edge, and an upright spike of flowers with 6 pale cream petals and a fat yellow hood curled over the centre. Beside it hangs one round brown woody pod the size of a large orange. Below lies a broken pod showing three-sided rough brown nuts packed in a ring. Do not draw loose nuts on the branch.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-baobab — Baobab *(plant, PLT-034)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-baobab.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Start of the rains, with flowers and new leaves and no ripe fruit. At one side a huge baobab stands on dry golden grassland, its smooth grey-brown trunk as wide as a hut, folded like skin, with short thick branches and a thin green crown. In the foreground at the other side, a stout grey twig carries three hand-shaped leaves, each with 5 to 7 smooth oval leaflets from one point. One large white flower hangs upside down on a long green stalk, with 5 broad crumpled petals curled back and a round brush of many white stamens below. Do not draw a slim trunk or upright flowers.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-african-mahogany — African mahogany *(plant, PLT-035)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-african-mahogany.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Fruit season, with ripe pods and no flowers. At one side a very tall African mahogany rises through West African rainforest, its straight trunk covered in coarse red-brown bark, with blunt buttresses and a rounded crown. In the foreground at the other side, a large twig ends in three leaves close together, each with 5 pairs of glossy oblong leaflets drawn out to long narrow tips, and none at the end. Three round grey-brown woody pods, 6 cm across, stand upright. One is open in 5 thick valves, showing flat round seeds edged with a thin wing. Do not draw long club-shaped pods or one-winged seeds.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-oil-palm — Oil palm *(plant, PLT-036)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-oil-palm.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a single oil palm stands at the edge of West African rainforest, its thick trunk wrapped in a spiral of rough old leaf stumps with small ferns in them, under a full crown of arching, ragged green leaves. In the foreground at the other side, the cut-off base of the crown fills the space: spiny-edged leaf stalks, and wedged between them one large tight bunch of plum-sized oval fruits, orange-red with nearly black tips, among sharp spines. One fruit is cut to show bright orange flesh round a dark nut. A cream finger-like male flower cluster stands beside it. Do not draw coconuts or a smooth trunk.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-teak — Teak *(plant, PLT-037)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-teak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Rainy season, with the last flowers and first fruits. At one side a tall teak stands in an Indian monsoon forest, its straight grey-brown trunk shallowly cracked, its open crown of huge drooping leaves topped with pale flower sprays. In the foreground at the other side, a square hairy twig carries two opposite pairs of very large broad oval leaves, dull green above and pale and hairy below, with strong veins. Above them a wide branching spray holds many tiny white flowers with 6 petals and, on its lower branches, a dozen pale green papery husks puffed up like little lanterns. Do not draw leaves set singly or large flowers.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-sal — Sal *(plant, PLT-038)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-sal.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early summer, with winged fruits and no flowers. At one side a tall sal stands among others of its kind in an Indian plains forest, its straight dark brown trunk deeply cracked, its crown shiny green. In the foreground at the other side, a large twig carries five shiny broad oval leaves set singly, with heart-shaped bases, smooth edges and long tips. A drooping cluster holds six fruits, each a small nut with 5 narrow papery wings, 3 long and 2 short, pale green flushed with pink. Do not draw big pink flowers on the trunk, which belong to the cannonball tree.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-banyan — Banyan *(plant, PLT-039)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-banyan.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side one enormous banyan spreads over a grassy Indian plain, its low wide crown held up by a thick grey main trunk and a dozen pillar-like root trunks, with thin brown roots hanging free. In the foreground at the other side, a stout twig carries five thick leathery leaves set singly, each a glossy broad oval with a blunt tip, smooth edge and pale veins. Where the leaf stalks join the twig sit three pairs of round orange-red figs, each 2 cm wide, with no stalks. Do not draw flowers, because they are hidden inside the figs, or leaves with long thin tips.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-coconut-palm — Coconut palm *(plant, PLT-040)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-coconut-palm.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a tall coconut palm leans over a white tropical beach, its slender grey trunk ringed with leaf scars, under a loose crown of long feathery green leaves. In the foreground at the other side, a large piece of the crown shows two leaf bases, a branched cream-yellow flower spray coming out of a brown boat-shaped sheath, and a bunch of five smooth oval green coconuts. Below lies one brown fruit cut in half, showing stringy husk, thin hard shell, white flesh and a hollow with clear water. Do not draw spines, a shaggy trunk or bare round brown nuts hanging on the palm.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-bamboo — Bamboo *(plant, PLT-041)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-bamboo.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a dense clump of tall bamboo stands in dry Indian forest, dozens of canes rising close together from one base and arching outward at the top, some green, some yellowing. In the foreground at the other side, two thick canes, one pale blue-green with a white bloom and one dull yellow-green, show slightly swollen joints about 35 cm apart. At a joint, a bunch of thin branches, one thicker than the rest, carries many narrow pointed leaves. A cut cane shows very thick pale walls and a tiny hollow. A pointed new shoot stands beside them in straw-brown sheaths. Do not draw flowers or widely spaced canes.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-river-red-gum — River red gum *(plant, PLT-042)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-river-red-gum.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

The whole river red gum at one side in its own country, and at the other a large sprig of it. What must be right: smooth bark shedding white and grey, rough at the base; hanging, lance-shaped, stalked, dull green leaves; buds in bunches of 7, each with a beaked cap; white to cream flowers with no petals; small gumnuts with 4 pointed teeth sticking out.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-mountain-ash — Mountain ash *(plant, PLT-043)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-mountain-ash.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side an immensely tall mountain ash rises from a gully of green tree ferns in south-eastern Australia, its straight trunk rough and grey-brown at the foot, then smooth and cream, with long ribbons of bark hanging below a small open crown. In the foreground at the other side, a large twig carries six hanging sickle-shaped leaves set singly, glossy green on both sides, lopsided at the base. Where a leaf joins the twig, two clusters sit side by side, each with about 11 small white brush-like flowers without petals. Further down are small brown cup-shaped fruits. Do not draw feathery leaves or red berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-golden-wattle — Golden wattle *(plant, PLT-044)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-golden-wattle.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late winter, in full flower, with no pods. At one side a small open golden wattle, about 6 m tall with a thin dark brown trunk, glows with yellow blossom in dry eucalyptus woodland in southern Australia. In the foreground at the other side, a large drooping twig carries six flat leathery sickle-shaped leaf blades set singly, shiny dark green, about 12 cm long, smooth-edged with one main vein. From where they join the twig spring branching sprays of round fluffy golden balls, each made of many tiny flowers, about 15 balls to a spray. Do not draw feathery divided leaves, thorns or flowers with visible petals.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-she-oak — She-oak *(plant, PLT-045)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-she-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall, open, feathery tree with a straight grey-brown trunk and long drooping grey-green twigs, standing on pale beach sand above a blue tropical sea at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig: thin round jointed twigs like green string, each joint ringed by seven or eight tiny pale teeth; two slim brown male spikes at the tips; three small round dark red female tufts on short side stalks; two woody oval cones about 2 cm long with rows of open beaks. Do not draw flat leaves, pine needles in bundles, pine cone scales or acorns.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-kauri — Kauri *(plant, PLT-046)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-kauri.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A giant kauri with a massive, smooth, blue-grey column of trunk, no branches until high up, then a broad crown of thick rising limbs, standing above smaller trees and tree ferns in a northern New Zealand forest at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig: thick flat leathery green leaves about 3 cm long, blunt, stalkless, set alternately and almost in pairs; one round female cone 7 cm across, green flushed brownish red, with close smooth scales; two stout finger-shaped male cones. A flake of bark shows rust brown. Do not draw needles, spiny leaves or long hanging cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-southern-beech — Southern beech *(plant, PLT-047)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-southern-beech.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall evergreen myrtle beech with a rough, dark, mossy trunk and layered fans of very small dark leaves, standing among ferns in misty Tasmanian rainforest at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up twig: alternate, stiff, triangular leaves only 1 to 2 cm long with coarse blunt teeth, dark glossy green, and golden-bronze and pink new leaves at the tips; three small rusty bell-shaped male flowers hanging singly on short stalks; two tiny woody four-part cups with curved-back scales, showing small brown winged nuts. Do not draw the big, thin, veined leaves or the bristly husks of European beech.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-snow-gum — Snow gum *(plant, PLT-048)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-snow-gum.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A low, twisted snow gum with several leaning stems, smooth cream-white bark streaked grey, yellow and pink, and a wind-bent crown, standing on a rocky Australian alpine slope with old snow patches and tussock grass at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig: alternate, thick, glossy green, slightly curved lance-shaped leaves about 12 cm long with veins running nearly side by side from stalk to tip; a cluster of eleven small club-shaped buds; a cluster of fluffy white flowers made only of stamens; a cluster of small woody cup-shaped fruits. Do not draw petals, feather-veined leaves or rough bark.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-monkey-puzzle — Monkey puzzle *(plant, PLT-049)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-monkey-puzzle.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An old monkey puzzle with a tall trunk of cracked grey plates and a flat umbrella crown of rope-like spiky branches, standing on a rocky Andean slope below a snow-capped volcano at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up branch end completely covered in stiff, dark green, triangular, sharp leaves 3 cm long, overlapping like armour; at its tip one green-brown spiky cone 18 cm across; beside it a separate branch end from a male tree with one brown oblong cone 10 cm long; four slim brown seeds 4 cm long lie below. Do not draw needles or bare twigs.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-parana-pine — Paraná pine *(plant, PLT-050)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-parana-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall Paraná pine with a long bare trunk and a flat candelabra crown, its branches curving up to leafy tufts, standing in highland grassland in southern Brazil at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up branch end: flat, dark green, sharp, lance-shaped leaves 5 cm long and 6 mm wide, with gaps between them; one round brown cone 18 cm across with short spiky scale tips; beside it a separate male branch end with one slim brown cone 14 cm long; five wedge-shaped brown seeds 5 cm long. Do not draw bundled pine needles or armour-like monkey puzzle scales.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-polylepis — Queñua *(plant, PLT-051)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-polylepis.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A small, twisted queñua tree with leaning trunks wrapped in papery, peeling red-brown bark, standing on a mossy boulder slope in the high Andes with mist and snow peaks behind at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up twig with peeling red bark: leaves crowded at the tip, each made of exactly three narrow, round-toothed, blunt leaflets about 2 cm long, yellowish beneath; one hanging string of eight small petal-less flowers with green sepals and dark red anthers; one hanging string of small dry, brown, spiky fruits. Do not draw petals, roses or white birch bark.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-yellowwood — Yellowwood *(plant, PLT-052)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-yellowwood.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall evergreen yellowwood with a straight grey trunk, bark peeling in long narrow strips and a dense crown, standing in a southern Cape forest beneath blue mountains at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig from a female tree: glossy, narrow, strap-shaped leaves about 7 cm long with one central vein, set in spirals, and a tuft of bronze-green new leaves at the tip; three round grey-blue seeds, each on a swollen purple cushion on a short stalk; beside it a small separate male sprig with three slim catkin-like cones. Do not draw petals, woody cones or needles.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-african-juniper — African pencil cedar *(plant, PLT-053)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-african-juniper.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A very tall African pencil cedar with a straight, tapering trunk, thin red-brown bark peeling in papery strips, and an open crown of fine blue-green foliage, standing on a rocky East African highland ridge at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up spray: thin cord-like twigs covered in tiny pressed grey-green scale leaves; one young side shoot with sharp 1 cm needles in rings of three; six round waxy blue-black berry-like cones 6 mm across, one still reddish brown; a separate twig with tiny yellowish male cones at its tips. Do not draw long needles or woody pine cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-deodar — Deodar cedar *(plant, PLT-054)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-deodar.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall, pointed deodar with level tiers of blue-green branches drooping at their tips and a nodding top shoot, standing on a steep Himalayan slope below snow peaks at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up autumn branch: short knobbly side shoots each bearing a round tuft of about thirty sharp blue-green needles 4 cm long; two upright, barrel-shaped cones 9 cm long standing on top of the branch, one bluish green and one red-brown; three slim male cones 4 cm long with yellow pollen. Do not draw hanging cones, or needles in bundles of two, three or five.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-tamarisk — Tamarisk *(plant, PLT-055)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-tamarisk.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A broad, much-branched evergreen tamarisk with a stout grey-brown trunk and drooping, wispy grey-green twigs, standing on a low sand dune beside a dry riverbed with pale desert hills at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up spray: thin, jointed-looking, thread-like twigs with tiny clasping scales and white specks of salt; four slender spikes 4 cm long packed with tiny pale pink-white flowers, each with five petals and five stamens; one older spike with small three-sided capsules opening to show tufts of white hairs. Do not draw flat leaves, needles, cones or large pink plumes.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-tree-fern — Tree fern *(plant, PLT-056)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-tree-fern.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A silver fern with one slim brown trunk studded with peg-like old stalk stumps and a single crown of arching, lacy fronds, standing in damp New Zealand forest at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up of two frond tips crossing: one bright green side up, divided three times into tiny toothed leaflets; the other turned over to show a chalky silver-white underside dotted with small round brown spore cases, on a silvery scaly stalk; and one tight coiled young frond in brown scales. Do not draw flowers, fruit, a branched trunk, palm leaves or a skirt of dead fronds.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-boab — Boab *(plant, PLT-057)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-boab.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A boab with a hugely swollen, smooth grey, bottle-shaped trunk and short stout branches in light wet-season leaf, standing on red Kimberley ground among golden grass at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up wet-season sprig: two hand-shaped leaves, each with seven smooth-edged leaflets joined at one point; one upright creamy-white flower 10 cm long with five narrow curling petals and a brush of long white stamens; one oval brown velvety pod 15 cm long on a stalk, and a broken pod showing white powdery pith and dark seeds. Do not draw hanging round flowers or a slim trunk.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-paperbark — Broad-leaved paperbark *(plant, PLT-058)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-paperbark.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A broad-leaved paperbark with a pale trunk wrapped in thick, ragged, peeling papery layers of white, cream and grey, and a narrow grey-green crown, standing at the edge of a still coastal Australian swamp at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig: alternate, stiff, lance-shaped leaves 8 cm long, each with five clear veins running lengthwise; one fluffy creamy-white bottlebrush spike 4 cm long at the tip, with new leaves growing beyond it; below it on the same twig a tight sleeve of tiny grey woody capsules. Do not draw red flowers, opposite leaves or black-marked birch bark.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-pandanus — Screw pine *(plant, PLT-059)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-pandanus.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A pandanus tree with a forked pale trunk propped on slanting stilt roots and tufts of long drooping strap leaves, standing on a white coral beach beside a blue lagoon at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up branch end from a female tree: long folded green leaves with small sharp teeth on their edges, set in a clear spiral, around one big hanging round fruit made of about fifty wedge-shaped keys, orange and green; beside it a separate male cluster with creamy white leafy bracts. Do not draw a pineapple with a leafy top, coconuts or feather leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-ponderosa-pine — Ponderosa pine *(plant, PLT-060)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-ponderosa-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall ponderosa pine with a straight trunk of flat orange-brown bark plates, and an open crown of tufted needles, standing in a sunny, grassy, open western American wood at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up spring branch end: long yellow-green needles 18 cm long in bundles of exactly three; one oval brown woody cone 11 cm long, each scale tipped with a tiny outward-pointing prickle; a cluster of small reddish-purple pollen cones at the base of the new shoot. Do not draw needles in pairs or fives, or long smooth hanging cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-longleaf-pine — Longleaf pine *(plant, PLT-061)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-longleaf-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall, straight longleaf pine with orange-brown flaky bark and an open crown of big needle pompoms, standing on sandy ground among golden wiregrass, with a grass-like tuft of a young pine near its foot, at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up early spring branch end: bright green drooping needles 28 cm long in bundles of exactly three; one fat silvery-white bud; a cluster of slim purple male cones; one very large brown woody cone 20 cm long with a small prickle on each scale. Do not draw short needles, bundles of two or five, or small round cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-saguaro — Saguaro *(plant, PLT-062)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-saguaro.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall saguaro with one thick, pleated, grey-green column and four heavy arms curving upward, standing on a stony Sonoran Desert slope with low scrub at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up of one early June arm tip: deep pleats with rows of clustered, sharp, grey spines; three waxy white flowers 10 cm long with rounded petals and a thick ring of yellow stamens; two oval green unopened fruits; one ripe fruit split open into red lobes like petals, showing ruby flesh packed with tiny black seeds. Do not draw leaves, pink flowers or flat cactus pads.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-quebracho — Red quebracho *(plant, PLT-063)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-quebracho.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tall red quebracho with a straight brownish-grey trunk and a crown shaped like an upside-down cone, standing among palms and tall grass in the humid Chaco of Argentina at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig from a female tree: alternate, single, narrow, glossy, leathery leaves with smooth edges; a short spine at a twig joint; one loose bunch of tiny greenish-yellow five-petalled flowers; one bunch of woody fruits, each with a single oblong wing, bright red with two turned brown. Do not draw feather-like leaves made of many leaflets, or paired maple wings.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-ombu — Ombú *(plant, PLT-064)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-ombu.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A lone ombú with a hugely swollen base like a mound of smooth grey roots, several short thick trunks and a wide umbrella-shaped evergreen crown, standing on flat, grassy pampas under a big sky at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up sprig from a female tree: alternate, smooth, oval, pointed green leaves 12 cm long on long pinkish stalks with a pinkish midrib; one drooping spike 12 cm long of small creamy white flowers; one hanging string of round, squashed, ribbed berries, some yellow and some black. Do not draw toothed leaves, upright flower spikes or a thin trunk.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-chilean-palm — Chilean wine palm *(plant, PLT-065)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-chilean-palm.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A Chilean wine palm with a massive smooth grey trunk, bulging in the middle and narrowing under a dense crown of feather leaves, standing on a dry scrubby hillside in central Chile at one side of a 3:2 landscape page. Large in the foreground at the other side, a close-up: part of one feather leaf with stiff, narrow, blue-green leaflets on a spineless stalk; a branched cluster of small reddish-brown flowers beside its large, woody, boat-shaped cover; a hanging bunch of egg-shaped orange-yellow fruits 4 cm long; one split fruit showing a round brown seed like a tiny coconut. Do not draw fan leaves, a slim trunk or big coconuts.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-alerce — Alerce *(plant, PLT-066)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-alerce.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a towering alerce stands in misty, mossy rainforest of southern Chile, a straight massive trunk with red-brown, deeply furrowed, stringy bark, bare low down, and a narrow rough pyramid crown of drooping dark green branchlets. At the other side a large close-up sprig: thin hanging shoots clothed in tiny blunt scale leaves set in rings of three and spreading slightly from the stem, some turned to show two white bands beneath, and several round woody cones 6 to 8 mm wide with nine scales, green and brown. Do not draw long needles, flat fern-like cypress fans, opposite leaf pairs or large cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-hagenia — East African rosewood *(plant, PLT-067)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-hagenia.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a gnarled, umbrella-crowned hagenia about 20 m tall stands in misty high mountain woodland on Mount Kenya, trunk with pale red-brown flaking bark, limbs hung with grey-green lichen. At the other side a large close-up branch end: thick hairy twig, alternate feather leaves of about 13 to 17 narrow toothed leaflets with one at the tip, leafy wings sheathing the stalk bases, and one female flower cluster hanging down, long, loose, many-branched, dusty pink-red, made of hundreds of tiny papery four- or five-lobed flowers. The tiny dry fruits stay hidden inside. Do not draw roses, large petals, berries, pods or upright flower spikes.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-chir-pine — Chir pine *(plant, PLT-068)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-chir-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a tall chir pine, straight red-brown trunk in thick bark plates with deep dark cracks, bare for its lower half, open rounded crown of drooping tassels, on a dry grassy Himalayan foothill with more pines beyond. At the other side a large close-up branch end: a brush of very long, slender, yellowish-green needles, each bundle holding exactly three needles in a brown papery sheath, drooping, longer than the cone, and one heavy egg-shaped woody cone with thick, blunt-pointed brown scales. Show the bundles of three clearly. Do not draw needles in twos or fives, blue-green needles, or a long thin hanging cone.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-camphor-laurel — Camphor laurel *(plant, PLT-069)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-camphor-laurel.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a mighty old camphor laurel, evergreen, about 25 m tall, short thick trunk with rough grey-brown furrowed bark and a very broad rounded crown, on a green hillside in southern Japan. At the other side a large close-up sprig in autumn fruit: alternate glossy oval leaves with drawn-out points and smooth wavy edges, three pale main veins rising from just above each base, one leaf turned to show the dull paler underside, and loose stalked clusters of round shiny black berries, pea-sized, each sitting on a small green cup, a few still green. Fruit season, no flowers. Never draw toothed or opposite leaves or red berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-himalayan-oak — Banj oak *(plant, PLT-070)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-himalayan-oak.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a banj oak about 20 m tall, evergreen, rounded dark crown, grey bark flaking in large scales, on a steep green Himalayan hillside with misty ridges and far snow peaks. At the other side a large close-up twig in autumn fruit: alternate, narrow, pointed leathery leaves with sharp teeth along the upper edges, dark green on top, two of them turned to show the dense white felt underside with straight parallel side veins, and two pointed-oval acorns on very short stalks, each half held in a pale downy, scaly cup. Fruit season, no catkins. Never draw the round-lobed leaves of an English oak.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-blue-pine — Himalayan blue pine *(plant, PLT-071)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-blue-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a tall blue pine, straight grey trunk and regular tiers of branches with a soft, hanging blue-green outline, on a high Himalayan valley slope with snow peaks behind. At the other side a large close-up branch end: smooth pale bluish shoot, slender drooping needles 15 to 20 cm long in bundles of exactly five, green outside and blue-white inside, and two long, narrow, slightly curved cones 20 to 30 cm long hanging down on stalks, pale brown, thin smooth scales, beads of white resin, one younger cone bluish green. Never draw needles in pairs or threes, stiff needles, or short round prickly cones.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-himalayan-birch — Himalayan birch *(plant, PLT-072)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-himalayan-birch.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a Himalayan birch at the tree line, several leaning stems with shiny bark, creamy white to coppery pink-brown, peeling in broad level papery sheets and marked with dark level dashes, green rhododendron bushes below and snow peaks behind. At the other side a large close-up twig in summer, with a strip of peeling bark beside it: alternate oval pointed leaves 5 to 10 cm long with toothed edges and straight side veins, and one or two short, thick, green cylinder-shaped female catkins on short stalks ripening to brown. Do not draw triangular silver-birch leaves, black diamond marks on the bark, or drooping thread-like twigs.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-himalayan-fir — East Himalayan fir *(plant, PLT-073)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-himalayan-fir.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a tall dark fir, broad cone shape with level branches and rough dark grey bark, grey lichen trailing from the limbs, in a wet mountain forest just below the snows of Nepal, with rhododendrons beneath. At the other side a large close-up branch: red-brown grooved shoot, single flat needles 2 to 6 cm long with notched tips, dark glossy green above, some turned to show two broad white bands beneath, a V-shaped parting along the top, round sticky buds, and two barrel-shaped cones standing straight up on the branch, 14 to 20 cm tall, deep violet-purple with smooth scales. Never draw hanging cones or needles in bundles.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-lentisk — Mastic bush *(plant, PLT-074)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-lentisk.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

The whole mastic bush at one side in its own country, and at the other a large sprig of it. What must be right: evergreen, leathery, alternate leaves; leaflets in even pairs with no end leaflet, winged stalk; tiny flowers and berries in tight clusters where leaf meets twig; berries peppercorn-sized, red then black; low dense bush of dry Mediterranean slopes.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-myrtle — Myrtle *(plant, PLT-075)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-myrtle.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a dense, rounded, very leafy evergreen myrtle bush about 2.5 m tall, dotted with white flowers, on a dry rocky Greek hillside above a blue sea. At the other side a large close-up sprig in late summer: small glossy pointed-oval leaves in opposite pairs with smooth edges, white flowers standing singly on slim stalks from the leaf joints, each with exactly five rounded petals and a big brush of many white stamens tipped pale yellow, plus round buds and a few small young green berries wearing a five-pointed crown. Do not draw ripe blue-black berries beside open flowers, crinkled crape-myrtle petals, or alternate or toothed leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-rosemary — Rosemary *(plant, PLT-076)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-rosemary.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a bushy grey-green rosemary about 1 m tall, woody and twisted at the base, thick with pale blue flowers, on a sunny limestone sea cliff above the Mediterranean. At the other side a large close-up sprig in flower: a downy stem with narrow, stalkless, blunt leaves in opposite pairs dark green above, edges rolled under, some turned to show the white felt beneath, and clusters of two or three pale violet-blue two-lipped flowers, each with two long arching stamens and a dark purplish calyx. The seeds are hidden, so draw no berries. Do not draw conifer needles or lavender spikes.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-spanish-broom — Spanish broom *(plant, PLT-077)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-spanish-broom.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a Spanish broom about 2 m tall, a tall loose sheaf of smooth, upright, rush-like green stems, almost leafless, topped with yellow flowers, on a dry stony Mediterranean hillside. At the other side a large close-up of two stem tips: round, smooth, bare green stems with only one or two tiny narrow single leaves, a loose upright spike of large bright yellow pea flowers, each with a broad upright petal, two side wings and a pointed keel, and lower down a few flat, narrow green pods 5 to 10 cm long, one turning black. Do not draw spines, leaves in threes, or angled ridged stems.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-oleander — Oleander *(plant, PLT-078)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-oleander.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a many-stemmed evergreen oleander about 3 m tall, covered in pink flowers, among pale boulders in a dry stony Greek riverbed. At the other side a large close-up stem tip: long, narrow, pointed, leathery grey-green leaves in rings of exactly three with a strong pale midrib and smooth edges, a cluster of pink flowers at the tip, each a short funnel with five petals twisted like a pinwheel and a frilly fringe in the throat, slim pointed buds, and lower down one pair of long, thin, upright brown-green pods, one splitting to show tufted seeds. Never draw double flowers or berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-hazel — Hazel *(plant, PLT-079)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-hazel.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a coppiced hazel about 5 m tall, many straight grey-brown stems rising together from one low mossy stool, in an English woodland clearing. At the other side a large close-up twig in late summer: alternate, soft, roundish leaves with a short sudden point, heart-shaped base and double-toothed edge, a cluster of three pale brown-green round nuts, each held in its own short, ragged, leafy green husk with the nut showing, and two short, tight, green young catkins for next year. The long yellow catkins come only in late winter, so leave them out. Do not draw tube-shaped husks, spiny chestnut cases, or opposite leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-hawthorn — Hawthorn *(plant, PLT-080)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-hawthorn.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a dense, rounded hawthorn about 5 m tall, white with blossom, at the end of a long thorny hedge between green fields under a May sky. At the other side a large close-up twig in flower: brown twig with sharp straight thorns, small alternate leaves cut deeply into three to seven lobes with a few teeth at the tips, and flat-topped clusters of white flowers, each with exactly five round petals, many stamens with pink-red tips and one single green style in the centre. Flower season only: the red haws come in autumn, so draw none. Do not draw blackthorn's unlobed leaves, or two styles.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-holly — Holly *(plant, PLT-081)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-holly.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a holly tree about 6 m tall, dense dark green cone with smooth pale grey trunk, bright with red berries, in a bare snowy winter wood in northern England. At the other side a large close-up sprig in winter: thick glossy dark green leaves set alternately, wavy edges with strong sharp spines pointing up and down, one leaf from higher up with a smooth edge and only a tip spine, paler undersides, and tight clusters of round bright red berries on short stalks at the leaf joints. Winter fruit only: the small white four-petalled flowers come in early summer, so draw none. Do not draw opposite leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-gorse — Gorse *(plant, PLT-082)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-gorse.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a dense, rounded, dark green gorse bush about 1.5 m tall, blazing with yellow flowers, on a windy heath above the sea cliffs of Brittany. At the other side a large close-up branch in late spring: hairy green stem packed with stiff, straight, needle-sharp green spines that branch into smaller spines, bright yellow pea flowers each with an upright petal, two side wings and a keel, held in a pale yellow softly hairy two-part calyx, and a few short, plump, grey-brown, very hairy pods. There are no flat leaves at all. Do not draw broom's smooth green stems, three-part leaves or long flat pods.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-juniper — Juniper *(plant, PLT-083)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-juniper.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a juniper about 2 m tall, dense, blue-green, upright and bushy with a second one spreading low, among grey rocks and heather on a cool northern hillside. At the other side a large close-up sprig: stiff, sharp, spreading needles in rings of exactly three, each about 1 cm long with one broad white band along its upper side, and small round berry-like cones close to the stem, some hard and green, others ripe blue-black with a pale waxy bloom and a faint three-lined mark on the top. It has no petals or true flowers. Do not draw flat scale leaves, single flat needles, or red berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-bilberry — Bilberry *(plant, PLT-084)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-bilberry.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a wide low carpet of bilberry bushes, about knee high, covers the mossy floor of an open northern pine wood in late summer light. At the other side a large close-up sprig in fruit: bright green, sharply ridged, branching twigs, thin alternate oval light green leaves 1 to 3 cm long with tiny teeth, a few tinged red, and round, slightly flattened blue-black berries with a grey bloom and a flat round rim on top, each hanging singly from its own leaf joint, one split to show dark purple flesh. Fruit season only, no flowers. Never draw berries in bunches, pale flesh or thick leathery leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-dwarf-willow — Dwarf willow *(plant, PLT-085)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-dwarf-willow.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a flat green mat of dwarf willow, only a few centimetres high, spreads over gravel and moss between stones on open arctic tundra, with a melting snow patch beyond. At the other side a large close-up of a female plant: thin brown woody creeping stem, partly buried and rooting, short upright twigs each with just two or three small round glossy green leaves, notched at the tip, finely round-toothed, with clear net veins, and between them a small stubby upright catkin of a few smooth, cone-shaped seed cases turned dark red. Do not draw long narrow willow leaves, tall stems, hanging catkins or silky grey leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-heather — Heather *(plant, PLT-086)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-heather.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a low, bushy, wiry heather clump about half a metre tall in full bloom, with a Scottish moor rolling away purple behind it. At the other side a large close-up of flowering shoots: thin woody stems with side twigs closely packed with tiny scale-like green leaves in opposite pairs, forming four neat rows, and slender leafy spikes of many small pale purple-pink flowers set mostly along one side, each flower open and four-parted, with four papery coloured sepals longer than the petals inside. The seed cases stay hidden inside the old flowers. Do not draw bell heather's swollen urn-shaped bells or needle leaves in rings of three.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-saw-palmetto — Saw palmetto *(plant, PLT-087)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-saw-palmetto.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a clump of saw palmetto about 2 m tall under tall, open Florida pines, stiff green fans rising from a thick, brown, fibre-covered trunk that lies along the sandy ground. At the other side a large close-up: one round fan leaf split deeply into about 20 stiff pointed blades joined at the end of the stalk, the long stalk edged on both sides with small sharp curved teeth, and a branched hanging spray of olive-shaped fruits in green, yellow-orange and blue-black. Autumn fruit season only, no flowers. Do not draw a tall upright trunk, feather-shaped leaves, smooth stalks, or a rib running up into the fan.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-sumac — Staghorn sumac *(plant, PLT-088)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-sumac.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side a staghorn sumac about 5 m tall, a few leaning forked trunks and a flat open crown of long feather leaves turning scarlet and orange, at the edge of a North American wood. At the other side a large close-up branch end in early autumn: thick forked twig covered in brown velvet, long alternate feather leaves of about 15 to 25 narrow, pointed, saw-toothed leaflets, green flushed with red, paler beneath, and one upright, tight, cone-shaped cluster of tiny crimson hairy fruits. Autumn fruit only: the greenish flowers come in early summer. Do not draw smooth twigs, winged leaf stalks, smooth-edged leaflets, or loose hanging white berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-creosote-bush — Creosote bush *(plant, PLT-089)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-creosote-bush.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At one side an open, airy creosote bush about 2 m tall, many slender grey stems with dark rings fanning up from the ground, on a wide gravelly Mojave Desert plain with rain clouds over far mountains. At the other side a large close-up sprig: opposite leaves, each made of just two small, shiny, pointed olive-green leaflets joined at the base like a pair of wings, bright yellow flowers with exactly five separate narrow petals slightly twisted, and small round seed cases covered in white fuzz, with a few dark reddish crusts of lac on the stem. Do not draw spines, feather leaves or fleshy berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-lantana — Lantana *(plant, PLT-090)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-lantana.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands a sprawling, tangled evergreen shrub 2 m tall at the sunny edge of a Central American rainforest, dotted with small flower heads. Large in the right foreground, one sprig with a square green stem bearing tiny hooked prickles and three opposite pairs of oval, pointed, evenly toothed, wrinkled leaves. From the leaf joints rise long stalks: two domed heads of many small tubular flowers, yellow at the centre and pink at the rim, and one cluster of round berries, some green, some blue-black. Do not draw alternate leaves, a long flower spike or white elder-like plates.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-saltbush — Saltbush *(plant, PLT-091)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-saltbush.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands one rounded, dense, silver-grey bush 1.5 m high, on a flat red-brown plain of dry inland Australia with low grey shrubs far off. Large in the left foreground, a pale woody twig from a female plant: a dozen alternate leaves, oval to nearly round, 3 cm wide, mealy silver-grey on both sides with wavy, bluntly toothed edges. At its tip a branching leafless spray packed with tiny petal-less greenish flower clusters below and many flat, fan-shaped, corky grey fruit bracts in pairs. Do not draw coloured petals, berries or glossy green leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-banksia — Banksia *(plant, PLT-092)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-banksia.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands a gnarled, crooked small tree about 4 m high with thick, warty grey bark, on sandy heath near the coast of eastern Australia. Large in the right foreground, a stout twig with a crowded ruff of about ten stiff, oblong leaves, 15 cm long, glossy dark green above and pale green below, saw-toothed along both edges. From the ruff rises one upright, thick cylinder of hundreds of cream and silver-grey flowers. Lower on the twig sits an old grey woody cone with a dozen swollen, furry pods, two split open. Do not draw needle leaves, orange flowers or pine-cone scales.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-elephant-grass — Elephant grass *(plant, PLT-093)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-elephant-grass.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands a dense clump of cane-like grass over 3 m tall beside a slow river in wet East African savanna, its leaves arching. Large in the left foreground, the top of one jointed, bluish-green stem with four alternate strap leaves, each long, flat, 3 cm wide, with a strong pale midrib and finely rough edges. At the tip stands one stiff, upright, narrow cylinder 18 cm long, golden-brown tinged purple, bristling evenly all round like a bottle brush. Beside it a second, older, paler head shedding bristly spikelets. Do not draw feathery drooping plumes, maize cobs or bamboo leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-spinifex — Spinifex *(plant, PLT-094)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-spinifex.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left, a rounded, dense, spiky dome of blue-green grass 1 m across sits on bare red sand in northern Australia, with more domes scattered behind it and thin straw-coloured flower stems standing above it. Large in the right foreground, one tuft: about fifteen stiff leaves rolled into sharp-tipped needles, their bases shiny with amber resin, and one slender upright flower stem ending in an open, thin-branched spray of small, flat-sided spikelets, some green-purple in flower, some straw-coloured and ripe. Do not draw soft drooping leaves, feathery plumes, a cactus or round seaside spinifex heads.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-grevillea — Fern-leaved grevillea *(plant, PLT-095)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-grevillea.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands a slender, open-branched small tree 5 m high with silvery, ferny leaves and many orange flower brushes, in dry tropical woodland in northern Australia. Large in the left foreground, one twig with three alternate leaves, each 30 cm long and cut to the midrib into about twenty very narrow, straight lobes, green above and silver-silky below. At its tip a horizontal, one-sided brush 15 cm long: dozens of curled orange flowers, grey-silky outside, each with one long looped orange style, all on the upper side. Below hang three small, shaggy oval pods. Do not draw petals in a ring, or fern fronds with broad leaflets.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-mountain-plum-pine — Mountain plum pine *(plant, PLT-096)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-mountain-plum-pine.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left, a low, dense, dark green mat of a shrub spills over grey granite boulders beside a small clear stream above the treeline in the Australian Alps. Large in the right foreground, one much-branched twig from a female plant: crowded flat, narrow, blunt leaves about 1 cm long all round the stem, dark green above with two pale bands beneath, the newest tips lime green. Between the leaves sit four fruits, each a round, juicy, bright red stalk 6 mm wide with one hard, olive-green seed on its end. Do not draw woody cones, needle bundles, yew cups around the seed or black berries.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-snow-tussock — Snow tussock *(plant, PLT-097)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-snow-tussock.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands a big golden-tawny tussock about 1 m high, its narrow leaves arching out like a fountain over a skirt of dead straw-coloured leaves, on a rolling mountain slope in southern New Zealand with many more behind and snow on the far tops. Large in the left foreground, a cut tuft: about twelve long, tough, narrow leaves, U-shaped in section, dark brown at their sheathed bases, and one upright flower stem with an open, loosely branched spray of small, pointed, hairy spikelets, some green, some ripe straw gold. Do not draw dense silky white plumes like pampas grass or toetoe.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-sagebrush — Big sagebrush *(plant, PLT-098)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-sagebrush.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands a rounded, uneven, silver-grey bush 2 m high with a short, twisted trunk and bark peeling in long strips, on a wide high desert plain in the American West with many more fading into the distance. Large in the right foreground, one twig with stringy grey-brown bark and many small bunches of silvery, softly hairy, wedge-shaped leaves, each 3 cm long with exactly three blunt teeth at the tip. Above them rise several narrow upright sprays of tiny pale yellow flower heads, the lowest gone brown and in seed. Do not draw broad kitchen sage leaves, purple flowers or feathery leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-dwarf-birch — Dwarf birch *(plant, PLT-099)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-dwarf-birch.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right, a stiff, spreading shrub only knee-high grows among moss and low cushions on open Arctic tundra, its leaves dark green with the first ones turning red. Large in the left foreground, one thin, dark, downy twig with about ten alternate leaves, each almost perfectly round, 1.5 cm across, with large, even, blunt teeth like a scalloped coin, dark green above and paler below. Between the leaves stand four short, stubby, upright green-brown fruiting catkins, one shedding tiny winged seeds. Late summer: show fruiting catkins only, no hanging yellow spring catkins. Do not draw pointed leaves, white peeling bark or a tree.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-heliconia — Lobster claw *(plant, PLT-100)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-heliconia.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands a clump of tall green leafy stems about 3 m high with upright, paddle-shaped banana-like leaves, some torn by wind, at the edge of a wet South American rainforest. Large in the right foreground, part of one broad leaf and one flower chain hanging straight down on a red zigzag stalk: twelve waxy, boat-shaped bracts in two alternate rows, bright red with yellow tips and thin green edges. Small yellow-green tube flowers peep from the lower bracts; two small blue-purple berries sit in the oldest, top bract. Do not draw upright flower heads, bananas, or the orange and blue crest of a bird of paradise.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-pampas-grass — Pampas grass *(plant, PLT-101)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-pampas-grass.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands an enormous tussock on damp ground beside a stream on the flat Pampas of Argentina, its arching blue-green leaves making a fountain and a dozen stout, straight stems holding silver-white plumes 3 m high. Large in the left foreground, one stout stem top with a dense, feathery, upright, silky silver-white plume 60 cm long, made of hundreds of fine drooping side branches hung with tiny hairy spikelets, some ripe seeds drifting off. Beside it curve three long, narrow leaves folded in a V, with finely saw-toothed edges. Do not draw one-sided drooping plumes like toetoe, bulrush heads or broad reed leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-calafate — Calafate *(plant, PLT-102)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-calafate.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands a dense, spiny, many-stemmed shrub 2 m high with arching branches on a windy Patagonian grassland, snowy mountains far off. Large in the right foreground, one arching twig with six tufts of small, leathery, shiny green leaves, each leaf 2 cm long, smooth-edged, widest near its tip. Below every tuft sits one pale spine split into exactly three sharp prongs. From three tufts hang single golden-yellow, cup-shaped flowers on long thin stalks; from the others hang single round blue-black berries with a pale bloom and a tiny knob at the tip. Do not draw holly-like toothed leaves, red berries or long flower clusters.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-yareta — Yareta *(plant, PLT-103)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-yareta.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right, a huge, smooth, lumpy, bright yellow-green cushion like a mossy boulder, 50 cm high and 2 m wide, spreads over grey rocks on a bare, stony slope in the high Andes, with a snow-topped volcano far off. Large in the left foreground, a cut-away piece of the cushion's edge: a tight skin of about sixty tiny shiny green rosettes, each made of thick, three-angled leaves only a few millimetres long. A few rosettes hold one to five minute yellow-green flowers; others hold tiny round dry brownish fruits. Below the skin show brown dead leaves and woody stems. Do not draw moss, pink flowers, spines or grass.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-ichu — Ichu grass *(plant, PLT-104)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-ichu.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left, stiff, straw-gold tufts of grass about 80 cm high stand scattered over a wide, dry, treeless high plain in the Peruvian Andes, snow peaks far off. Large in the right foreground, one upright tuft: about thirty thread-thin, wiry, green and straw-coloured leaves, and three slender stems, each ending in a narrow, lance-shaped, silky, silver-white flower head 25 cm long that leans a little in the wind. Slim papery spikelets show along it, some ripe, each seed with a tuft of white hairs and one fine bent bristle. Do not draw broad leaves, a fat pampas plume, wheat ears or any bridge.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-protea — King protea *(plant, PLT-105)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-protea.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands a woody, many-stemmed shrub 1.5 m high with big round leaves and four pink flower heads, on a rocky slope of low Cape fynbos in South Africa. Large in the left foreground, one thick stem with six alternate, leathery, glossy dark green, nearly round leaves, each on a long, bare, reddish stalk. At its tip opens one huge bowl-shaped flower head 25 cm across: rings of stiff, pointed, silky pale pink bracts round a broad, white, woolly dome of slender flowers. Lower on a side stem, one old, dry, brown seed head. Do not draw narrow stalkless leaves, black feathery bract tips or an artichoke.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-spekboom — Spekboom *(plant, PLT-106)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-spekboom.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands a dense, rounded, bright green shrub 2.5 m high, its lowest branches lying along the ground, on a dry, stony, thicket-covered hillside in South Africa's Eastern Cape. Large in the right foreground, one glossy red-brown, fleshy twig with eight opposite pairs of small, thick, juicy, almost round leaves, 2 cm long, each pair turned at right angles to the next. At its tip a crowded cluster of tiny pale pink, five-petalled, star-shaped flowers, and below them a few small papery pink fruits, each with three wings. Do not draw big jade-plant leaves with red rims, spines or yellow flowers.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-sickle-bush — Sickle bush *(plant, PLT-107)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-sickle-bush.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands a tangled, thorny, many-stemmed shrub 4 m high with feathery leaves, in dry southern African savanna of yellow grass. Large in the left foreground, one grey-brown twig with two straight, single, woody thorns and three alternate, fern-like leaves, each twice divided into many pairs of tiny leaflets. From a leaf joint hang two fluffy spikes: the upper half a skirt of pink-lilac threads, the lower half a tight yellow catkin. Beside them one bunch of flat, narrow pods, curled and twisted together, green and dark brown. Do not put the yellow half above the pink, or draw round ball flowers or paired thorns.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-tree-heath — Tree heath *(plant, PLT-108)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-tree-heath.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the left stands an upright, bushy, evergreen small tree 5 m high in white blossom on a dry, rocky Mediterranean hillside in early spring, a knobbly, swollen reddish burl showing at its base. Large in the right foreground, one twig with whitish, hairy young shoots packed with rings of three tiny dark green needle leaves, only 5 mm long. Its end is a long, pointed spray of hundreds of tiny white bells, each with a white style poking out. On a side shoot a few faded, papery brown bells hold the seed capsules. Do not draw pink or purple flowers, pink buds or a low carpet of heather.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-giant-groundsel — Giant groundsel *(plant, PLT-109)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-giant-groundsel.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

At the right stands a tree-like plant 5 m high on a misty, rocky moorland slope of Kilimanjaro, its thick trunk forking like a candlestick into four arms, each ending in a big rosette of broad green leaves, all wrapped below in a shaggy brown coat of dead leaves. Large in the left foreground, the top of one arm: a tight rosette of about twenty large, long-oval, pale-ribbed leaves over hanging dead brown ones, and from its middle a tall, branched spike crowded with small yellow daisy heads, the lowest turned to white seed fluff. Do not draw a palm, a cactus, spiny agave leaves or one single big daisy.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-kans-grass — Kans grass *(plant, PLT-110)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-kans-grass.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Autumn after the monsoon. At one side, wide colonies of tall slim grass about 3 m high on a sandy river bank in the plains of India or Nepal, with silver-white plumes all leaning one way under a clearing blue sky. In the foreground at the other side, one large flowering stem: a narrow, upright, feathery silver-white plume of many fine side branches, tiny paired brown spikelets wrapped in long white silk, three small hanging anthers on a few open florets, and very narrow arching leaves with a pale midrib. Do not draw fat jointed sugarcane stems, a dense round pampas-grass clump, pink plumes or bulrush heads.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-rhododendron — Tree rhododendron *(plant, PLT-111)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-rhododendron.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early spring, in flower only: draw no fruit. At one side, a gnarled evergreen tree about 8 m tall with reddish-brown flaking bark and a rounded crown covered in red flower heads, on a steep Himalayan hillside of oaks with snow peaks behind. In the foreground at the other side, one large shoot: a ruff of about ten long, leathery, dark green, smooth-edged leaves, one turned over to show its silver-white underside, round a tight dome of 15 to 20 blood-red bell flowers. Each bell has 5 lobes, 10 stamens and dark spots inside. Do not draw a low garden bush, purple flowers, toothed leaves or loose clusters.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-dwarf-rhododendron — Dwarf rhododendron *(plant, PLT-112)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-dwarf-rhododendron.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early summer, in flower only: draw no fruit. At one side, a dense evergreen carpet of knee-high shrubs dotted with pale flowers among grey boulders on an open Himalayan slope above the last trees, snow peaks behind. In the foreground at the other side, one large twig, brown and scaly, with small oval leaves 3 cm long, smooth-edged, dark green above, one turned over to show its rust-brown scaly underside. At its tip, a tight little cluster of about six white flowers flushed pale pink, each a narrow tube opening flat into 5 wavy, papery lobes. Do not draw big bell flowers, long leaves, red petals or stamens sticking out.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-stinging-nettle — Stinging nettle *(plant, PLT-113)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-stinging-nettle.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Summer. At one side, a dense patch of upright, dark green, unbranched stems about 1 m tall beside a mossy field wall in a damp northern European meadow. In the foreground at the other side, one large stem top: square and green, with leaves in opposite pairs, each pair turned at right angles to the next, each leaf stalked, heart-shaped at the base, long-pointed, with coarse saw teeth. Fine, stiff, clear hairs stand on stem and leaves. Thin branched tassels of tiny green flowers and flat green seeds hang from the leaf joints. Do not draw white, yellow or purple hooded flowers (that is dead-nettle), alternate leaves or smooth edges.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-dock — Broad-leaved dock *(plant, PLT-114)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-dock.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side, a stout plant about 90 cm tall in a damp green pasture: a loose rosette of huge flat leaves and an upright, branched, reddish spike. In the foreground at the other side, one large bottom leaf, 25 cm long, broad, blunt-tipped and heart-shaped at the base with a gently wavy edge and red-tinged midrib, beside a length of ribbed stem with a papery brown sheath at the joint. On it, spaced rings of small green flowers above and rust-brown three-sided fruits below, their wings edged with a few long teeth. Do not draw tightly crisped leaf edges (curled dock), arrow-shaped leaves (sorrel) or petals.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-dandelion — Dandelion *(plant, PLT-115)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-dandelion.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Spring. At one side, a short meadow in Europe dotted with yellow heads and grey seed balls, one whole plant nearest: a flat rosette with several stems up to 30 cm. In the foreground opposite, one large plant: jagged leaves with backward-pointing lobes all rising from one point at the ground, and three smooth, hollow, leafless stems, each with a single head. One is a full yellow flower of strap-shaped florets only, with green outer bracts bent down; one is a closed bud; one is a round grey seed ball losing a few parachutes. Do not draw branched stems, stem leaves, hairy leaves or a daisy centre.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-creeping-thistle — Creeping thistle *(plant, PLT-116)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-creeping-thistle.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

High summer. At one side, a loose colony of slender upright plants about 1 m tall, branched at the top, in a rough European pasture. In the foreground opposite, one large stem top: a grooved green stem with no spiny wings, alternate, stalkless, wavy-lobed leaves edged with sharp spines, and a loose cluster of six or seven small heads about 2 cm wide. Some are pale lilac brushes of fine tubes over a smooth, egg-shaped cup of overlapping purplish bracts; one has gone to soft, off-white feathery down with brown seeds. Do not draw one big single head, a spiny winged stem, long spines under the flower or white-veined leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-milk-thistle — Milk thistle *(plant, PLT-117)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-milk-thistle.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late spring. At one side, a stout plant about 1.5 m tall with a wide rosette of white-marbled leaves in a dry fallow Mediterranean field, olive trees behind. In the foreground opposite, a large stem top: glossy green leaves clasping the stem, boldly netted with milk-white along the veins, edges wavy-lobed with yellow prickles. One single head 4 cm wide sits at the tip, a brush of red-purple tubes over a collar of big, stiff green bracts, each ending in a long outward-curving spine. Beside it, one ripe head shows white tufts and shiny mottled brown seeds. Do not draw plain green leaves, clustered small heads or a winged stem.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-corn-poppy — Corn poppy *(plant, PLT-118)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-corn-poppy.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early summer. At one side, a slim plant about 60 cm tall with several flowers at the edge of a golden wheat field. In the foreground opposite, large: open flower 7 cm wide with 4 thin, crumpled, overlapping scarlet petals, a black blotch at the base of each, and a ring of many blue-black stamens round a green rayed disc; one hairy green bud nodding on a bent stem; one smooth, hairless, rounded pod with a flat rayed cap; and deeply cut, hairy green leaves. Stem hairs stand straight out. Do not draw broad blue-grey clasping leaves (opium poppy), long narrow pods or orange petals.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-wild-oat — Wild oat *(plant, PLT-119)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-wild-oat.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

The whole wild oat at one side in its own country, and at the other a large sprig of it. What must be right: open, nodding, pyramid-shaped flower head; spikelets hanging singly, papery husks longer than the seeds; dark brown hairy seeds; one bent bristle a seed, twisted in its lower part; grass 30 to 150 cm tall.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-fireweed — Fireweed *(plant, PLT-120)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-fireweed.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side, a patch of tall unbranched pink-spiked plants about 1.5 m high among blackened tree trunks on burnt northern ground, hills behind. In the foreground opposite, one large stem top: a long tapering spike with drooping red buds at the tip, about eight open flowers in the middle and slim reddish pods below, the lowest split and spilling white silky seeds. Each flower has 4 rounded magenta-pink petals, 4 narrow dark sepals showing between them, 8 stamens and a white four-armed stigma. Leaves are alternate, long, narrow and smooth-edged. Do not draw opposite or toothed leaves, five petals, hairy stems, or bell flowers like foxglove.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-ragweed — Ragweed *(plant, PLT-121)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-ragweed.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Late summer. At one side, a bushy, soft green, much-branched plant about 1 m tall on bare broken soil beside a North American prairie field. In the foreground opposite, one large branch: a hairy green stem with ferny leaves cut two or three times into narrow lobes, the lower pair opposite, the upper ones alternate. At its tip stand several thin, upright spikes strung with small, nodding, yellow-green cups shedding yellow dust. In the leaf joints just below sit tiny green flowers and small brown fruits, each with one beak and a ring of short spines. Do not draw petals, bright yellow plumes (that is goldenrod) or white-backed leaves (mugwort).
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-pattersons-curse — Paterson's curse *(plant, PLT-122)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-pattersons-curse.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Spring. At one side, a bristly, branching plant about 60 cm tall in an Australian paddock washed purple with thousands more, gum trees on the skyline. In the foreground opposite, one large stem top, green and covered in stiff, pale, spreading hairs, with alternate, smooth-edged, hairy leaves clasping the stem. Its curled, one-sided sprays carry pink buds and open purple-blue flowers: each a curved, uneven trumpet 2.5 cm long with 5 short, rounded lobes and exactly two long stamens sticking well out. In the older hairy green cups sit small, rough, grey-brown nutlets. Do not draw lavender spikes, even star flowers, four or five long stamens, or smooth leaves.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-siam-weed — Siam weed *(plant, PLT-123)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-siam-weed.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Dry season. At one side, a tangle of arching stems about 2 m high, dotted with pale lilac, filling a sunny clearing at the edge of tropical forest. In the foreground opposite, one large branch tip: a round, hairy green stem with soft, roughly triangular leaves in opposite pairs, each with a few coarse teeth and three strong veins spreading from the base like a pitchfork. Above them, a flat-topped cluster of narrow, cylinder-shaped heads 1 cm long, pale lilac and fluffy with fine threads, a few gone to dark thin seeds with tufts of pale bristles. Do not draw daisy petals, alternate leaves, ferny leaves or blue pompom heads.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-camelthorn — Camelthorn *(plant, PLT-124)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-camelthorn.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Summer. At one side, a low, stiff, much-branched, grey-green thorny shrub about 80 cm high on a dry, cracked desert plain in Iran, bare hills behind. In the foreground opposite, one large twig: rigid and green, with one long, straight, yellow-tipped spine at each leaf joint and beside it one small, smooth-edged oval leaf. Along several spines sit small pea-shaped flowers 1 cm long, pinkish purple to maroon, and red-brown pods pinched between the seeds like a short string of beads. Do not draw feathery divided leaves (acacia), yellow flowers, tree height, cactus pads or thistle heads.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-blackjack — Blackjack *(plant, PLT-125)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-blackjack.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Rainy season. At one side, an upright, branching plant about 1 m tall by a red-earth field in Africa. In the foreground opposite, one large stem top: a four-angled green stem with leaves in opposite pairs, each split into 3 or 5 oval, saw-toothed leaflets, the end one largest. On long bare stalks stand one small head with a yellow button centre and five short, blunt white rays, one with no rays at all, and one ripe seed head: an open, spiky ball of thin black seeds, each tipped with 2 or 3 barbed prongs. Do not draw large daisies, yellow rays, alternate leaves or fluffy seed down.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-chickweed — Chickweed *(plant, PLT-126)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-chickweed.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Spring. At one side, a low, bright green, sprawling mat about 15 cm high with tiny white stars on dark soil. In the foreground opposite, one much enlarged stem: thin, weak and green, with a single line of fine white hairs down one side only, swapping sides at each joint. Leaves sit in opposite pairs, oval, pointed and smooth-edged, the lower ones stalked. At the tip are two star flowers, each with 5 white petals split so deeply that they look like 10, shorter than the 5 green sepals behind, and one hanging egg-shaped green capsule. Do not draw stems hairy all round, large petals, toothed leaves or red flowers.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-kangaroo-grass — Kangaroo grass *(plant, PLT-127)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-kangaroo-grass.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Summer. At one side, rust-red and blue-green tussocks about 1 m tall, their thin stems nodding, across an open grassy plain in south-eastern Australia with scattered gum trees. In the foreground opposite, one large nodding flower stem, thin and reddish: loose, drooping, fan-shaped bunches spaced along it, each a cluster of pointed, red-brown, leafy sheaths and flat spikelets, with a few long, thin, dark, twice-bent bristles sticking out. Small yellow anthers hang from some; one shiny dark brown seed has come loose with its bristle. Narrow folded leaves, blue-green to rust. Do not draw wheat ears, feathery plumes, a tight brush head or round oat drops.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```

## plant-paper-daisy — Golden everlasting *(plant, PLT-128)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/plant-paper-daisy.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

Early summer. At one side, an upright plant about 60 cm tall with a few golden heads, on a grassy Australian hillside. In the foreground opposite, one large stem: green, finely hairy, with alternate, narrow, smooth-edged leaves up to 10 cm long. At its tip, one open head 5 cm wide with many overlapping rows of stiff, glossy, pointed, golden-yellow papery bracts round a flat orange-yellow disc of tiny florets. Beside it, one closed bud wrapped in papery scales, and one old head with small brown seeds on golden bristles. Do not draw one row of soft flat petals, a dark sunflower centre, lobed leaves or pink heads.
Wash: the plant's own true colours, thin and muted, over warm oatmeal paper.

FRAMING. Landscape 3:2, whole page drawn edge to edge.
The whole plant's crown and every part of the sprig that names it inside the middle 92% of the page height; the full width survives the crop.
The ground and the background may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 92% of its height - everything that matters
must sit between 4% and 96% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 456 x 280, on the 2112 x 1408 page this deck is drawn at. It is not
a rule of thumb.)
```
