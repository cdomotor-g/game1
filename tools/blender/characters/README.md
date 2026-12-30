# Making a person: the guide

How a person (a hero, a villager, anybody who walks) gets their own model in the 3D game. Written
25 Dec 2026, the day Corin Vale went in after eight rounds. Most of those rounds were spent on things this page now
says up front. The aim is **right in one or two rounds**. Every person follows this page; the other guides point here.

A crowd (townspeople, students, readers, children) is mixed from the finished people instead, with no sheet: `../extras/README.md`.
A building is `../GUIDE.md`, a creature `../monsters/README.md`, a vehicle `../vehicles/README.md`.

**Clothes and gear show their age** unless the spec says they are new (`../WEATHERING.md`); skin and faces follow the sheet.

## The short version

1. The approved look sheet and its spec (`docs/art/sheets/character-<id>.md`) are the master. No approved sheet, no model.
2. **Start from the game's own body**, with its skeleton and movements. Never from a picture-to-3D shape.
3. Measure that body, then build in this order: **clothes, face, hair, cloak, carried things**.
4. Judge it **in the game's light, beside people already in the game**, before anything else.
5. Look at the final picture from every side and in **every movement, above all from behind**, and fix what you see. Then show the designer.
6. In the game only on the designer's yes, then photograph it **in the running game**.

It all runs in a cloud session. No PC, no Blender program, no fresh SilverDell session, nothing to pay.

## What worked, what to skip

| Skip | Do instead | Why |
| --- | --- | --- |
| A shape made from a picture (Hunyuan3D, TRELLIS, TripoSR), however good its front | `ranger-man` or `ranger-woman`, re-dressed | Four rounds and three tools: good fronts; lumpy sides, backs and faces every time; no skeleton; a licence with conditions. The first round on the clean body was *much better* |
| Fixing a bad head by hand, or widening it | The pack's own head, its face moved gently and painted over | A widened head smears the nose and eyes. A clean head already has lids, lips and ears |
| Hair as flat cut-out cards, or one shell | Solid tapered locks, laid from a parting | Cards made a fringe, then flat sheets; a shell made a cap or a bowl. Three rounds lost |
| A few thick locks at the back | About 26 thin, uneven ones that come to rest on the hood or shoulders | Thick ones read as ropes, all-even ones as wires |
| An 8,000-triangle limit (that is for creatures) | **20,000 to 33,000**, like the people already there | Cutting down to 8,000 tore the boots and starved the hair and face |
| A cloak as a tube that copies the nearest body weights | Cloth draped over the body in every movement, then taught to the skeleton | Copied weights let the arms through. Making the tube wider made it worse |
| Fat shapes for the shoulders when draping | The body's own measured sizes | Fat ones gave him shoulder pads |
| Choosing colours in a neutral preview, or off the sheet's picture | The spec's colours, judged in the game's light beside the peasant and ranger | Grey-green came out teal; then too dark. The sheet is washed over warm paper, so every colour measured off it is too brown |
| Reporting from one frame of each movement, from the front | Four moments of each, front and back (`moves`) | The arms had come through the cloak for two rounds before anybody looked from behind |
| Repainting a person who looks pale in the running-game pictures | Look at the peasant and ranger beside them first | Corin looked washed out in the game. So did both of the others: the camera was wrong, not his paint (`tools/nobrowser/README.md`). Darkening him would have spoilt him for real browsers |
| Fixing one thing and re-sending | Fix everything the checklist finds, then send once | A round costs the designer an evening |

## The order

### 1. Set up (once a session, outside the repository)

```bash
python3.13 -m venv ~/bv && ~/bv/bin/python -m pip install bpy numpy pillow
export TEMP=~/tmp && mkdir -p $TEMP
~/bv/bin/python tools/blender/bpy_run.py <script> -- <its options>     # instead of: blender --background --python
```

### 2. Read the sheet, choose the body

Read the spec part by part and write down, for each: **kept** from the body, **re-shaped** from it, or **new**.
Decide it for the whole person before building any of it. The spec wins over the picture; the slips are listed in it.

| Body (`assets/models/quaternius-universal-people/`) | For |
| --- | --- |
| `ranger-man`, `ranger-woman` | Anybody in fitted clothes and boots. Every part comes off on its own, and the hood hides nothing you need |
| `peasant-man`, `peasant-woman`, `peasant-man-bearded` | Bare forearms, a loose shirt, or a **beard** to start from |

All five share one skeleton (65 bones, the same names) and the same seven movements: `Idle_Loop`, `Walk_Loop`,
`Jog_Fwd_Loop`, `Fixing_Kneeling`, `Sword_Attack`, `Interact`, `PickUp_Table`. **Never rename, move or add a bone, and
keep all seven.**

### 3. Measure

```bash
~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/measure_body.py -- ranger-man ranger-woman
```

It prints both bodies side by side: joints, how wide and deep the trunk is at each height, how thick each limb is in
its clothes, the skull. **Every number table in Corin's scripts was measured on `ranger-man`.** The woman's neck is 3 to
5 cm lower, her shoulders 4 cm narrower each side, her chest 4 cm further forward: copy a table across and nothing fits.

### 4. Build, in this order

Copy the shape of `build_villager_rebuild.py` into `build_<id>.py`; import what it can from the files below. Each step
gets one quick picture before the next begins.

1. **Clothes.** Keep the body's parts that fit, re-shape them, throw the rest away. One 1024 px picture holds all the
   cloth and leather (`villager_paint.py`: weave, creased leather, wear, dirt, stitches, patches). Bake the soft shadows
   into it (`apply_ao`), or everything looks like plastic.
2. **Face.** The pack's own head: move it gently (`warp`), paint over it (`paint`). Older means deeper lines and a
   heavier brow and jaw, not a different skull. Friendly is raised cheeks and lifted mouth corners, and warm eyes.
3. **Hair.** Solid tapered locks (`villager_hair.py`), all moving with the head. Front first, then sides, then the back
   as its own job.
4. **Collar, scarf, hood.** Low enough for the chin in every movement: `chin_check` must stay over 10 mm (kneeling is
   the tightest). Close the neck all the way round, or there is a dark hole at the throat.
5. **Cloak**, last of the cloth (`villager_cloak.py`): cut to hang over both arms, drape it in every movement, teach it
   to the skeleton. The rows under the hood keep their place, and the shoulders slope down from it.
6. **Carried things** (staff, spear): their own piece, not joined to the body, named plainly (`staff`), its grip at the origin.

What is there to reuse:

| File | What another person can take from it |
| --- | --- |
| `build_corin_vale.py` | Loading and re-dressing the body; `transfer_weights`, `set_weights`, `mesh_from_grid`, `make_material`, `save_image`, `finish` (the export) |
| `build_villager_rebuild.py` | `decimate_free`, `drop_small_islands`, `vertex_ao` / `raster_ao` / `apply_ao`, `neckerchief`, `build_hood` (two short tables give its shape), `chin_check` |
| `villager_paint.py` | `cloth`, `hide`, `rubbed`, `dirt`, `stitch`, `patch`: any colour in, worn cloth or leather out |
| `villager_face.py` | `warp`, `make_brows`, `paint`, `make`: a man's face from the pack's head |
| `villager_hair.py` | `locks`: parting, lengths, waves; `paint_locks` |
| `villager_cloak.py` | `solids` (the body as simple shapes), `drape`, `teach`, `skin`, `refine`: any cloth that hangs |
| `athena_mentor_*.py`, `build_athena_mentor.py` | An old man in plain clothes: tunic, scarf, rope belt, leg wraps, ragged cloak, all over the ranger's hull |
| `athena_goddess_body.py` | Bare arms, chest, legs and feet from closed simple shapes; laced sandals; plaits and a parted cap of hair on a woman's head |
| `athena_goddess_cloth.py` | A long gown open at one side (`skirt`, `over_knees`), a sleeveless top on bare skin (`bodice`), a fur cape, a cloak over a gown |
| `odysseus_head.py` | A full beard and moustache, heavy brows, wild wavy hair with grey streaks, a weathered face |
| `odysseus_body.py` | A man's open chest, bare shins and feet, and the paint for all bare skin (hair, nails, dust) |
| `build_odysseus.py` | A sleeveless coat open in front and belted behind, ragged shoulder flaps, rolled sleeves and trousers, a strap, a belt, a sheathed sword, a coil of rope |
| `penelope_cloth.py` | A full skirt closed all round (`over_heels`), an apron on top of it with its own lining, a fringed shawl laid close over the shoulders and knotted in front (`Shawl`), `settle` (keeps cloth outside what is under it in every movement) |
| `penelope_hair.py` | Loose greying waves drawn back into a coiled bun, stray wisps; `older`, which ages a face |
| `penelope_paint.py`, `build_penelope.py` | A lined, weathered woman's face; plain wool and linen; rolled cuffs, a cord tied in a bow, plain shoes; a neck that joins the head without a seam |
| `telemachus_head.py` | A young, clean-shaven face; short thick curls over the forehead and ears |
| `telemachus_cloth.py` | `Cape`: cloth over **one** shoulder and arm, a fall in front and one behind; `clear` (pushes it outside what is under it in every movement), `press` (flattens it under a pack), `of` (does the same for any finished garment) |
| `telemachus_paint.py`, `build_telemachus.py` | A big pack on two straps with a flap and buckle, a scarf wound round the neck, loose trousers gathered over shin wraps, laced boots, a shirt's tail, a seam round the shoulder |
| `theseus_head.py` | Tight ringlets close to the head (`Ringlets`), over a thick dark scalp; a tanned, clean-shaven, determined face |
| `theseus_cloth.py` | `Mantle`: a cloak closed all round under one brooch, across the chest, over an arm and down behind |
| `theseus_paint.py`, `build_theseus.py` | A tunic to the knee with a key pattern round its hem, a round neck with a woven band, laced sandals with straps up the calf, an old bronze sword, a brooch, a ball of thread as its own piece; `covered` (drops cloth nobody can see), a throat that meets the chest with no step |
| `ariadne_cloth.py` | A skirt in flounced tiers (`TIERS`: colour, top, hem, how far off, pleats), all carried by one closed skirt (`Penelope`'s drape), `ease`, `outside`; a sash with a knot and two hanging ends |
| `ariadne_hair.py` | Long loose ringlets (`Curls`, `ringlets`) with a dark cloth of hair behind them, hair swept back over the ears (`side_rolls`), a thin twisted band laid round it |
| `ariadne_paint.py`, `build_ariadne.py` | A young woman's face, a round-necked bodice with wide elbow sleeves and a coloured edge, frayed and stitched hems, a pendant on a cord, earrings, slippers, a ball of thread in the hand as its own piece; a forearm fitted to the hand's wrist |
| `measure_body.py`, `preview_person.py`, `check_person.py`, `picture_sheet.py` | As they are, for anybody. `preview_person.py` hides the back of a one-sided material, as the game does |

### 5. Check it, then look at it

```bash
python3 tools/blender/characters/check_person.py <person.glb>
~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/preview_person.py -- --glb <person.glb> --name <id> --outdir <folder> --samples 8
~/bv/bin/python tools/blender/characters/picture_sheet.py <out.jpg> 8 180 <folder>/<id>-move-*.png
```

`company` first (beside three people, in the game's light), then `moves` (seven movements, four moments, front and
back). 8 samples while working, 48 or more for what the designer sees: a grainy picture hides faults. Its `game` set and
its close-ups are aimed at Corin.

### What Athena's two forms taught

- **Plain clothes need their own shell.** The ranger's straps and buckles are modelled into the chest and boots. Lay a new
  shell over the hull of the old piece, and give it the old piece's weights (`transfer_weights`).
- **No outfit has bare chest, upper arms, legs or feet.** Build them from closed simple shapes melted into one skin, smoothed.
- **Cloth lying on bare skin takes its weights from that skin**, and the skin under it is sunk 10 mm. Weights from the
  dressed body let skin through when a shoulder drops.
- **A long gown:** its front panels follow the leg's own weights (`over_knees`), or a knee comes through. Then pull those
  panels back to the original cut, or the gown balloons, and smooth the join, or a pleat folds inside out at the shin.
- **Drape the cloak over the finished gown**, given to it as simple shapes, not over the bare legs.
- **Greys read blue in the game**, because the sky lights them. Paint a grey cloth a little warm and olive.
- **A woman's lashes read as eye liner.** Shorten and recolour them.
- **A hero of no people** (an immortal) has no height of their people's to take: give the model its own `heightM`.

## Before the designer sees it

Every line, on the **final** file, in full-quality pictures. If one fails, fix it first.

- [ ] `check_person.py` passes: bones, movements, no loose points, triangles, size.
- [ ] Beside the peasant and the ranger in the game's light: same size of head and hands, as bright, as detailed.
- [ ] **The preview agrees with the running game.** Lay `company` beside `beside-front`, `beside-dusk` and `beside-night` from `hero-proof.cjs`
      (it photographs a person from a local copy of the game, before anything is pushed): the peasant and the ranger must look the same in both. If they
      do not, fix whichever is wrong before judging anybody. Checked 25 Dec 2026: they agree.
- [ ] At playing distance (`company-far`) you can still tell who it is.
- [ ] Each colour named in the spec, seen in the game's light, is that colour.
- [ ] Face from the front, both sides and three-quarter: eyes level, nothing smeared, the look the spec asks for.
- [ ] Hair from **behind and both sides**: no bald patch, flat sheet, rope or cap edge.
- [ ] Throat and neck closed all round. Chin clear of the collar when kneeling.
- [ ] All seven movements, four moments each, **front and back**: no arm, knee or elbow through the cloth.
- [ ] Kneeling: nothing sunk far under the ground. Boots whole. Hems and edges clean where the spec says so.
- [ ] Side by side with the sheet, view by view: write down what still differs, and say it in the report.

**The pictures to send** (JPG, five at most): in the game's light with company; the figure beside the sheet; the head from
four sides; every movement from behind; before and after, from the second round on. Then two or three lines: what
is right, what is still off, one question.

## Into the game, on the designer's yes

Until then the file waits in `staged/`.

1. Copy it to `assets/models/quaternius-universal-people/<id>.glb`, with a line in that folder's README.
2. `data/components.json personModel.heroes.models.<id>`: `source`, `hair`, and **`carries`** naming anything held.
   A held thing left out of `carries` counts as height: Corin's staff did, and he stood 1.1 m tall instead of 1.7.
3. `data/characters.json`: `figure` = `{"model": "<id>", "held": "staff"}`. No `cloak`, or the game dyes the clothes.
4. `node tools/build-people.mjs`, `node tools/build-data.mjs`, then the checks in `CLAUDE.md`.
5. **Photograph them in the running game**, from the cloud (`tools/nobrowser/README.md`), and look at all 20:
   `xvfb-run -a node tools/nobrowser/hero-proof.cjs <id> <folder>`.
6. Push, wait for the site, and look that it serves the new file. A phone and a real browser are still the designer's to try: say so.

The game looks for some names. A material with `Superhero` or `Regular` in its name is **skin** and is tinted to the
person's people, so paint faces for a plain human tone (#C9A27E). One with `Hair` in it is tinted to their hair colour;
name it anything else (`Corin_Locks`) to keep your own paint.

## What Corin's scripts do not cover yet

Each is new work for the next person who needs it. Put what you learn back on this page.

| Need | Where it stands |
| --- | --- |
| **A woman's body** | Nothing measured. Collar, hood, cloak cut, body shapes, face and scalp tables all need making again from `measure_body.py` |
| **Their own height** | The game sizes a person by their *people* (human 1.7 m). An immortal has no people entry, so they come out 1.7 m. 1.78 or 1.82 m needs a small addition to `loadPerson` / `wearHero` in `docs/js/townlife.js` |
| **A long skirt, gown or tunic skirt** | Hangs from the waist over both legs. Made twice: open at one side (`athena_goddess_cloth.py`), and closed all round with an apron over it (`penelope_cloth.py`). See *A closed skirt, an apron and a shawl* below. In tiers: `ariadne_cloth.py` |
| **Beard and moustache** | Made (`odysseus_head.py`). See *A beard, bare skin and a belted coat* below |
| **Short, wild, thinning or grey hair** | Wild, wavy and streaked grey is made (`odysseus_head.py`). Short or thinning still needs its own hairline and lengths |
| **Plaits, pinned hair** | Made (`athena_goddess_hair.py`). See *Plaits, brows and gowns* below. They ride on the head and do not swing |
| **Bare arms and legs** | Made twice: `athena_goddess_body.py`, and `odysseus_body.py` for a man (open chest, forearms, shins). All bare skin shares one picture, so the arms and legs match |
| **Sandals, bare feet** | Made: laced sandals (`athena_goddess_body.py`), plain bare feet with toes and nails (`odysseus_body.py`) |
| **Fur, goatskin** | A swatch exists (`docs/art/swatches/fur.png`). On a person, try solid tufts at the edge first; cards failed for hair |
| **A pack** | Made (`build_telemachus.py`). See *A pack, a scarf and a cloak over one shoulder* below |
| **Rope belt, pouch, brooch** | A leather belt, a sheathed sword and a coil of rope are made (`build_odysseus.py`), and a round brooch (`build_theseus.py`). Pouch: small and new |
| **A spear or anything longer than a staff** | Works like the staff. Look at its foot against the ground, and at doorways |
| **Dwarf, elf, orc, halfling** | The game reshapes ears, tusks and build on the pack's own face. Not tried on a repainted one |


## Plaits, brows and gowns: what the goddess taught

- **A cap of hair needs relief.** A smooth cap reads as a helmet. Raise and sink the locks from the parting (5 to 16 mm), low at the
  forehead, so light catches every lock. No loose hairs on the crown: they look like sticks.
- **A plait is three thick strands that cross**, not a twisted tube. Start it over the temple, pass close behind the ear, and hang it clear
  of the neck and the collar. Stop above the shoulders, because it moves with the head.
- **Brows: the inner end is never the high one**, or she looks sad. Low inside, highest at two thirds, down a little outside. Paint the hairs
  on the face, and lay a thin strip over them. A thick strip alone looks stuck on.
- **Tired eyes** are often dark lids. Lighten the lids toward the skin and lift the iris a little.
- **A gown that bulges in front** is standing off the knees too far. Let it hang close, and draw the leg under it in (nobody sees it).
- **Pleats that vanish over one shin** are cloth stretched between two legs' weights. Widen the handover from leg to leg, share the cloth
  out evenly along each row, and give it more between the legs.
- **Count the skin that comes through, in every motion**, instead of hunting for it in pictures. Compare the count with the last build.
- **A sleeveless armhole**: the skin in front of the armpit swells when the arm hangs down. Sink it 2 to 3 cm, and look at more than one cut: a round hole tore along the edge, a plain slanted one did not.
- **Look at the shoulder close up inside the game**, not only in Blender. That is where the torn edge showed.

## A beard, bare skin and a belted coat: what Odysseus taught

- **A beard is a shell first, locks second.** Loose locks alone read as fingers or a pine cone. Lay one combed shell over the jaw with a
  ragged lower edge, then about 27 thin locks on it and a moustache of its own. Paint the beard's grey on the skin under it, so no pink
  shows, and stop that paint along the jaw. All of it rides the head alone.
- **Wavy hair**: flat four-sided locks, not round ones, with one to one and a half waves each. A few whole locks grey, not every lock a
  bit grey. Keep the grey close to the brown, or it reads as paint.
- **Bare skin is one piece of work.** Chest, forearms, shins and feet share one picture (`paint_skin`). Arms with a flat colour of their own
  came out brown beside orange legs.
- **Where the chest meets the head**, take the rim from the head's own mesh, slip the chest's top edge just inside it, and give that edge
  **the rim's own weights** (`NECK_K` in `build_odysseus.py`). Weights of its own let the chest through the neck as a dark patch when he
  turned his head, seen only close up in the running game. Leave the baked shade off that hidden edge as well.
- **A coat belted over trousers** has to follow the thighs as fully as the trousers do. Held back even a little, the thigh comes through
  when he jogs, kneels or strikes. Handing over from left leg to right within about 45 mm of the middle keeps the back whole.
- **What hangs over the coat goes where the coat goes.** The rope follows the left thigh; the sheath is half hips, half right thigh,
  the same all along, so it stays straight. Fixed to the hips alone, the coat swallowed both.
- **Cut away what is hidden**: legs above the trouser rolls, arms inside the sleeves, shirt under the coat. Hidden parts are what pokes through.

## A closed skirt, an apron and a shawl: what Penelope taught

- **A closed skirt needs its rule, not the drape alone.** In a full jog the back leg lifts the whole back of the skirt. Give the back
  hem to the leg that lifts (`over_heels`) and hand over from one leg to the other across the middle, then `settle` it.
- **An apron is the skirt once more, a little further out**, with the skirt's own weights. Cloth of its own fought the skirt.
- **The inside of a light apron shows as a cream strip under the hem behind** when she runs. A lining in the gown's blue fixes it:
  the apron's lowest rows again, 0.8 mm further in, facing her legs, in a **one-sided** material (`Penelope_Inside`). Set deeper
  than that, it comes through in front.
- **Where the cloth folds between her legs, small squares turn over**, and there a lining shows its colour in front. `turned` steps
  through the movements, finds those squares and leaves them out of the lining.
- **Blender draws both sides of everything; the game does not.** Without `one_sided` in `preview_person.py` a lining looks like a fault.
- **A neck seam that only shows in the game** is usually the light, not the shape: give the neck's top edge the head's own normals,
  tuck it in fast, and fade the baked shade out before the join.
- **Drawn-back hair** is a cap with long flat waves laid along it, both ends sunk into the cap, whole locks grey, then a bun made of coils,
  then thin curling wisps at the temples, ears and nape. A smooth cap alone read as a swimming cap; lock ends left proud read as horns.
- **A shawl is laid on, not hung.** Cloth hung by the simulation ballooned off the back and gaped at the neck. `Shawl` poses her with her
  arms down, casts it onto the gown, pulls it taut as a string would lie, adds folds running to the knot, and gives it the gown's own
  weights. `clear` then steps through every movement and pushes it out wherever a sleeve shows. Leave out the gown it always hides.
- **An older face is shape first, lines second.** Drop the cheeks and jowls a little, hollow under the cheekbone, sink the eyes, then
  paint soft lines, blush and mottled skin. Full strength read as past seventy, so the lines are eased (`EASE`), and the mouth's corners stay level.

## A pack, a scarf and a cloak over one shoulder: what Telemachus taught

- **A cloak over one shoulder is laid on, not hung**, with the arm down (`Cape`): over the shoulder, a fall in front and a fall behind, then taught to
  the skeleton and cleared in every movement.
- **Cloth must face outward before it is cleared.** `clear` pushes along the cloth's own outside. With its faces turned in, it pushed the cloak
  into him: holes over the arm, and a pack standing 10 cm off his back.
- **Fit a pack to the shirt, not to the cloak**, then flatten the cloak beneath it (`press`). Fitted over the cloak's folds it floats.
- **A pack moves with the back, softly**: shared between the two upper spine bones, so it leans with him and does not cut into his neck in the jog.
- **Straps end inside the pack** and under the scarf. Delete the strap faces the scarf always covers, or specks of leather show through it.
- **Scarf round the neck**: let it out before the chest instead of raising it, or the chin meets it when he kneels or strikes.
- **Where a separate sleeve meets the shirt** the line is ragged close up in the game. A narrow sewn band round the shoulder (`armhole`) covers it.
- **Boots from the pack have loose rings and buckles** at the ankle. Drop those small pieces before lacing a new shaft, or a dark band shows behind.
- **Tousled curls**: thick locks with a short tight wave, laid short of the shoulder. Thin loose ends read as wire.

## A pinned cloak, ringlets and a bare throat: what Theseus taught

- **A cloak pinned at one shoulder is a closed ring**, starting and ending under the brooch (`Mantle`), laid over everything under it, the rolled cuffs too. A
  cuff left out of that list came out through the cloak in the jog.
- **Drop the cloth the cloak always covers** (`covered`), but never within 5 cm of the cloak's edge: closer, he can be seen into.
- **A lining copies its outside** (`turned_up`): each point of the cloth turned up inside the hem takes the weights of the point it lies behind. Weighted by itself it came out through the hem in the walk.
- **Ringlets need a dark scalp.** Tight curls always leave gaps. A cap 8 mm thick in the shadow colour turns the gaps into depth; in the hair's own colour it reads as a bald patch.
- **A bare throat**: the head's neck has an open lower edge. Lay that edge on the chest, then carry it on down out of sight. The line at the base of the neck goes.
- **Follow the neck for the tunic's edge** (`edge`): measure round the throat and lay the collar 5 mm off it. A round guessed at stands off like a bowl.
- **Age is paint.** Fade, dust and a frayed edge go in the picture (`theseus_paint.py`), never in the shape, and have to read at game distance.

## A tiered skirt and long ringlets: what Ariadne taught

- **Tiers are one skirt, drawn five times.** Drape one closed skirt, then lay every tier on it at its own small distance, with the weights of the spot
  it lies on. Five skirts of their own fight each other in the first step.
- **Each tier starts well above the hem that covers it**, and lies closer there than the hem does. Otherwise the lower tier's top edge comes through in the jog.
- **Even out the weights at the front only** (`ease`). A knee then lifts the tiers as one sheet. Done at the back too, it made the jog worse.
- **Measure what comes through before looking.** Count how much of the hidden top of each tier shows in each frame, then look at the worst frames only.
- **Shade can blacken a thin edge.** Where the inside and the outside of a cuff share one bit of paint, the baked shade of the inside darkens what you see. Weaken it there.
- **Ringlets hang in rows**: some outside, some between and under, a few short ones from under the band, all over a dark cloth of hair. Without the cloth, daylight shows through.
- **A pendant's cord hangs straight** from the collar to its ring, a few millimetres off the cloth. Laid along the cloth it sank into it.
- **Skin under cloth goes deeper** just inside the neckline (10 mm), or it comes through where the cloth lies flat.

## How Corin got here

| Round | What it tried | What it taught |
| --- | --- | --- |
| 1 to 3b | Shapes made from the picture, then a carved head, then a wider one | Skip the whole route |
| 4 | A real head grafted on the generated body | Good face; hair a cap, scarf a plate |
| 5 | Rebuilt on `ranger-man` | *Much better*. Colour off, hood lost, boots torn by the triangle limit |
| 6 | Cloth, colour, older face, still under 8,000 triangles | The limit was the problem |
| 7 | Solid hair, soft hood, brighter cloak, 22,600 triangles | Big step up. Arms through the cloak, back of the hair flat |
| 8 | Draped cloak, waves at the back, 29,400 triangles | Approved: *This will do. Put him in* |

Still off, and accepted: his hair is chunkier than the sheet's fine curls, his cloak's patches are smaller, and a bare
forearm shows from behind when an arm is raised.
