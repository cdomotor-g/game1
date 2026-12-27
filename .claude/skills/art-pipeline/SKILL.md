---
name: art-pipeline
description: Take a batch of buildings, creatures (monsters), people (heroes, villagers) or vehicles from look sheet to a Blender model in the game - sheet, swatches, palette, brief, Blender, previews, checks, push - stopping for the designer twice per batch (the sheets, then the built models). Use when asked to run the art pipeline, make look sheets or models for a batch, or build a named building, monster, person or vehicle in Blender.
argument-hint: <batch name> <id> [<id> ...]   e.g.  monsters-2 barrow-troll ash-drake  |  batch-14 sand-pit mine oil-derrick
---

You are the designer's hands on one **art batch** in this repository: a few buildings,
creatures, people or vehicles taken together from look sheet to a model standing in the game.
The method is written down already and binding; this skill only puts it in order and
says where to stop. Read what each step names; do not restate it to the designer.

| Read | For |
| --- | --- |
| `docs/art/LOOK.md` | the look of every building, and *The look sheet is the master* |
| `tools/blender/GUIDE.md` | how a building is modelled, its previews, swatches, putting it in the game |
| `tools/blender/monsters/README.md` | how a creature is modelled on its pack skeleton |
| `tools/blender/vehicles/README.md` | how a vehicle is built from named pieces |
| `tools/blender/characters/README.md` | how a person is made, from the body to the running game, and the checklist before Stop B |
| `tools/plants/README.md` | how a plant is made, from the sheet to a wood in the game, and the checklist before Stop B |
| `docs/art/swatches/README.md` | every swatch, and how a new one is drawn and fixed |
| `prompts.md` (beside this file) | the picture prompts, settings and what each costs |

## Every batch starts in a fresh session

Run each batch, or each job within one (a re-do, a round 2), in a **fresh Claude Code
session** on SilverDell (the `github` folder), never in a long-running one. A long
session re-reads its whole history on every turn, which costs far more than starting
clean. A fresh session needs nothing carried over: the repository, the batch log and
`tools/art-pipeline.mjs` already say where the batch stands. When this run stops for the
designer, finish the session; the next step starts a new one with this skill.

**A person is the exception to SilverDell**: they are built in a cloud session (`tools/blender/bpy_run.py`), no PC needed.
Still a fresh session per person.

## 0. Where the batch stands

```bash
git pull --rebase origin main
node tools/art-pipeline.mjs <id> [<id> ...]
```

It works out each item's next step from the repository, so it is the only thing that
knows where this run starts. Then open the batch log, `docs/art/batches/<batch>.md`
(make it from `docs/art/batches/README.md` if it is not there). The log holds what the
repository cannot: the designer's word on the built models, and the credits spent.

Run every item to the same stop, then stop for the whole batch. An item already past a
stop (its sheet approved, say) goes on to the next one without waiting for the others.

## 1. Pictures need ElevenLabs - check first, spend visibly

Sheets, swatches and any new card are drawn through the **ElevenLabs connector**, with
the model `prompts.md` names for each kind.

**Five rules for every picture job** (the designer, 27 Dec 2026: *"Make these the rule"*).
They hold for every picture drawn on ElevenLabs credits, in this skill or outside it:

1. **Describe the style in words.** Paste the style line in `prompts.md`; attach no style
   picture. Attach one only for a **fix**, or where the thing must match **its own** sheet,
   card or plate. One reference makes a picture cost two to four times as much.
2. **Building cards at 1K, not 2K, with the building drawn larger.** The card is cut to a
   hexagon and the bare ground round it is paid for and cut off, so the building fills the
   safe box right up to its edges. `prompts.md`, *Card*, says how large that is for each
   shape, and which shapes need more pixels than Krea's 1K gives.
3. **Three, then stop.** In each job, draw no more than three pictures of a kind, show them,
   and get the designer's OK before drawing the rest.
4. **Prompts of about 80 words that say what is there**, with the few details that matter.
   A fix says what to keep and what to change, one change at a time.
5. **A credit cap for each job, set before the first picture**, and **15,000 credits kept in
   reserve**. Every channel draws on the one balance. Where a job would take the balance
   below 15,000, ask the designer first. The cap goes in the batch log; a job that reaches
   it stops and says so.

**Not tested yet:** no picture has been drawn from the style line alone, so the first three
pictures of the next job are that test. Compare them with landed plates before going on.
**The balance was 814 credits on 27 Dec 2026** and refills on 20 January, so until then
every job is under the reserve and asks first.

Before anything is drawn:

1. Look for its tools (ToolSearch for `creative_generate_image`; the name may start
   `mcp__claude_ai_ElevenLabs__` or `mcp__ElevenLabs__`). Call its account-usage tool
   if there is one and note the credits left, then set the job's cap (rule 5): the
   estimate for every picture, plus one redraw in eight.
2. **No connector, or it refuses: stop.** Write in the batch log and in the reply that
   pictures need the ElevenLabs connector on this PC (claude.ai connectors in Claude
   Code, or an ElevenLabs API key set up on the PC by the designer). Never make up a
   key, never look for one in files, never draw with another service. A batch whose
   sheets are all approved can still go on to Blender.
3. **Before several images, call with `estimate_only: true`** and put the estimate in
   the reply before generating. One generation per picture; never repeat a call to
   retry, because each call is charged. A sheet the designer turns down is redrawn only
   on their word.
4. Write every generation into the log's *Credits* table (what, credits, US cents at
   1,000 credits = about 18 US cents) and give the batch total at every stop.
5. **Where rule 1 allows a reference, one already on `main` goes by its public address**, with
   `creative_attach_reference_file` (`url`, plus the batch's `flow_id`), e.g.
   `https://raw.githubusercontent.com/cdomotor-g/game1/main/docs/art/renders/<plate>.png`.
   Never `creative_create_asset_upload`: it sends a file from this PC to an outside
   service, which Auto mode's permission check refuses. A picture not yet on `main` is
   committed and pushed first. If the address route is refused too, stop and report the
   refusal's exact reason.
6. Save each picture outside the repository first (`%TEMP%\art-pipeline\` or
   `/tmp/art-pipeline/`), look at it yourself, then copy it into place.

## 2. The sheet (per item) - then STOP A

**Building or vehicle.** Write the spec (`docs/art/sheets/<id>.md`, laid out like
`clay-pit.md`: Status line, Spec table, Slips) and draw the sheet with the
*Building sheet* prompt in `prompts.md`, 21:9 1K. The one reference is the item's own
landed card plate where it has one (`docs/art/renders/tile-<id>.png`; LOOK.md: a thing
that already has an approved card uses its card as the sheet's reference). An item with no
card gets none: the words carry the style and the three-view layout. A
building's spec takes its hall size, door and tile from its built model
(`data/buildings.json model`, `node tools/tile-envelope.mjs <id>`), because the model
will be built to them.

**Creature.** Same, as `docs/art/sheets/monster-<id>.md`, *Creature sheet* prompt,
16:9 1K, the monster's own plate (`docs/book/art/monster-<id>.jpg`) as the reference; none
where it has no plate.

**Person.** Same, as `docs/art/sheets/character-<id>.md`, 16:9 1K, laid out like
`character-corin-vale.md`, their own card plate as the reference. The spec also says which body they
start from, their height, how each loose piece moves, and what differs from Corin.

**More than three sheets in the batch: draw three, go to STOP A with those, and draw the
rest once the designer has said yes** (rule 3).

Write the slips you can see into the spec (the spec wins over the picture). Leave the
Status line as `**Status: waiting for the designer.**` Commit the sheets and specs the
day they are drawn, push, and make one contact strip of the batch's sheets
(`docs/art/batches/<batch>-sheets.png`, the sheets side by side, under 1.5 MB).

**STOP A.** Reply with the strip, one line per item (what it is, any slip), the credits
spent, and one question: are the sheets right? Then end the turn. On the designer's
word, set each Status line to `**Status: approved by the designer, <date>.**` (or
redraw what they turned down) and note it in the log.

## 3. Card - only where none is landed

A building with a landed card keeps it. Where an item has no card, draw it from the
approved sheet with the *Card* prompt in `prompts.md` (1K, the approved sheet as the only
reference; the aspect its brief in `docs/art/prompts/` says) and land it with `node tools/ship-art.mjs <plate-id> <file>`
- never `git add` a plate. Its framing entry goes in `docs/art/framing.json` in the
same commit. Cards are shown at Stop B with the models; a batch with more than three to draw
shows the first three and waits for the OK (rule 3).

Never draw a card back. A new deck gives its `back` a word, a motif and an ink, and
`tools/build-cards.mjs` draws the one standard back (`docs/art/06-components.md`, *Card backs*).

## 4. Swatches, palette, brief (per item, no stop)

- **Swatches.** Use the 21 in `docs/art/swatches/` wherever one fits. A material none
  of them covers gets a new swatch (*Swatch* prompt, 1:1 1K, no reference but a monster's own plate), fixed with
  `python tools/blender/swatch_tile.py`, offset-tested (four copies edge to edge, look
  at the corner), added to the README with its average colour. New swatches are shown
  at Stop B.
- **Palette.** Boxes in `docs/art/palettes/regions.json`, then
  `python tools/blender/sheet_palette.py <id>`.
- **Brief.** One brief for the batch in `tools/blender/briefs/`, from `TEMPLATE.md`
  (buildings: the *Fit first* table comes first) or the creature/vehicle brief before
  it. Commit and push sheets' palettes and the brief before modelling.

## 5. Blender (per item)

Build exactly as the guide for its kind says: one item at a time, one 1024 px atlas,
at most two materials, never BLEND. Limits: a building under 1 MB with walls at least
97% of its hall either way; a creature under 8,000 triangles and 1.5 MB on its pack's
own skeleton with every clip kept; a person 20,000 to 33,000 triangles and about 2 MB, all
65 bones and seven clips (`check_person.py`); a vehicle under 10,000 triangles and 1 MB in named
pieces. **Darkness check** against the sheet before export (painted swatches come out
pale), and glows strong. Take the previews the guide lists for that kind, then:

```bash
python tools/blender/contact_sheet.py <id>              # building
python tools/blender/contact_sheet.py --monster <id>    # creature
```

(a person: `preview_person.py`, then the guide's own checklist and picture set; vehicles: the contact sheet in `tools/blender/vehicles/previews/`). Look at every
preview yourself and fix what is wrong before anyone else sees it. Commit the script,
the model and the previews; push.

**A building also gets its printable STL, and it is not finished without it.** After the
contact sheet, make it from the Blender model:

```bash
blender --background --python tools/blender/print_solid.py -- <id> --report docs/models/buildings/blender/<id>.report.json
```

The script's own checks must pass (`PRINT_REPORT` says `ok`: one watertight piece, on the
tile, nothing in mid-air). Then `print_sheet.py` + `print_sheet_compose.py` make
`docs/models/buildings/blender/<id>-sheet.jpg`: **game model, old STL, new STL,
close-ups of anything special**. Look at it yourself. **Say whether the building needs
its own `OVERRIDES` entry** in `print_solid.py` (a long outside stair, an open undercroft
or arcade, eaves over the notch, stilts) and what it does. Interiors never go into an
STL. `tools/blender/GUIDE.md`, *The printable STL*, has the detail.

**Until it is wired in, a model waits in `staged/`**: `tools/blender/staged/`,
`tools/blender/monsters/staged/`, `tools/blender/characters/staged/` or `tools/blender/vehicles/staged/`, never in
`docs/world/models/`. A file there that no `components.json` entry names fails
`build-animals --check`, which the site's deploy runs. At wire-in, the script writes
it to `docs/world/models/` and the entry goes in with it, in one commit.
`tools/art-pipeline.mjs` counts a staged model as built.

## 6. STOP B - the models

Reply with each item's contact sheet **and, for a building, its print sheet** (paths and
pictures; whether it passed the print checks; whether it has an `OVERRIDES` entry), new swatches and any new card, one line each on what to look at, triangles
and file size, the batch's credits, and one question: are the models right to go in
the game? Note the stop in the log and end the turn. Nothing is wired in before the
designer says yes.

## 7. Wire in (on the designer's yes)

As the guide for the kind says (*Putting it in the game*): a building's `hero` in
`data/buildings.json` plus `components.json buildingModel.heroes.models`; a creature's
`figure.hero` plus `animalModel.heroes.models`; a person as their guide's *Into the game* says; a vehicle's look `hero` plus
`vehicleModel.heroes`. Move the model out of `staged/` (run its script again), move a building's approved STL
over `docs/models/buildings/<id>.stl` (`build-models` keeps it), then the checks below, the proofs that need Chromium where the
PC has it, commit, `git pull --rebase origin main`, push, and mark the item wired in
the log. Report in two lines with the proof picture.

## Checks before every push

```bash
node tools/art-pipeline.mjs <ids>
node tools/validate-data.mjs
node tools/build-data.mjs
node tools/build-models.mjs        # buildings
node tools/build-animals.mjs --check   # creatures
node tools/build-people.mjs --check    # people
node tools/check-vehicles.mjs      # vehicles
node tools/check-world.mjs
node tools/validate-art.mjs
```

and after wiring in: `node tools/sculpt-proof.mjs`, `node tools/monster-proof.mjs`,
`xvfb-run -a node tools/nobrowser/hero-proof.cjs <id> <folder>` (a person; needs no browser) or
`node tools/vehicle-proof.mjs`. A check that cannot run here (no Chromium) is said so in
the report, never skipped quietly.

## Reports

Short and visual: the picture first, then a line per item, then the credits, then the
one question. Every stop ends with previews the designer can see without looking for
them - attach them, or name their paths in the repository when the reply cannot carry a
picture. Push to `main` after every commit (`git pull --rebase origin main` first).
Never write a model name into a commit beyond its attribution line.
