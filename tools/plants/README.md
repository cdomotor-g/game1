# Making a plant: the guide

How a plant in the 3D game gets a grown, leafy model in place of the built one. Written 26 Dec 2026, after the first
five (oak, pine, gum, shrub, grass). It is `../blender/characters/README.md` for plants, and it follows the same order:
a sheet first, the designer's word, then a model judged in the game's own light.

## The short version

1. **One model serves many species.** A model is a SHAPE; the species in `data/flora.json` brings its own height, width and colours. Fifteen models dress 88 of the 128.
2. A spec and a look sheet, `docs/art/sheets/plant-<id>`. No approved sheet, no model.
3. A **recipe** in `plants.py`: where the leaf lumps sit, where the trunk divides, which twig it wears.
4. `build.py` grows it: branches that reach for the light, and cards painted with twigs. No Blender, no download, no credits. About ten seconds a plant.
5. Photograph it **in the game beside the plant it replaces**, alone and as a wood, and weigh it.
6. Into the game once it passes the list below, with pictures to the designer (their word, 26 Dec 2026). Hold it and ask if it looks wrong or would slow the game.

It all runs in a cloud session.

## What worked, what to skip

| Skip | Do instead | Why |
| --- | --- | --- |
| Smoothing or adding faces to the old lumps | Cards painted with a whole twig, on real branches | A crown is thousands of leaves with sky between; a smoother lump is still a lump |
| Lighting each card by its own face | Light it as the crown it sits in (`cards`, `normal_lump`) | Cards lit one by one flicker light and dark like confetti |
| An evenly green crown | Darker inside and underneath (`dark`), and light coming through the leaves (`through`) | The dark inside is what gives a crown depth |
| Leaves spread evenly through the crown | Lumps of foliage with gaps (`shape`), and none below a height (`clear`) | Even foliage makes a lollipop; the gaps show the branches |
| Needles drawn like leaves | A forked twig with separate tufts of needles, sky between | The first pine read as a leafy tree |
| Checking only the summer tree | Photograph it bare as well (`pairs` does), with twigs growing only from wood that is drawn (`fine`) | The first winter oak had boughs ending in pegs and twigs floating in the air |
| Leaving thin leaves to shrink in the distance | Thicken the cutout at each smaller size (0.16 a step; 0.22 made pines solid) | Otherwise far trees go bald |
| Colouring leaves off the sheet's picture | The species' own colour, pulled a little toward the sheet (`models[id].leaf`), judged in the game | The game's light is bluer and darker. A quarter of the way to ochre went khaki, a tenth was right |
| Adding that pull to a species that is already yellowish | Only the difference is added (`tinted` in `docs/js/flora.js`) | Aleppo pines went autumn gold |
| Judging from one plant close up | Four views of a wood as well: inside, its edge, far off, from a town | The faults that show in a wood (khaki, bald, repeated) don't show in one tree |
| Scattering twigs on a fir | Whole boughs painted from the side and from above, laid along the branches (`above`, `boughs` in `grow.py`) | Twigs hid the tiers, and the tiers are the tree |
| Blossom only on the highest leaves | Scatter it over the outer ones (`some_cards`), and pull its colour to the sheet as well as the leaf's | Flowers on top alone read as a hat |
| Leaving a card that is seen along its edge | Fade it out (`edgeOn`), but not on a fir, whose boughs need theirs | Edge on, a painted twig is a streak |
| One distance at which leaves in your face fade | Scale it to the plant | A knee-high bush went bare whenever you walked up to it |
| Judging a model by its own species | `species`: all the species that wear it, near and far, summer and winter | The fir's top broke into floating clumps from further off, and only the line-up showed it |
| Loading every plant's full pictures | A small copy of each (`<id>-s.glb`) and a limit on the total (`pictures`) | The first ten took 24 MB, and an older iPhone closes a page that takes too much |
| Storing a grey picture as full colour | Grey and outline as two numbers a dot, bark as one (`card()` in `floraform.js`) | Half the picture memory for the same look; on a page with only WebGL 1 it falls back by itself |
| A flat-topped tree grown like a round one | Place every lump in one thin layer and lay the sprays level (`level`) | The first umbrella thorn was a ball on sticks |
| Bark and leaf that are the same green | `wood.leaf` mixes the bark toward the leaf's colour (bamboo, saguaro) | Brown bamboo and a brown cactus |
| One flat picture shape for every far-off plant | A picture as tall and narrow as the plant (`FAR` in `build.py`) | Young spruces on a phone were green blobs |

## The order

### 1. Set up (once a session, outside the repository)

Python with `numpy` and `pillow` builds the plants. The pictures need `gl`, `jsdom` and `@napi-rs/canvas`, as in
`tools/nobrowser/`. Ask the designer before installing.

### 2. Spec and sheet

Choose a real species already in `data/flora.json`. The sheet shows the plant in leaf, the same plant bare, one twig and
the bark (`.claude/skills/art-pipeline/prompts.md`, *Plant sheet*). The twig is what a card is painted from; the bare
plant is what the recipe is measured from. Say what is wrong with each sheet when it is shown, so the changes are agreed
before the build.

### 3. The recipe (`plants.py`)

Heights and widths are fractions of the plant's height, so 1 is the top.

| Word | Meaning |
| --- | --- |
| `shape` | a function that places the lumps of foliage and the trunks |
| `sheet`, `bark` | which twig and which bark `leaves.py` paints |
| `trunk`, `flare` | how thick the trunk is, and how it spreads at the foot |
| `goals`, `kill`, `wander`, `droop` | how finely it branches, how crooked, how much it hangs |
| `clear` | no foliage below this height |
| `leaf`, `mid`, `twig` | how many cards and how big: close to, further off, and bare in winter |
| `fine` | the thinnest branch drawn close to; a tree that goes bare needs it small (.0032) |
| `mid_fine` | the thinnest branch drawn from further off; a spire needs its trunk drawn right to the tip |
| `by_height` | leaves get smaller toward the top (spires) |
| `above` | a tiered conifer: `sheet` is a whole bough from the side, this is one from above |
| `bloom` | the share of leaf cards that carry blossom, painted by `leaves.py` on their own picture |
| `stub`, `warm` | dead stubs on the stem; bark that warms toward the top (pines) |

| `dark` | how dark the bark's crevices are, for a pale trunk |
| `swell`, `sides`, `roots` | a trunk that bellies, how round it is, how far its roots stand out (baobab) |
| `twig.hang` | twigs that hang (birch) |
| `form: 'palm'` | a stem and a head of fronds: `tall`, `reach`, `wide`, `fronds` near and further off |
| `hold` | the sharpest a shoot may turn off its bough (.3), for thick pale boughs that show every kink |
| `drape`, `level` in `leaf` | sprays that hang from their twigs (willow); sprays laid flat (umbrella thorn) |
| `fins` | buttress roots: how many thin plates stand round the foot, how high up the trunk, how far out (kapok) |
| `flare` over 1 | the foot itself swells into planks; it reads as a skirt, so use `fins` for a buttressed tree |
| `arms`, `bloom` on a palm | a trunk that forks into armed heads (giant groundsel); flowers low among the fronds (heliconia) |
| `bloomLight` (in `components.json`, on the model) | how bright its flowers are drawn; a true yellow needs 2 or 3 and a pull toward verdigris, or it reads orange |
| `form: 'cactus'` | a ribbed column with arms; no leaf cards |
| `form: 'tuft'` | cards standing from the ground: `straw`, `lean`, `wide`, `foot` |

A new kind of twig or bark is a new function in `leaves.py`, painted in grey: the game colours it.

### 4. Build

```bash
python3 tools/plants/build.py <id> --look /tmp/look   # the .glb, and what was painted, to look at
```

It writes `docs/world/models/plants/<id>.glb`, its small copy `<id>-s.glb`, and `index.json`. Each file has three different plants, so a wood does not
repeat, and three distances: near, mid, and far (two flat pictures that turn to face you).

### 5. Give it to its species

`"model": "<id>"` on each species it suits in `data/flora.json`, and an entry in `data/components.json`
`world.flora.sculpted.models`. Then `node tools/build-data.mjs`. A model suits a species when the outline is right with
nothing but height, width and colour changed: the oak is the beech and the plane, never the poplar.

### 6. Photograph and weigh

```bash
xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder> pairs   # today's plant beside the new one
xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder> wood    # four views of a wood, today's and new
xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder> close   # a leaf's length away, for streaks
xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder> species # every species in each waiting model (or each in ONLY), and in winter
xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder> weigh   # triangles and pictures at low, normal, high
xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder> small   # young trees and bushes at the phone setting
```

`ONLY=beech,baobab` in front looks at those models alone.

`pictures` in `world.flora.sculpted` is the most picture memory a place may take at each setting (16 MB low, 24 normal,
48 high), with each model's own figure in `mb`, copied from `index.json`. The game loads only what grows near the player,
and takes the small copy of a model when the whole one would pass the limit; `node tools/check-flora.mjs` fails a place
whose small copies alone are over.

### 7. Before the designer sees it

- [ ] The outline is right as a dark shape against the sky, far off
- [ ] Sky shows through the crown, and the branches show where the sheet shows them
- [ ] The inside and underneath are darker than the top
- [ ] Beside today's plant it is no darker, bluer or yellower than its sheet
- [ ] In winter, no bough ends in a peg and no twig floats
- [ ] No two trees side by side look the same
- [ ] Walking close, no leaf card fills the screen
- [ ] Every species wearing it looks right, not only the one on the sheet
- [ ] The weights are within today's (below)
- [ ] The faults still there are written down, to be said before they are found

### 8. Into the game

The grown plants are on (`world.flora.sculpted.live`, approved 26 Dec 2026); `?plants=built` shows the built ones on one
screen. A new model goes in as `"waiting": true` in `world.flora.sculpted.models`: only `?plants=new` shows it. Take the
word off once every check in 7 is ticked, and send the designer the pictures. A live model gets a new version the same way: a recipe `<id>-next`, built beside the
old file, and `"next": true` on its entry.

### 9. A crop is a field, not a plant

The five crops are in `crops.py`. A crop's model has **three stages** where a wild plant's has variants: 0 the
seedling, 1 grown and green (in ear, in flower), 2 ripe. The kitchen garden has a **kind a row** instead (cabbage,
carrot, leek, beet), which only grow bigger. There is no flat far picture: past `sculpted.lod.cropM` a bed wears its
plainer cards.

- How a bed is planted (rows, plants to a row, height, colours by stage, hop poles, the tilled soil) is
  `data/components.json townLife.field.crops` and `.till`. `TownLife.field` reads it, `FloraForm.sow` stands it.
- Draw a crop on the `Field` sheet: it leaves room at the sides and top, or the ears are cut off straight.
- Real rows make it read as a field, and soil in ridges does as much as the plants. Keep the furrows above the ground
  they lie on (`till.lowM`), or grass and road show through.
- `sculpted.pictures.*.cropsMB` is room kept for all five crops at once, inside the same limit as the wild plants.
- Look with `plants-proof.cjs <folder> crops`: seedling, half grown and ripe beside the old bed. `weigh` puts a wood and
  all five ripe beds together, grown against built.

## What the first five weigh

A whole wood, drawn by a computer with no graphics card, so the times say nothing about a phone.

| Setting | Plants | Triangles today | Triangles new | Pictures loaded |
| --- | --- | --- | --- | --- |
| Low | 600 | 181,000 | 63,000 | 5 MB |
| Normal | 2,400 | 870,000 | 351,000 | 9 MB |
| High | 3,709 | 2,215,000 | 1,025,000 | 10 MB |

The five files are 3.9 MB to download, once. The new plants also cast shadows, which draws them a second time and is not
counted here, and see-through leaves cost a phone more than solid ones. **Nobody has tried them on a real phone yet.**

With the second batch as well (68 species), the same wood is 11,000 / 113,000 / 504,000 triangles, but more pictures are
loaded: 11 / 23 / 24 MB. The ten files are about 8.6 MB to download, and a game fetches only the ones its land grows.

With the third batch and the limit, the same wood is 10,000 / 63,000 / 253,000 triangles and 3.4 / 20.6 / 25.1 MB of
pictures. The richest place there is takes 14 of the 16 MB on a phone's setting.

With the low plants (batch 5) the wood weighs the same, 10,000 / 63,000 / 253,000 triangles: they are few and small.

## Still to do

- One species is still built, on purpose: yareta, a cushion of moss-like green that the built lump already suits.
- Oak crowns are a little solid, with small spiky tips.
