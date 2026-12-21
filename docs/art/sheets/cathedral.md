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
