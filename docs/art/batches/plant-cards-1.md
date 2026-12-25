# plant-cards-1: a card for every plant, and the first five

Kind: a new deck, staged. Nothing the live game reads. Started 26 Dec 2026.
The designer asked for board-game cards for all 128 plants in `data/flora.json`, for all four ways to play them (find
it, use it, plant it, name it), and for *botanically correct rasters for every card*, drawn with ElevenLabs. The rule
is P-119, proposed. The other 123 pictures had their yes the same day and are in [plant-cards-2](plant-cards-2.md); anything going live waits for one.

![The plan on one page](plant-cards-1-plan.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - plan and five sample cards | 26 Dec 2026 | "Yes, draw the rest" |

## What is here

- `data/staged/plantcards.json`: the deck, the five cards, and what each was checked against.
- `docs/cards/staged/`: the five cards, a card still waiting for its picture, and the back, built by `tools/build-cards.mjs` in the game's own frame.
- `docs/art/sheets/card-plant-*.png`: the five pictures. They land as plates with `ship-art` once the deck goes live.

## The botanical check

Before a picture is drawn, what tells the plant from its neighbours is listed from a botanical source. The picture is
then compared with the list, enlarged, by eye; what is wrong is redrawn. No botanist has looked at these.

### [English oak](../sheets/card-plant-english-oak.png) (PLT-013)

- leaves nearly stalkless, bunched at the twig tip
- 4 to 5 deep rounded lobes a side, smooth edge
- two small ear-shaped lobes at the leaf base
- acorns on a long bare stalk
- broad crown, fissured grey-brown bark

Passes, third picture.

Sources: <https://www.ucc.ie/en/tree-explorers/trees/a-z/quercusrobur/>, <https://www.woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/english-oak>, <https://forest.jrc.ec.europa.eu/en/european-atlas/qr-trees/pedunculate-oak>

### [Scots pine](../sheets/card-plant-scots-pine.png) (PLT-018)

- needles in twisted pairs, 3 to 8 cm, dull grey-green
- upper trunk thin, flaky and orange
- lower bark thick, plated, grey-brown
- small cones, young green and older grey-brown together
- open, irregular, flat-tiered crown

Passes, second picture.

Sources: <https://www.ucc.ie/en/tree-explorers/trees/a-z/pinussylvestris/>, <https://www.nationalhistoricships.org.uk/sites/default/files/pine_tar_history_and_its_uses_-_april_2011.pdf>

### [River red gum](../sheets/card-plant-river-red-gum.png) (PLT-042)

- smooth bark shedding white and grey, rough at the base
- hanging, lance-shaped, stalked, dull green leaves
- buds in bunches of 7, each with a beaked cap
- white to cream flowers with no petals
- small gumnuts with 4 pointed teeth sticking out

Passes in every form, third picture. One count is off: the bunch shows 6 buds where the flora says 7. Buds do drop, so it was let stand.

Sources: <https://vicflora.rbg.vic.gov.au/flora/taxon/b81ef7c6-89a0-45d7-9b2b-cebb16c7033a>, <https://apps.lucidcentral.org/plants_se_nsw/text/entities/eucalyptus_camaldulensis_subsp._camaldulensis.htm>, <https://sea.museum/2016/12/15/australias-first-watercraft/canoes>, <https://collections.sea.museum/objects/33588/murray-river-indigenous-bark-canoe>, <https://en.wikipedia.org/wiki/Eucalyptus_camaldulensis> (where it runs wild)

### [Mastic bush](../sheets/card-plant-lentisk.png) (PLT-074)

- evergreen, leathery, alternate leaves
- leaflets in even pairs with no end leaflet, winged stalk
- tiny flowers and berries in tight clusters where leaf meets twig
- berries peppercorn-sized, red then black
- low dense bush of dry Mediterranean slopes

Passes, third picture.

Sources: <https://www.beanstreesandshrubs.org/browse/pistacia/pistacia-lentiscus-l/>, <https://ich.unesco.org/en/RL/mastiha-cultivation-in-chios-00993>, <https://www.nationalgeographic.com/travel/article/fascinating-chios-island-only-home-of-healing-plant>, <https://en.wikipedia.org/wiki/Mastic_(plant_resin)>

### [Wild oat](../sheets/card-plant-wild-oat.png) (PLT-119)

- open, nodding, pyramid-shaped flower head
- spikelets hanging singly, papery husks longer than the seeds
- dark brown hairy seeds
- one bent bristle a seed, twisted in its lower part
- grass 30 to 150 cm tall

Passes, third picture. The bristles start a little low on the seed rather than at mid-back.

Sources: <https://static1.kew.org/data/grasses-db/www/imp01107.htm>, <https://cals.cornell.edu/weed-science/weed-profiles/wild-oat>, <https://nathistoc.bio.uci.edu/Plants%20of%20Upper%20Newport%20Bay%20%28Robert%20De%20Ruff%29/Poaceae/Avena%20fatua.htm>

## Credits

| Round | Pictures | Credits |
| --- | --- | --- |
| 1 - all five (Krea 3, 1:1, 1K) | 5 x 302.38 | 1,512 |
| 2 - four redrawn (Krea 3 edit) | 4 x 302.97 | 1,212 |
| 3 - three redrawn (gpt-image-2.5-sunburst edit, 16:9, 1K) | 3 x 432.78 | 1,298 |
| 4 - two redrawn (gpt-image-2.5-sunburst edit, 3:2, 1K, high, two references) | 2 x 752.47 | 1,505 |
| **Total** | 14 pictures | 5,527 |

About 1,105 a card, because the way to draw them was still being found. 1,000 credits are about 18 US cents.
On 26 Dec 2026 the account stood at 48,440 of the month's 123,443, so 75,003 left.

## The other 123

One picture each with gpt-image-2.5-sunburst, 3:2, 1K, medium quality, one of these five as the style reference:
estimated by the tool at 323.1 credits. Medium quality has been priced, not tried, so the first few are the test.

| | Credits |
| --- | --- |
| One picture each | 39,700 |
| With a third of them redrawn once (the figure to plan on) | 53,000 |
| With every one redrawn once (more than is left this month) | 79,500 |

Drawn in batches of about 16, a region at a time, each batch checked and shown before the next. A plant the model
cannot get right after a few tries is said so and keeps its leaf.

## Notes

- Krea 3 drew the wild oat's bristles as squiggles; the edit model drew them bent, as they are.
- The powers are guesses to be simulated. The mastic's 3 coins on every sale is the likeliest to be too strong.
- Three lines in `data/flora.json` said more than the sources do (the oak's insects and warships, the pine as the commonest on Earth, mastic as the oldest gum) and were put right.
