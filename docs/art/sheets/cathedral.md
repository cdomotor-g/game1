# Cathedral: look sheet and spec

![West front, south side and east end of the cathedral](cathedral.png)

Drawn 21 Dec 2026 with Krea 3 (ElevenLabs), from the written spec below, with the approved
bakery sheet as the layout reference and the timber house plate as the style reference.
Left to right: west front, right (south) side, east end. First try.

**Status: approved by the designer, 21 Dec 2026.** The organ's design spec is `tools/organ/README.md`.

A new building. Non-denominational: no cross, crucifix, figure or religious sign anywhere,
inside or out.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A long Gothic church: a high nave with lower side aisles, a transept crossing it two thirds of the way along, a rounded east end (apse) with low rounded chapels round its foot, two square west towers and a slim lantern tower over the crossing. |
| Door | West gable end, centred between the towers. A great pointed-arch double door of dark oak with iron hinges, in a deep archway of plain stone mouldings, up two broad steps. |
| West front | A huge round rose window of geometric coloured glass above the door; a small round window in the gable's peak; tall narrow pointed windows up each tower. |
| Towers | Two square west towers rising well above the nave roof, with tall slender stone spires and pinnacles at their corners, ending in plain stone points. The crossing tower is slimmer, open-arched, with its own slim spire. |
| Long sides | Tall pointed coloured windows in the nave's upper wall, smaller ones in the aisle below; buttresses between the bays and flying buttresses over the aisle roof. |
| Transept | Each arm stands out with its own gable end, a tall pair of pointed windows and a smaller rose window above. The **south arm holds the second organ** in a gallery. |
| East end | The apse, ringed by tall pointed coloured windows and buttresses, with low rounded chapels round its foot. |
| Inside (not on the sheet) | Ribbed stone vault; the **great organ** in a west gallery over the door, its case filling the wall under the rose window; the **bellows room** in the base of the north-west tower, through a low oak door, with a stair up to the gallery behind the pipes. |
| Glass | Geometric only: circles, petals, stars and lattices in deep blue, red, gold and green. No pictures in the glass. |
| Roof | Steep, dull grey lead sheet. |
| Materials | Swatches `stone` (pale honey limestone, fine joints), `end grain` / oak for doors. Lead and glass have no swatch yet: base colours from the palette. |

## Slips in the sheet (the spec wins)

1. **Steps**: the door stands at ground level; it is up two broad steps.
2. **Side view**: only one west tower shows clearly; the second stands right behind it, which is correct for a side view.
3. **East end**: the crossing tower is hidden behind the apse roof; it rises above it.

## Where the built model differs

The Blender model is `docs/world/models/buildings/cathedral-stone.glb`, built by `tools/blender/build_cathedral.py` (21 Dec 2026).
It is **exterior only**: the vault, the two organ cases and the bellows room (the spec's *Inside* row) are not modelled yet.
It is not in `data/buildings.json` or `components.json`, so nothing in the game wears it. Its size, tile and holdings are still to
be set there before it is wired in; the model is about 24 m across the body and 28 m across the transept, 33 m long, with the
west spires 31 m high (the numbers are at the top of the script).

Where it differs from the sheet: the stone is the library's `stone` swatch, which is rubble-like and has bolder joints than the
sheet's fine ashlar; the lead roof is a generated slate pattern tinted grey (no lead swatch yet); the flying buttresses are plain
sloping stone arms, not arches; the transept windows are lancets with a rose, not true tracery; a ring of three chapels
rounds the apse foot and a six-sided ambulatory runs round it. No cross, figure or religious sign anywhere.

## The inside (built 21 Dec 2026)

`docs/world/models/buildings/cathedral-interior.glb`, built by `tools/blender/build_cathedral_interior.py` (previews in
`docs/world/models/buildings/previews/cathedral-interior-*.png`). A separate model from the exterior; the exterior file is unchanged.
Not in `data/buildings.json` or `components.json`, so nothing wears it yet.

It imports the exterior script's plan numbers and window pieces, so it fits wall for wall. The exterior's walls have no thickness, so the
inside has its own inner faces **0.8 m** inside the outer ones (nave clear half width 2.7, aisle clear x 3.5 to 6.2, transept y 0.8 to 6.2),
except the north-west tower base, whose walls are **0.5 m** so the bellows room is 3.4 m square. Blender -X is north and +X is south
(facing east, along +Y, north is on the left), checked against the exterior: the bellows room is in the tower at x -7.0 to -2.6, the
transept organ in the +X arm.

- **Vault**: pointed ribbed vault over the nave (springing 6.0 m, crown 12.5 m, 3 m under the ridge), lower ribbed vaults over every aisle
  bay, a cross vault over the crossing with a round opening up into the lantern, ribbed vaults over both transept arms and the apse; nave
  arcade of piers and pointed arches; plain stone floor; a plain stone table at the east end with nothing on it.
- **Great organ**: stone gallery over the west door (floor 6.4 m) on a pointed arch, dark oak case with two tall pipe towers and flats
  between, 32 front pipes `pipe_great_000` to `031` by pitch (000 longest, at the north edge; 001 the south edge; pitch rises toward the
  middle), each its own object with a child empty `pipe_great_NNN_mouth`; back ranks as one object; console, bench and pedalboard;
  a walkway behind the pipes.
- **Transept organ**: gallery (floor 2.6 m) and smaller case of the same make on the south arm's east wall, facing west, 20 front pipes
  `pipe_transept_000` to `019`, a stair up from the arm floor. (It stands there, not on the arm's end wall, so it faces the great organ's
  side of the building and leaves the end wall's two lancets and rose in view.)
- **Bellows room** (north-west tower base): low oak door from the north aisle, three wedge bellows with stone weights on the lids
  (`bellows_lid_0..2`, pivoting at their hinge), a long pumping lever and a worn board for the pumper, a board wind trunk up the corner and
  through the wall into the gallery, a spiral stair up to the gallery behind the pipes, a lamp.
- **Empties**: `seat_great`, `seat_transept`, `pumper_bellows`.
- **Glass** seen from inside matches the exterior's colours and places (the apse's come from re-running the exterior build's own draws).
- Not modelled: the ambulatory and the three apse chapels (closed behind the apse wall), the gable-peak disc window (above the vault), the
  tower belfry stages above the bellows room's ceiling.
