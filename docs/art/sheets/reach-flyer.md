# Reach Flyer (VEH-01): look sheet and spec

![Front, right side and back of the Reach Flyer](reach-flyer.png)

Drawn 23 Dec 2026 with Krea 3 (ElevenLabs), first drawing, from its own card plate (`docs/art/renders/vehicle-veh-01.png`). Left to right: front, right side, back.

**Status: approved by the designer, 24 Dec 2026.**

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | An express steam locomotive (4-6-0: per side, front to back, 2 small bogie wheels and 3 big drivers) with its tender, coupled to nothing else. Rails under it, no ground patch. |
| Size | Gauge 1.435 m. Engine and tender about 14 m long, 3.6 m to the chimney top. Driving wheels 1.7 m across (taller than a man's chest), leading bogie wheels 0.8 m, tender wheels 0.9 m. |
| Boiler | Long black boiler with a polished brass steam dome, sand dome and a whistle dome in a row; a tall straight chimney with a small spark-arrester lip; a headlamp lantern on the smokebox front. |
| Cab | Open-sided timber cab with a slim roof, rust red panels, brass bell on the boiler ahead of it. |
| Frames | Rust red frames and cylinders, brass rails along the running board, a cowcatcher at the front. |
| Tender | Rust red tender, boarded coal top, brass edge rail. |
| Left side | Plain mirror of the right: rods, wheels, running board. |
| Back | Tender's rear: buffer beam, coupling, two lamps, a ladder. |
| Materials | Swatches in `docs/art/swatches/`: `iron` (boiler, wheels), `timber` (cab, tender boards), brass and rust paint tinted from the palette `docs/art/palettes/reach-flyer.json`. |

## Slips in the sheet (the spec wins)

1. **Wheels**: the plate and the sheet show two bogie wheels and three big driving wheels a side (counted per side, front to back, engine only), not the 4-4-0 the spec first said; corrected above to 4-6-0. Blender follows the sheet: three coupled drivers 1.7 m across, two bogie wheels 0.8 m.
2. **Tender**: drawn short and boxy, about a third of the engine's length; Blender makes it 4.5 m, a boarded coal top with a rear ladder.
3. **Front**: the cowcatcher is drawn as a slatted grille; the spec's two cylinders are hidden behind it. Blender adds them.
4. **Back**: the tender's rear shows two lamps and a ladder as the spec says; the chimney is seen above the cab roof.

## Not in this model

The two coaches on the plate are a separate piece (`vehicle:reach-flyer-coach`), later.
