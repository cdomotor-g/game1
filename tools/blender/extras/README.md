# The extras: ordinary people for the rooms and the streets

A crowd wants many faces and nobody wants to model thirty heroes. So an **extra** is mixed: a finished person's body and
hands, a face moved gently away from anybody known, a head of hair, some clothes out of the wardrobe, dyed and aged.
Everything comes from the people already in this repository. It draws no picture and spends no credits.

Somebody with a name and a story is not an extra: that is `../characters/README.md`, with a sheet the designer approves.

**Live or not:** `data/components.json personModel.heroes.extras.live`. `?extras=on` shows them on one screen, `?extras=off` hides them.

## Add somebody

```bash
P="python tools/blender/bpy_run.py tools/blender/extras"      # a Python with bpy, numpy and pillow (../characters/README.md, step 1)
$P/mix.py -- --random 6 --seed 40 --outdir /tmp/x             # six nobody wrote; it prints their recipes. Or write one yourself
$P/lineup.py -- --out /tmp/x/look.png /tmp/x/*.glb            # look: also --faces, --turn 180, --clip Walk_Loop --frame 14
# keep one: paste its recipe into recipes.json with an id of its own, then
$P/mix.py -- --only <id>                                      # -> assets/models/extras/<id>.glb, about ten seconds each
python3 tools/blender/extras/enlist.py                        # puts them on the game's lists (components.json)
node tools/build-people.mjs && node tools/build-data.mjs
xvfb-run -a node tools/nobrowser/extras-proof.cjs /tmp/p library each       # and university, and town crew:8 walk:4
```

Look at the back, and at a walk and a sit, before keeping anybody. A new face shows the designer a picture first.

## A recipe (`recipes.json`)

| Word | Says |
| --- | --- |
| `where` | `rooms`, `streets` or both. A child goes on the children's list whatever this says. `ships`, `pirates` and `places` are the crews below: they are never drawn for a street or a room |
| `sex`, `child`, `years`, `height` | the body: `m` or `w`; a child is built to a child's proportions for its years, not shrunk; `height` 1 is the finished body's |
| `build` | `stout`, `belly`, `bust`, `limbs`, `shoulders`: 0 is the finished body, 1 a lot more, -1 a lot less |
| `skin`, `eyes`, `hairColour`, `beardColour`, `grey` (0 to 1) | colours |
| `face` | moves, mostly -1 to 1: `noseLong`, `noseWide`, `noseOut`, `noseHook`, `cheek`, `bones`, `broad`, `long`, `jaw`, `throat`, `lips`, `mouthWide`, `smile`, `brow`, `browUp`, `browThick`, `freckles`, `blush`. `mix` borrows a little of a finished face: past 0.4 it starts to be that hero |
| `lines` | 0 to 1, how lined |
| `hair`, `hairShape`, `beard`, `hat` | `hairs.py` STYLES; `short`, `full`, `long`, `tash`; `straw`, `kerchief`, `cap`, and `sew.py`'s `tricorn`, `peaked`, `kettle` |
| `wears`, `colours` | `wardrobe.py` GARMENTS, inside to outside, and a colour for each slot they name. `weskit`, `jacket`, `coat`, `tabard`, `msash`, `mapron` and `cutlass` are the crews', cut for a man |
| `coat` | `hem` (metres off the ground), `gap` (how far it stands open in front, degrees), `full` (how wide it falls) |
| `stripes` | `to` a colour, `wide` metres apart, `thin` 0 to 1 |
| `facing`, `buttons`, `buttoned` | a coat's turned-back edge in a colour; its buttons; a shirt closed to the neck, in the colour of the slot named |
| `soot`, `patch` | 0 to 1, for a stoker; `l` or `r`, a patch over that eye |
| `seed` | the small unevenness: two people with one seed fade alike |

**Age: Established** for every one of them (`../WEATHERING.md`): faded, dusty at the hem, patched, painted and never shaped. Skin is left alone.

## What an extra is

One mesh, one picture of 1024 pixels, 9,000 to 14,000 triangles, 580 to 740 kB: a fifth of a finished person's file and about half
the triangles, since a crowd is seen a few at a time from across a room. The skeleton is the packs' 65 bones and the seven
movements the game plays, untouched, so everything that moves a person moves them. The one material is called `Extra` and
the game leaves its colours as painted.

| File | Does |
| --- | --- |
| `kit.py` | reads the finished people, cuts and thins a part, packs the picture, writes the file |
| `heads.py`, `hairs.py` | faces; hair and beards |
| `wardrobe.py` | which parts of whose clothes are whole enough to lend, and what may be dyed |
| `sew.py` | what no finished person wears: long sleeves, coat tails, a collar, three hats, an eye patch, a cutlass |
| `low.py` | the light copy of everybody who works aboard or keeps a place, all in one file |
| `mix.py`, `chance.py` | puts one together; draws a recipe by lot |
| `enlist.py`, `lineup.py` | the game's lists; a picture of several |

## In the game

- **Streets** (`docs/js/townlife.js`): a human town's workers are dressed from `extras.streets` by their seed; its children (`extras.young`) play near the hall and are nobody's workers.
- **Rooms** (`docs/js/crowd.js` `pose`): there is no clip for sitting or reading, so the bones are bent once into the poses of
  `data/college.json crowd.poses` and only the neck and a breath move after. The scholar and the copyist (`extras.named`) stand and breathe.
- A file is asked for when its room is first seen. If it is late, or never comes, the code-drawn figure stands in.
- Dwarves, elves, halflings and orcs wear the body they wear out of doors.

## The crews: sailors, pirates and the people of a place

Twenty-four more, made the same way: eight sailors (`crew-…`), eight pirates (`pirate-…`) and eight who keep a place (`folk-…`).
`data/components.json personModel.crews` holds the switch (`live`; `?crews=on` / `off` for one screen), where each one stands and how,
and its `$note` explains every word. `docs/js/crews.js` puts them there. They are looks only: no rule reads them.

```bash
$P/mix.py -- --only crew-bosun && $P/low.py --                # the full one, then everybody's light copies
python3 tools/blender/extras/enlist.py && node tools/build-people.mjs && node tools/build-data.mjs
xvfb-run -a node tools/nobrowser/crews-look.cjs /tmp/p carrion-queen            # one vessel or place in plain light; it warns of feet in the air and people in the gear
xvfb-run -a node tools/nobrowser/crews-proof.cjs /tmp/p ship:carrion-queen      # the same in the running game; also castle, cathedral, observatory, airfield, station; add off
```

- **Aboard**: `vessels.<model id>`, a list. `Crews.board` is called where a vessel puts its model on (`docs/js/vehicleform.js`), so a new model needs only its list.
- **Ashore**: `places.<name>`, stood by `Crews.place(THREE, parent, name)` in the parent's own frame.
- **Near** (`nearM`) they are the full people, never more than `most` at once; farther off a whole company is one mesh and one draw; past `lowM` nobody.
- Whoever stands where the player steers from is marked `helm: true` and steps back while they drive.
- A pirate anywhere else is one more list: `Crews.stand(THREE, parent, [{ who: 'extra-pirate-captain', at: [0, 0, 0], yaw: 0, do: 'fold' }], { key: 'a name of its own' })`.

## Traps

- A hero's clothes were cut away under what they wore over them. Only parts that are whole on their own are in the wardrobe; add one, and look under the arms and at the back.
- No hero's own mark goes in: the gold band, the meander hem, the red fringed shawl, the thread, the swords.
- A cloak and bent elbows do not agree: a walking arm comes through. The pilgrim is kept indoors for that.
- Long hair over a shawl or a hood goes through it. `bun`, `crown` and `crop` are safe under anything.
