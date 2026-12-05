# The modifications — object studies (modification-spinnaker … modification-salamander-grate)

Eleven single-object studies, one per modification card
(`data/modifications.json`), in deck order. A modification is a **fitting**, and
the whole deck rests on one rule: **the fitting is drawn off the vehicle, not on
it.** A spinnaker drawn on a ship is a picture of a ship; a spinnaker drawn as a
bolt of cloth, a spar, a set of sheets and a snuffer, laid out on a loft floor,
is a picture of the thing you are buying. The vehicle deck already has seventeen
pictures of vehicles.

Where a fitting cannot be understood without the thing it fits — a ram bolted to
a stem, a hinge that has to show its pivot — draw **just that much of the
vehicle**, ghosted in lighter line, and nothing more.

The four **enchantments** in this deck are arcane subjects and take the arcane
rules in full, exactly like the talismans: the flat violet (`#6B4C7D`) printed
out of register, no glow, no sparkle, no light source. An enchantment has no
object of its own, so it is drawn as **the moment of binding** — the alchemist's
bench, the chalked mark on the timber, the mana crystal going in — and the violet
sits on the mark, offset, like a misprint.

Square page, single subject, centred. How many pixels is not stated here: the marker under each heading carries the figure, derived from the card's safe area at the print scale `data/mint.json` declares, and a number typed into this file fails `node tools/build-prompts.mjs --check`.

## Shared preamble — paste ahead of every prompt below

```text
This is a PLATE: one whole drawn page of artwork, and nothing else. It
is NOT a card. The card frame, the title, the card code, the stat icons,
the rules text and the flavour text are all set by machine afterwards,
from the data, over a crop of this page. Draw the picture alone, edge to
edge - no panel, no banner, no border rule, no box, and no lettering of
any kind anywhere on the page.

Fine pen-and-ink drawing on aged paper, finished by hand with thin
watercolour washes: a plate from an illustrated shipwright's catalogue
of fittings. Drawn with a nib - a fine, springy, varied line, only a
little heavier round the outside of a form than within it, thinning and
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
Muted and desaturated throughout, warm ochre, rust red, dusty
grey-green, cold slate blue. Paper is warm aged oatmeal, never white.
Ink is warm near-black, never pure black.

The mood is workaday and observed, never theatrical. This is a world of
trade, weather and repair: ordinary daylight, ordinary ground, and
nothing staged to look frightening or heroic. A dangerous animal is
drawn the way a naturalist draws one - at a wary distance, doing what it
ordinarily does - rather than the way a poster sells a fight.

A single fitting, centred, three-quarter view, laid out on a workshop
floor or bench with a short ground line, drawn at the scale of a
pattern-book plate: every rivet, seam, lashing, thread and repair
legible. New or newly overhauled, ready to fit, never ruined and never
installed - this is the part before it goes on. The page is worn from
the workshop: creases, a grimy corner, faint foxing. The silhouette
reads clearly.

Strictly no gradients, no glow, no drop shadows, no soft airbrushed
shading, no lens effects. No text, no letters, no dimension figures, no
border rule.
```

## Negative prompt — for all eleven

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
matte, mount, numbers, blueprint, technical drawing, exploded diagram,
callout lines, grimdark, ruined, wrecked, horizon, landscape, seascape,
coastline, shoreline, beach, background scenery, distant hills, clouds,
installed, in use, mounted on a vehicle, the vehicle it fits, outdoors
```

## The framing block

Every prompt below already carries it. It is repeated here because a new one
needs it too — see [`../09-framing-and-composition.md`](../09-framing-and-composition.md).

```text
FRAMING. Square plate, whole page drawn edge to edge.
The fitting occupies the middle horizontal third, centred left-to-right, with
every named part well inside the middle 84% of the page. Low ground line in
the bottom third. Clear, quiet page above.
```

## modification-spinnaker — Spinnaker *(rigging, MOD-01)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-spinnaker.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

An enormous lightweight sail laid out folded on a sail loft floor in a broad
soft heap, one clew pulled clear and stretched out so the cut of the cloth and
the doubled seams read. The spar it flies from lying alongside with its bell
fitting; a coil of sheet on each side; a snuffer sock gathered on its hoop.
Sailmaker's palm and beeswax on the boards. Wash: rust red on the cloth in
broad flat panels, ochre on the spar, flat.

FRAMING. Square plate, whole page drawn edge to edge. The heap of cloth, the
stretched clew, the spar and both sheet coils inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-sweep-rig — Sweep Rig *(rigging, MOD-02)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-sweep-rig.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

WHAT THIS IS, because the name is misleading: a sweep is an OAR, and this one
belongs to an AIRSHIP. It sweeps nothing. It is an enormous hand-worked wing -
a sail slung between two spars, which eight of the crew haul on to drive the
vessel when the wind has failed or turned against it. It is not a boat fitting,
it has no wheels, and it touches no ground.

One complete sweep, dismounted and laid across low trestles on a workshop
floor. A long straight FIXED upper spar. Beneath it a HINGED lower spar, swung
open to about thirty degrees so the hinge angle is unmistakable, with a tall
trapezoid of sailcloth laced between the two along their whole length through
worked eyelets. An iron gooseneck pivot joins the spars at the near end, its
pin drawn out and lying beside it on the boards. Four crew handles - plain
turned grips, like capstan bars - bolted along the lower spar where the haulers
stand. Guy lines coiled at the pivot end. One cloth panel replaced in newer
sailcloth than the rest. Wash: dusty grey-green on the sailcloth, ochre on the
spars, rust red on the ironwork.

FRAMING. Square plate, whole page drawn edge to edge. The gooseneck pivot, the
drawn pin, both spars end to end, the laced sail and every crew handle inside
the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-copper-sheathing — Copper Sheathing *(hull, MOD-03)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-copper-sheathing.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A stack of copper sheets on a harbour quay, the top few fanned out so the
overlap and the nail pattern along the edges read clearly; one sheet stood on
end against the stack showing its full size against a man's height. A keg of
copper nails spilled at the base, a shipwright's hammer and a pair of tin
snips. Behind, ghosted in lighter line, the bottom two strakes of a hull in a
dry dock with the first sheets already on and the rest of the run bare.
Wash: rust red on the copper, cold slate on the dock stone, flat.

FRAMING. Square plate, whole page drawn edge to edge. The stack, the standing
sheet, the keg and the tools inside the middle 97%; the ghosted hull may run
to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-iron-ram — Iron Ram *(hull, MOD-04)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-iron-ram.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A forged iron ram beak on a low timber cradle in a smithy yard, seen
three-quarter from the front so the blunt vertical blade and the broad
scarfing flanges both read. Heavy hatching for the mass; the forge scale still
on it; long scarf bolts laid out in a row alongside with their washers. A
sledgehammer leaning on the cradle for scale. Behind, ghosted in lighter line,
the bare stem of a ship in dock waiting for it. Wash: rust red on the iron,
ochre on the cradle timber, flat.

FRAMING. Square plate, whole page drawn edge to edge. The ram, the cradle, the
bolt row and the sledgehammer inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-storm-shutters — Storm Shutters *(hull, MOD-05)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-storm-shutters.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A set of hinged hatch shutters propped in a row against a workshop wall:
tongued-and-grooved boards, iron strap hinges, a dog and wedge at each corner,
the inside faces lined with oiled hide and the hide tacked down along a rebate.
One shutter lying flat and open so the lining, the tacks and the rubber of
tarred rope round the edge all read. A mallet and a keg of tacks on the floor.
Wash: ochre on the boards, cold slate on the ironwork, flat.

FRAMING. Square plate, whole page drawn edge to edge. The propped row, the open
shutter, the mallet and the keg inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-ice-runners — Ice Runners *(running gear, MOD-06)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-ice-runners.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A matched pair of steel-shod sled runners for a wagon, standing on a smithy
floor: long curved timber shoes with steel strip let into the underside and
countersunk screws along it, and above each one the cast bracket and U-bolts
that clamp it where an axle and wheel come off. One wheel lying flat on the
floor beside them, plainly displaced. Spanner, screw box and a smear of tallow
on a rag. Wash: cold slate on the steel, ochre on the timber, flat.

FRAMING. Square plate, whole page drawn edge to edge. Both runners, both
brackets and the displaced wheel inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-compound-boiler — Compound Boiler *(powerplant, MOD-07)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-compound-boiler.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]

A compound engine unit standing free on its bedplate in an erecting shop: two
cylinders of plainly DIFFERENT diameter side by side on one crankshaft, the
small high-pressure one and the large low-pressure one, joined by a stout
receiver pipe between them with a lagging band round it. Crossheads, guide
bars, connecting rods and a flywheel all drawn true and assembled. Lagging
strapped in brass bands; a pressure gauge on a standpipe; an oil can and a
long-spouted feeder on the bedplate. Wash: cold slate on the cylinders, ochre
on the brass bands, rust red on the bedplate, flat.

FRAMING. Square plate, whole page drawn edge to edge. Both cylinders, the
receiver pipe between them, the crankshaft and the flywheel inside the middle
84% - the two different diameters are the card, and they must both be in frame.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-keelbound — Keelbound *(enchantment, water, MOD-08)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-keelbound.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]  [ARCANE RULES APPLY - see the talisman brief]

A ship's keel timber laid on blocks in an empty building slip, before a single
plank is on her: one long baulk of oak, scarf joints visible, chalk marks and
a shipwright's ribband along it. An alchemist kneels at the midships scarf with
a shallow bowl and a stub of chalk, drawing a line of marks into the grain; a
mana crystal sits in a wooden cradle beside the bowl. Rain water standing in
the slip. The marks on the timber carry the flat violet spot colour (#6B4C7D)
printed OUT OF REGISTER - offset about a millimetre from the black line,
bleeding past it like a misprint. Nothing glows. Other wash: cold slate on the
standing water, ochre on the timber, flat.

FRAMING. Square plate, whole page drawn edge to edge. The scarf, the chalk
marks, the alchemist's hands and the crystal inside the middle 97%; the ends of
the keel may run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-fleetfoot-binding — Fleetfoot Binding *(enchantment, air, MOD-09)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-fleetfoot-binding.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]  [ARCANE RULES APPLY - see the talisman brief]

A wagon axle up on a trestle in a yard, one wheel off and leaning, the hub
open and the bearing bright with fresh grease. A hedge-witch stands at the hub
with both hands on it, a length of knotted cord wound three times round the
axle stock and a mana crystal tied into the last knot. Straw on the ground; a
grease pot and a hub spanner at her feet. The knotted cord and the band of
axle under it carry the flat violet spot colour (#6B4C7D) printed OUT OF
REGISTER, offset from the black line. Nothing glows. Other wash: ochre on the
timber, cold slate on the ironwork, flat.

FRAMING. Square plate, whole page drawn edge to edge. Her hands, the hub, the
knotted cord and the crystal inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-warded-hold — Warded Hold *(enchantment, earth, MOD-10)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-warded-hold.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]  [ARCANE RULES APPLY - see the talisman brief]

The inside of a small cargo hold, looking down a row of crates lashed under a
net. In the foreground one crate lid stands slightly proud, and a thief's
crowbar is jammed under it and plainly not moving - the bar bent, the lid not.
A palm-sized mark is cut into the end grain of every crate in the row, the same
mark each time. The marks carry the flat violet spot colour (#6B4C7D) printed
OUT OF REGISTER, offset from the black line, and only the marks do. Nothing
glows. Other wash: ochre on the crate timber, cold slate in the deck shadow,
flat.

FRAMING. Square plate, whole page drawn edge to edge. The proud lid, the bent
crowbar and the nearest two marks inside the middle 97%; the row of crates may
run to the margins.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-salamander-grate — Salamander Grate *(enchantment, fire, MOD-11)*

> ⛔ **ALREADY DRAWN — DO NOT DRAW THIS.** `docs/art/renders/modification-salamander-grate.png` is in the repository and accepted. Redrawing it wastes the run; take one marked WAITING instead.

```text
[PREAMBLE]  [ARCANE RULES APPLY - see the talisman brief]

A heavy cast-iron firebox grate stood on end on a foundry floor, bars thick as
a wrist, the casting flash still on the edges. Underneath it, held in a cradle
of iron straps bolted to the frame, is a shape the size of a cat that is not
quite an animal and not quite a coal - drawn as fused slag with the suggestion
of limbs folded under it, and NOT drawn as a creature with a face. A fireman
stands well back with a long slice bar. Tongs and a cooling trough beside.
The bound shape and the straps round it carry the flat violet spot colour
(#6B4C7D) printed OUT OF REGISTER, offset from the black line - and rust red
sits flat between the grate bars for heat. Nothing glows; the heat is hatching
and flat colour only.

FRAMING. Square plate, whole page drawn edge to edge. The grate, the bound
shape in its cradle and the fireman's slice bar inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```

## modification-diving-bell — Diving Bell *(hull, MOD-12)*

> ✅ **WAITING — THIS ONE IS YOURS.** Page: square. At least **866 px on the long side** (a square card window of 55 x 55 mm printed at 2 x card size, 200 dpi); 1299 px if the generator offers it. A plate under that floor is refused at the shipping step, and pixels never drawn cannot be added later. Deliver the finished page as `docs/art/renders/modification-diving-bell.png` — see `docs/art/AGENTS.md` for how.

```text
[PREAMBLE]

A copper diving bell as tall as a man, hung from a timber derrick over the
side of a fishing boat, just lifted clear of the water and streaming: a
domed crown with one thick round glass port, a rim weighted with lead, a
plank bench visible inside the open bottom. A leather air hose runs up from
the crown to a two-handled pump on deck, worked by two crew. A diver sits on
the gunwale in a wet shirt, blue-lipped, holding up a basket of oysters.
Wash: verdigris and ochre copper, rust red leather hose, cold slate water,
flat.

FRAMING. Square plate, whole page drawn edge to edge. The bell, its glass
port, the hose and the pump inside the middle 97%.

WINDOW. This plate is cut down to a card, and the card keeps the full width
of the page but only the middle 97% of its height - everything that matters
must sit between 1% and 99% down the page. Outside that band nothing can be
relied on, whatever else this brief says. (Worked out from this deck's card
window, 340.5 x 331, on the 1792 x 1792 page this deck is drawn at. It is
not a rule of thumb.)
```
