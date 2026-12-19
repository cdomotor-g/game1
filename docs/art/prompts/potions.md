# The potions — brews (potion-vigour … potion-wellspring)

Seventeen plates, one per potion card (`data/items.json`, class `potion`), in deck
order. A potion plate is **a still life on an alchemist's bench**: the vessel the
draught is kept in, large and central, and the few things it is brewed from lying
beside it. Nobody is in these. No hands, no alchemist, no drinker.

The draught is the one strong colour on the page, and it never glows. There are no
elemental colours or signs: mana is one kind, so the only arcane mark is the flat
violet on a mana crystal, where the potion is brewed with one.

Square page. How many pixels is not stated here: the marker under each heading carries the figure, derived from the card's safe area at the print scale `data/mint.json` declares, and a number typed into this file fails `node tools/build-prompts.mjs --check`.

## Shared preamble — paste ahead of every prompt below

```text
This is a PLATE: one whole drawn page of artwork, and nothing else. It
is NOT a card. The card frame, the title, the card code, the stat icons,
the rules text and the flavour text are all set by machine afterwards,
from the data, over a crop of this page. Draw the picture alone, edge to
edge - no panel, no banner, no border rule, no box, and no lettering of
any kind anywhere on the page.

Fine pen-and-ink drawing on aged paper, finished by hand with thin
watercolour washes: a plate from an illustrated alchemist's receipt
book. Drawn with a nib - a fine, springy, varied line, only a little
heavier round the outside of a form than within it, thinning and
breaking where the light catches an edge. Never a thick uniform outline.

All tone is hatching: short feathered strokes laid along the form and
crossed over one another in the darks, fine and dense enough to read as
continuous shadow at arm's length and still be separate strokes close
up. Nearly every surface carries some. Bare paper is kept for the
brightest highlights only.

Thin translucent watercolour is washed OVER the finished ink, so the
hatching reads through the colour everywhere: it tints the drawing, it
never fills it. The washes are uneven - a little darker where they pool
against an edge, stopping short of the line as often as they cross it.
Muted and desaturated throughout, warm ochre for bench timber and cork,
grey for glass, ivory for paper and linen, dusty sage green (#4C7A61) in
the bench shadows and the tying string. Paper is warm aged oatmeal,
never white. Ink is warm near-black, never pure black.

The mood is workaday and observed, never theatrical. This is a world of
trade, weather and repair: ordinary daylight, ordinary ground, and
nothing staged to look frightening or heroic. A dangerous animal is
drawn the way a naturalist draws one - at a wary distance, doing what it
ordinarily does - rather than the way a poster sells a fight.

A close still-life object study on an alchemist's scrubbed workbench,
seen slightly from above: the potion's vessel large and central - glass,
stoneware, pewter or leather, corked, waxed or tied - with the few
ingredients it is brewed from lying beside it, at the scale of a
receipt-book plate: grain in the bench, wax on the cork, strands in the
string. The draught inside the vessel is the one strongest colour on the
page, still a thin wash the hatching shows through. The bench and the
workshop may run on toward the margins. Where a mana crystal lies on the
bench it alone carries a flat violet spot colour (#6B4C7D), laid a hair
out of register past its own ink line.

Strictly no gradients, no glow, no drop shadows, no soft airbrushed
shading, no lens effects. No text, no letters, no label text, no border
rule.
```

## Negative prompt — for all seventeen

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
matte, mount, glowing liquid, luminous potion, bubbles, steam, smoke,
magic particles, runes, label text, elemental symbol, fire sign, water
sign, earth sign, air sign, hands, figure, people, live animal, flames,
product photograph, violet square, violet card
```

## potion-vigour — Draught of Vigour *(POT-01)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-vigour.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A stout round-bellied clay-and-glass bottle of Draught of Vigour, corked and
tied, filled with a thick warm golden-amber liquid. Beside it on the bench: a
small open crock of honey with a wooden dipper resting in it, and a tied bundle
of dried grey-green herb.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-toil — Tireless Toil *(POT-02)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-toil.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A plain squat brown glass jar of Tireless Toil, its cork tied down with twine,
filled with a murky earth-brown liquid. Beside it on the bench: a few gathered
field mushrooms with soil still on their stems, a sprig of dried herb, and a
worn leather work glove lying flat.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-crew — Brewmaster's Round *(POT-03)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-crew.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A broad pewter tankard of Brewmaster's Round, brimming with a cloudy pale ale-
gold draught with a little settled froth at the rim, beside a small corked
stoneware jug. On the bench: a scatter of dried herb leaves and a few loose
barley grains.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-healing — Healing Draught *(POT-04)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-healing.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A squat thick-walled glass phial of Healing Draught, stoppered with a cork and a
twist of string, filled with a cloudy warm red-amber liquid. Beside it on the
bench: a small heap of crushed dark hedge berries with their juice staining the
wood, a tied bundle of dried grey-green herb, and a neatly rolled linen bandage.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-swiftness — Swiftfoot *(POT-05)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-swiftness.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A slender tapering pale-green glass phial of Swiftfoot, stoppered with a cork,
filled with a thin clear quicksilver-grey liquid. Beside it on the bench: a
sprig of dried herb, one small cut mana crystal, and a pair of worn leather
bootlaces coiled loosely. The small mana crystal itself carries a thin flat
violet wash (#6B4C7D) laid slightly out of register, spilling a hair past the
crystal's own ink outline like cheap press misregistration; the violet is on the
crystal and nowhere else, and there is no violet paper, card, cloth or square
anywhere.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-fortitude — Stonehide *(POT-06)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-fortitude.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A heavy squat stone-grey glazed stoneware bottle of Stonehide, stoppered with
wax, a little thick grey-ochre draught dribbled at its lip. Beside it on the
bench: a few gathered mushrooms, one very small cut mana crystal no bigger than
a thumbnail, tucked low beside the mushrooms, and a plain riveted iron buckler
lying flat behind. Strong, confident ink: dark dense cross-hatched shadows under
the bottle and buckler, the stoneware fully modelled with hatching, warm timber
washes; not pale, faded or washed out. The violet on the crystal is muted and
quiet, never bright. The small mana crystal itself carries a thin flat violet
wash (#6B4C7D) laid slightly out of register, spilling a hair past the crystal's
own ink outline like cheap press misregistration; the violet is on the crystal
and nowhere else, and there is no violet paper, card, cloth or square anywhere.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-clarity — Prospector's Clarity *(POT-07)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-clarity.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A clear faceted glass flask of Prospector's Clarity, corked, filled with a
perfectly clear water-pale liquid. Beside it on the bench: a sprig of dried
herb, one small cut mana crystal, a small iron prospector's hammer, and a folded
hand-drawn survey sketch of hills with no lettering. The small mana crystal
itself carries a thin flat violet wash (#6B4C7D) laid slightly out of register,
spilling a hair past the crystal's own ink outline like cheap press
misregistration; the violet is on the crystal and nowhere else, and there is no
violet paper, card, cloth or square anywhere.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-fortune — Merchant's Fortune *(POT-08)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-fortune.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A small fine stoppered glass decanter of Merchant's Fortune, filled with a warm
clear golden liquid. Beside it on the bench: a tiny set of brass merchant's
scales, two small gold nuggets in one pan, and a tied bundle of dried herb.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-nightsight — Owl's Eye *(POT-09)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-nightsight.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A slim tall clear glass vial of Owl's Eye, sealed with dark wax, filled with a
pale milky silver-blue liquid like moonlight on water, not shining. Beside it on
the bench: two pale five-petalled moon-blossom flowers with long stems, a sprig
of dried herb, and a single barred grey owl feather lying flat.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-physic — Physic Tonic *(POT-10)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-physic.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A plain tall apothecary bottle of Physic Tonic in pale blue-grey glass, corked
and tied, filled with a cool pale greenish liquid. Beside it on the bench: a
flat crust of pale frost lichen, a small pot of honey with a wooden spoon, and a
stone mortar and pestle. Behind them the workshop continues: a rough plastered
wall, a plank shelf of stoppered jars and a hanging bundle of dried herbs, all
fully drawn and hatched. Dense feathered hatching and cross-hatching on every
surface, rich ink shadows under the bottle and the mortar; nothing left flat or
bare except the small highlights.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-emberguard — Emberguard Salve *(POT-11)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-emberguard.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A small round open tin of Emberguard Salve filled with a thick waxy ochre-orange
ointment, the lid propped against it, a finger-scoop already taken from the
surface. Beside it on the bench: a knot of gnarled reddish ember-root, a small
crock of honey, and a pair of scorched leather gauntlets.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-ley-tincture — Ley Tincture *(POT-12)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-ley-tincture.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A tiny dark-amber glass dropper bottle of Ley Tincture with a rubber-and-glass
dropper beside it, holding a few drops of thin clear liquid. Beside it on the
bench: three bundles of dried herb and one small cut mana crystal set on a
folded square of linen. The small mana crystal itself carries a thin flat violet
wash (#6B4C7D) laid slightly out of register, spilling a hair past the crystal's
own ink outline like cheap press misregistration; the violet is on the crystal
and nowhere else, and there is no violet paper, card, cloth or square anywhere.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-forbearance — Innkeeper's Forbearance *(POT-13)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-forbearance.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A fat wicker-wrapped stoneware flagon of Innkeeper's Forbearance, its cork just
drawn and lying beside it, a honey-gold mead visible at the neck. Beside it on
the bench: two wooden cups, one tipped over, and a sprig of dried herb. Seen on
a tavern table rather than a workbench.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-long-ration — Long Ration *(POT-14)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-long-ration.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A flat leather-covered travelling flask of Long Ration with a screw cap, beside
a small honeycomb on a cloth, a strip of salted dried meat tied with string, and
a sprig of dried herb, all laid ready on a bench as if for packing.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-dragonsbane — Dragonsbane Draught *(POT-15)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-dragonsbane.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A heavy round dark-green glass flask of Dragonsbane Draught, stoppered and bound
with wire. Inside, two liquids lie in layers that will not mix, divided by one
perfectly sharp level line: a hot ochre-red below, a cold pale frost-blue above.
Beside it on the bench: a knot of gnarled reddish ember-root, a flat crust of
pale frost lichen, and one small cut mana crystal. No tag or label. The small
mana crystal itself carries a thin flat violet wash (#6B4C7D) laid slightly out
of register, spilling a hair past the crystal's own ink outline like cheap press
misregistration; the violet is on the crystal and nowhere else, and there is no
violet paper, card, cloth or square anywhere.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-aeronaut — Aeronaut's Nerve *(POT-16)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-aeronaut.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A small brass-capped glass flask of Aeronaut's Nerve on a leather strap, filled
with a clear pale sky-grey liquid. Beside it on the bench: a single pale moon-
blossom flower, a small corked ale bottle, a sprig of dried herb, and a coil of
light rigging rope with a brass carabiner.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```

## potion-wellspring — Wellspring Draught *(POT-17)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/potion-wellspring.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A plain round clear glass bottle of Wellspring Draught, corked, filled with a
clear spring-water liquid, a few herb leaves steeping inside it. Beside it on
the bench: two tied bundles of ordinary dried market herb and a simple clay cup.
No colour coding, no elemental signs.

FRAMING. Square plate, whole page drawn edge to edge.
The vessel and its ingredients well inside the middle 74% of the page height,
centred left to right. The bench and the workshop may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 74% of its height - everything that matters
must sit between 13% and 87% down the page. Outside that band nothing can
be relied on, whatever else this brief says. (Worked out from this deck's
card window, 456 x 339, on the 1792 x 1792 page this deck is drawn at. It
is not a rule of thumb.)
```
