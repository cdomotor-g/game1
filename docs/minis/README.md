# Miniatures

3D-printable figures of the characters on the cards. Each one comes as an STL
file (the standard 3D-print file: a closed surface made of triangles). Open it
in your printer's slicer, the program that cuts a model into printable layers.

| File | Who | Pose | Size | Resin |
|---|---|---|---|---|
| `corin-vale-milestone.stl` | Corin Vale, CHR-01 | Boot up on a milestone, lacing it, as on his card | 25 × 25 × 37 mm | about 2.7 ml |
| `corin-vale-road.stl` | Corin Vale, CHR-01 | Mid-stride on the road, staff in hand, cloak blowing back | 25 × 25 × 36 mm | about 2.5 ml |
| `athena-doorway.stl` | Athena, CHR-21, disguised as old Mentor | Leaning in a stone doorway, ankles crossed, staff in hand, a swallow on the stone above. **Needs no supports.** | 25 × 25 × 35 mm | about 3.2 ml |

All are at **32 mm scale**: a figure stands about 32 mm from the soles to the
top of the head, on a **25 mm round base** with the name cut round the front.
Every figure is solid, with no hollow inside, so no resin gets trapped.

## Printing

- **Athena needs no supports at all.** Stand her upright, base flat on the
  build plate, and print. Nothing on her starts in mid-air: see *Printing with
  no supports* below for how that was done and how it is checked.
- **A resin printer is best.** The face, the laces and the lettering are
  between 0.1 and 0.3 mm deep, which a resin printer holds and a filament
  printer mostly smooths over.
- **Stand it upright, with the base flat on the build plate.** That was the
  best of the three ways checked (upright, tipped back 30°, and tipped back
  45°): it has the least surface hanging over thin air.
- **Supports (Corin only):** let the slicer auto-support it on a light setting. The places
  that need them are under the arms, under the cloak's hem, under the satchel
  and under the chin. On the milestone pose, add a few under the raised knee.
- **Filament (FDM) printers:** use a 0.2 mm nozzle if you have one, with
  0.08 mm layers and tree supports. With a 0.4 mm nozzle it still prints, but
  softly, and the staff (1.4 mm thick) needs a slow outer wall.
- **Scaling:** for 28 mm scale, print at 88%. For a 54 mm display piece,
  print at 170%. Nothing gets too thin to print at 88%.

Checked on every build: each file is one closed, watertight solid (manifold3d
accepts it) with no loose pieces, nothing thinner than 0.6 mm sticks out from
the body, and it has about 300,000 triangles.

## Printing with no supports

A support is a thin stick the printer adds under any part that would
otherwise start in mid-air. Supports leave marks, take time to clip off and
can snap a fine part. Corin prints fine with them, but the check below finds
32 places in his milestone pose (and 60 in the road pose) where the printer
starts a new bit of him in mid-air. Athena has none. These are the rules she
was built by. Use them for every new figure.

**The one idea.** A printer builds a figure in thin layers from the base up.
Each layer must stand on the one below. It may stick out a little past it,
up to a slope of **45 degrees from upright**, but no more. So, reading any
part of the figure from the bottom up, it must *grow out of* something below
it. Nothing may hang down to a point, and no flat surface may face the floor
in mid-air.

**Change the pose and the costume, not the character.** Each rule below is a
small change from the card art that a player won't miss.

1. **Run the cloak, cape, robe or skirt to the ground.** This is the biggest
   single win. Cloth that reaches the base is a wall standing on the base, and
   everything under it is held up. Corin's cloak stops above his boots, so its
   hem hangs in the air all the way round. Athena's reaches the earth.
2. **Let cloth fall open below the waist, not above.** If a cloak's front edge
   moves round the body, it should open further as it goes *down*: each layer
   of the edge then stands on the one below. An edge that opens going up hangs
   over nothing.
3. **Arms down, or rising steeply to something held up.** An arm held out level
   is a beam in the air. An arm is fine if, from the bottom up, it grows out of
   the body or out of a thing standing on the ground:
   - a hand on a staff whose foot is on the base, with the forearm rising
     *at least 45 degrees* from the elbow to the hand (Athena's rises 49; the
     script prints this);
   - the elbow, which is then the lowest point of the arm, pressed into the
     body or the cloak;
   - an arm that would cross the body level (Corin's lacing hands, Mentor's
     right arm on the card) goes **under the cloak** instead.
4. **Nothing hangs under the head.** A beard fills the space under the chin.
   A hood or a collar fills it under the back of the head. With neither, tilt
   the head down a little and let the jaw blend into the neck.
5. **Every layer of cloth ends underneath in a slope, never a step.** A belt,
   a cuff, a hem, a cowl, a rag binding: where its lower edge meets the body
   it tapers in at 45 degrees. `lay()` in `sdf.py` does this for you.
6. **A hem is hung from the legs.** A knee-length tunic has an underside.
   Make it lowest where it touches each leg and rising at 45 degrees in every
   direction from there: out to the hem, and in between the legs. Ragged edges
   are nicks cut *up* into the cloth, never teeth hanging down, because every
   hanging tooth is a point in mid-air.
7. **Feet stand in the earth.** Sink each boot a few tenths of a millimetre into
   the ground, so the base fills under the curve of the toe. A raised foot
   stands on its toe, at a slope steeper than 45 degrees, rather than lifted
   clear.
8. **Props rise from the base.** A staff stands on the ground. A wall, a post or
   a stone is a column from the base up. Anything on top of it, like
   Athena's swallow, is crouched low on its top surface, not perched over the
   edge. A knot or knob on a staff is a long swelling, not a ball.
9. **No lintels, no ledges, no arches.** A doorway's top beam or an arm of a
   sign is a ceiling in the air. Leave it out, or make it a pointed arch
   steeper than 45 degrees.
10. **Cut lines are V-shaped.** Lettering, stone joints and grooves are cut as a
    V, so the top of each cut is a slope and not a tiny ceiling.
    `engrave_wall(..., vee=True)` does it for the name round the base.
11. **Pebbles and grass sit low.** A pebble is sunk to its widest point. A blade
    of grass leans less than 45 degrees off upright.

**How it is checked.** Every build reads the finished solid layer by layer,
the way the printer will (`support_report()` in `sdf.py`). It reports:

- **islands**: a piece of a layer that touches nothing in the layer below,
  so the printer would start it in mid-air. A figure built as no-supports
  (`supportless=True`) **fails the build** if it has even one.
- **overhangs**: solid that sticks out past the 45 degree line. Tiny ones,
  like an eyebrow or the top of a cut letter, print fine. Anything over
  0.3 mm² is listed with where it is, so it can be fixed.

Athena: 0 islands, no overhang over 0.3 mm², about 9 mm² of tiny ones in
total. Corin, milestone: 32 islands, 15 overhangs over 0.3 mm². Corin, road:
60 islands, 28 overhangs over 0.3 mm².

## How they are made

They are not hand-sculpted. Each figure is a short script in
`tools/minis/` that builds the body out of rounded shapes (bones, cloth,
boots, hair) blended together. The script is read off the card's plate in
`docs/art/renders/`. `tools/minis/sdf.py` is the shared kit: the shapes, the
meshing, the print checks, the proof photographs and `build()`, which runs
the whole thing for one figure. Start a new figure from `athena.py`, which
follows the no-supports rules, rather than from `corin-vale.py`, which
doesn't.

```bash
pip install numpy scipy scikit-image trimesh fast-simplification manifold3d pillow
python3 tools/minis/corin-vale.py            # both poses, about 3 minutes
python3 tools/minis/corin-vale.py --draft    # quick and coarse, for posing
python3 tools/minis/athena.py                # about 2 minutes; fails if she would need a support
python3 tools/minis/athena.py --draft        # quick and coarse, for posing
```

A build writes the STLs here and a proof sheet of each, photographed from six
sides with a 10 mm ruler, to `docs/minis/proof/`. That folder is git-ignored,
because a proof is a photograph of the piece, not the piece. To change a pose,
move a joint in `pose_milestone()` or `pose_road()` (or in `joints()` for
Athena). Elbows and knees are worked out from the hand and foot positions.
