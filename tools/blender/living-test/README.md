# Living-being method test (24 Dec 2026)

Four free ways to model a living being, tried on the Barrow Troll (reference `docs/art/sheets/monster-barrow-troll.png`) and on a villager
(reference `docs/art/sheets/character-corin-vale.png`, the approved Corin Vale look sheet; there is no approved townsperson sheet). Nothing is wired
into the game. Test models wait in `tools/blender/monsters/staged/living-test-troll-*.glb` and `tools/blender/characters/staged/living-test-villager-*.glb`.
Contact sheets: `tools/blender/monsters/previews/living-test-{troll,villager}-contact-sheet.png`. Batch log: `docs/art/batches/living-test.md`.

| Method | Scripts | Run with |
| --- | --- | --- |
| 1 MPFB base body | `m1_troll.py`, `m1_villager.py`, `lib_mpfb.py` | Blender 5.3.1 with the MPFB 2 extension and the MakeHuman system assets |
| 2 Colab image-to-3D | `colab_image_to_3d.ipynb`, `inputs/*-front-grey.png` | Google Colab, free T4 (the designer's sign-in) |
| 3 TripoSR on CPU | `make_inputs.py` (cutouts), `finish_obj.py` (cleanup) | the `tripo-env` venv outside the repo, TripoSR `run.py --device cpu` |
| 4 Blender sculpt | `sdf_troll.py`, `sdf_villager.py`, `sculpt_step.sh`, `sculpt_step_v.sh`, `finish_obj.py` | venv python (scikit-image) then Blender |

Shared: `render6.py` (six lit angles), `strip6.py`, `contact_sheet.py`, `lib_finish.py`, `pal_pull.py` (pull an atlas to the sheet's colours).
Not here: TripoSR's `isosurface.py` was patched on the PC to use scikit-image marching cubes (no C++ compiler); transformers pinned to 4.46.3.

Colab files: put what the notebook downloads (a zip) into `tools/blender/living-test/colab-out/`, then run
`finish_obj.py` on each GLB/OBJ (Hunyuan gives a shape without colour; project the sheet's colour in Blender, or run its texture stage).

Licences: MPFB code GPL-3.0, MakeHuman system assets CC0; TripoSR MIT (weights `stabilityai/TripoSR` MIT); Hunyuan3D-2 mini Tencent Hunyuan 3D 2.0
Community License (not licensed in the EU, UK or South Korea); TRELLIS MIT; rembg MIT with u2net weights Apache-2.0; Quaternius packs CC0 (none used).
