# living-test: four free ways to model a living being

Kind: method test, not a batch of the pipeline. Run 24 Dec 2026 on SilverDell. Subjects: the Barrow Troll (`docs/art/sheets/monster-barrow-troll.png`) and
a villager (reference: Corin Vale, `docs/art/sheets/character-corin-vale.png`; no approved townsperson sheet exists). No paid service, no new account,
nothing wired into the game, no credits spent (ElevenLabs not used). Earlier tries not repeated: round 1 (sculpt A and TRELLIS v1 at 12 steps), round 2
(A2), round 3 (Hugging Face spaces refused by the anonymous ZeroGPU quota). See `monsters-2.md` and `troll-round3-brief.md`.

| Stop | Date | Designer's word |
| --- | --- | --- |
| Test models and contact sheets | 24 Dec 2026 | waiting for the designer's pick |

## Results (honest ranking, both subjects)

| Method | Troll | Villager | Triangles / size | Time | Rig |
| --- | --- | --- | --- | --- | --- |
| 3 TripoSR on this PC's CPU | **1st.** Face, brow, brooch, hunch and the root-matted back all read; back is a fur comb, paler than the sheet, hands blobby | **1st for the front only.** Reads as Corin; sides and back near black, face a smear | 7,295 / 0.58 MB; 8,989 / 0.46 MB | 4 min and 3 min of CPU, about 1 min cleanup | none yet |
| 1 MPFB base body | 2nd. Right mass, rig kept, but a human face and smooth skin | 2nd. Clean, rigged, plain | 7,598 / 0.44 MB; 29,176 / 1.0 MB (not yet cut down) | about 2 min per build run, many tuning runs | MPFB `game_engine` rig |
| 4 Blender sculpt (6-angle loop) | 3rd. Hulking silhouette, lumpy clay golem, crude face | 3rd. Right colours and kit, faceless mannequin | 7,597 / 0.43 MB; 9,000 / 0.36 MB | about 5 s per step, many tuning runs | none |
| 2 Colab image-to-3D | not run: needs the designer's Google sign-in | not run | | | |

The sculpt was rendered from six angles and held against the sheet after every step (troll: 4 steps, villager: 3), strips in
`tools/blender/monsters/previews/living-test/steps/`. What the loop caught: arms and hands melting into the torso (join radius too soft), a head
too small for the sheet's 0.57 m, and face features buried inside the skull.

None of the four has the people skeleton or its clips yet; rigging and retargeting is a second job whichever method is picked (MPFB's rig is the
nearest start, TripoSR output would be skinned to the Quaternius people skeleton the way `build_barrow_troll_b.py` did it).

## Licences

- MPFB 2.0.18 (Blender extension): code GPL-3.0; the models it makes carry the add-on's asset licences. MakeHuman system assets pack: CC0.
- TripoSR (VAST-AI / Stability AI), code and weights: MIT. DINO ViT inside it: Apache-2.0. rembg MIT, u2net weights Apache-2.0.
- Hunyuan3D-2 mini (Colab, not run): Tencent Hunyuan 3D 2.0 Community License, not licensed for use in the EU, UK or South Korea.
- TRELLIS (Colab optional cell): MIT.
- Quaternius and Poly Pizza packs: CC0 where free, but none was used; round 2 had already found the Giant, Orc, Yeti and Goleling chibi and the Ogre,
  Golem and Kaijyu CC-BY or paid.

## Installed on the PC for this (all outside the repository)

MPFB 2.0.18 in Blender's user extensions folder and the MakeHuman system assets in its user data; `C:\Users\camer\tripo-env` (venv: CPU PyTorch,
transformers 4.46.3, rembg, scikit-image, trimesh and TripoSR source); downloads in `C:\Users\camer\art-scratch` and the Hugging Face cache
(TripoSR weights 1.7 GB, u2net 168 MB).

## Colab (method 2), for the designer to run

1. Open `tools/blender/living-test/colab_image_to_3d.ipynb` in Colab (upload it at colab.research.google.com, File, Upload notebook), Runtime, Change runtime type, T4 GPU.
2. Run the cells top to bottom. When asked, upload `inputs/troll-front-grey.png` and `inputs/villager-front-grey.png` (or skip: it fetches them from the repo).
3. Cell 3 makes the Hunyuan3D-2 mini shapes (about 5 minutes). Cell 4 (TRELLIS) is optional; skip it if the GPU runs out of memory.
4. The last cell downloads `colab-out.zip`. Put it in `tools/blender/living-test/colab-out/` and tell me; I clean it up, render it and add its row to both sheets.
