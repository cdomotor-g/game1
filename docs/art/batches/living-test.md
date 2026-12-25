# living-test: four free ways to model a living being

Kind: method test, not a batch of the pipeline. Run 24 Dec 2026 on SilverDell. Subjects: the Barrow Troll (`docs/art/sheets/monster-barrow-troll.png`) and
a villager (reference: Corin Vale, `docs/art/sheets/character-corin-vale.png`; no approved townsperson sheet exists). No paid service, no new account,
nothing wired into the game, no credits spent (ElevenLabs not used). Earlier tries not repeated: round 1 (sculpt A and TRELLIS v1 at 12 steps), round 2
(A2), round 3 (Hugging Face spaces refused by the anonymous ZeroGPU quota). See `monsters-2.md` and `troll-round3-brief.md`.

| Stop | Date | Designer's word |
| --- | --- | --- |
| Test models and contact sheets | 24 Dec 2026 | waiting for the designer's pick |
| Colab (method 2) run in the designer's Chrome | 25 Dec 2026 | shapes made, grey; files still in the Colab session |
| Colab troll and villager, round 3 (faces only) | 25 Dec 2026 | staged, waiting for the designer's look at the two contact sheets |
| Colab troll, round 4 (skin and ears only) | 25 Dec 2026 | staged, waiting for the designer's look at the troll contact sheet |

## Results (honest ranking, both subjects)

| Method | Troll | Villager | Triangles / size | Time | Rig |
| --- | --- | --- | --- | --- | --- |
| 2 Colab Hunyuan3D-2 mini (free T4) | **1st for shape.** Face, ears, brooch, belly, hands, toes, root-matted back and the spine furrow all read; a true back, not a guess. Grey only: no colour yet | **1st for shape.** Staff, satchel and strap, cuffs, boots, hood and a whole cloak from the back; face soft and a little lopsided. Grey only | 821,746 and 593,902 faces raw (needs cutting to about 8,000) | 92 s and 100 s on the free GPU | none yet |
| 3 TripoSR on this PC's CPU | 2nd (was 1st). Face, brow, brooch, hunch and the root-matted back all read; back is a fur comb, paler than the sheet, hands blobby | 2nd: good from the front only. Reads as Corin; sides and back near black, face a smear | 7,295 / 0.58 MB; 8,989 / 0.46 MB | 4 min and 3 min of CPU, about 1 min cleanup | none yet |
| 1 MPFB base body | 3rd. Right mass, rig kept, but a human face and smooth skin | 3rd. Clean, rigged, plain | 7,598 / 0.44 MB; 29,176 / 1.0 MB (not yet cut down) | about 2 min per build run, many tuning runs | MPFB `game_engine` rig |
| 4 Blender sculpt (6-angle loop) | 4th. Hulking silhouette, lumpy clay golem, crude face | 4th. Right colours and kit, faceless mannequin | 7,597 / 0.43 MB; 9,000 / 0.36 MB | about 5 s per step, many tuning runs | none |

The sculpt was rendered from six angles and held against the sheet after every step (troll: 4 steps, villager: 3), strips in
`tools/blender/monsters/previews/living-test/steps/`. What the loop caught: arms and hands melting into the torso (join radius too soft), a head
too small for the sheet's 0.57 m, and face features buried inside the skull.

None of the four has the people skeleton or its clips yet; rigging and retargeting is a second job whichever method is picked (MPFB's rig is the
nearest start, TripoSR output would be skinned to the Quaternius people skeleton the way `build_barrow_troll_b.py` did it).

## Licences

- MPFB 2.0.18 (Blender extension): code GPL-3.0; the models it makes carry the add-on's asset licences. MakeHuman system assets pack: CC0.
- TripoSR (VAST-AI / Stability AI), code and weights: MIT. DINO ViT inside it: Apache-2.0. rembg MIT, u2net weights Apache-2.0.
- Hunyuan3D-2 mini (Colab, run 25 Dec 2026): Tencent Hunyuan 3D 2.0 Community License. Not licensed in the EU, UK or South Korea, and a
  product with over a million monthly users needs Tencent's own licence; outputs are the user's. Australia is outside those exclusions.
- TRELLIS (Colab optional cell): MIT.
- Quaternius and Poly Pizza packs: CC0 where free, but none was used; round 2 had already found the Giant, Orc, Yeti and Goleling chibi and the Ogre,
  Golem and Kaijyu CC-BY or paid.

## Installed on the PC for this (all outside the repository)

MPFB 2.0.18 in Blender's user extensions folder and the MakeHuman system assets in its user data; `C:\Users\camer\tripo-env` (venv: CPU PyTorch,
transformers 4.46.3, rembg, scikit-image, trimesh and TripoSR source); downloads in `C:\Users\camer\art-scratch` and the Hugging Face cache
(TripoSR weights 1.7 GB, u2net 168 MB).

## Colab (method 2), for the designer to run

1. Open `colab.research.google.com/github/cdomotor-g/game1/blob/main/tools/blender/living-test/colab_image_to_3d.ipynb`, Runtime, Change runtime type, T4 GPU (free tier; no Colab units needed).
2. Run the GPU check, the inputs cell (press Cancel upload: it fetches the pictures from the repo) and the install cell.
3. Runtime, Restart session (the install cell pins transformers below 5 and diffusers below 0.34; Colab's newer transformers renames
   the picture encoder's weights and the model will not load).
4. Run the shape cell. It runs `colab_shape.py`: no background remover (that one filled the free 12 GB and crashed the session), the
   cut-out `*-front-rgba.png` inputs instead, about 1.5 minutes a subject, then four grey views of each drawn under the cell.
5. The last cell downloads `colab-out.zip`. Put it in `tools/blender/living-test/colab-out/`; a fresh SilverDell session cleans the shapes up
   (`finish_obj.py`: cut down, one atlas, colour from the sheet) and rigs whichever is picked.

The 25 Dec run's views were captured from the notebook (`*-m2-*.png` in `tools/blender/monsters/previews/living-test/`), drawn flat-shaded by
`colab_shape.py`, not in Blender, so the lighting differs from the other rows.

## Round 3: faces only (25 Dec 2026)

Bodies, clothes, roots, brooch and dagger untouched. Still staged only; nothing is in the game.

- **Troll** (`build_barrow_troll_colab.py`: `troll_face`, `face_relief`, `paint_troll_face`): the face is made symmetrical and carved with deep eye sockets, a heavy
  scowling brow, nose wings and folds, a down-turned mouth with a heavy lower lip, a chin, jowls, forehead wrinkles and crow's feet. The same masks paint the
  eyes, brow hair, lips, mouth line and creases. Moss and the fringe cards are kept off the face. Head budget 2,700 triangles (body 3,200, hands and feet 1,100).
- **Villager** (`build_villager_colab.py`: `build_head`): the lumpy Colab head and hood top are cut away and a clean head is built (192 points round): eyes
  with lids, brows, nose, smiling mouth, chin, cheeks. The hair is its own shell (parting, hairline, locks, ragged hem), apart from a grey-green hood collar
  that flares out to the old collar. Head budget 3,300 triangles; the front throat flap is cut and a red neckerchief collar covers the join.
- Both: `boost_uv` gives the face islands 1.8 to 1.9 times the atlas. Contact sheets (`colab_contact_sheet.py`) now open with two rows of large face views:
  sheet, front, left and right three-quarter, side, back.
- Still wrong: villager hair is a short bowl, not the sheet's long waves; neckerchief plain; cloak collar edge ragged by the neck. Troll skin is smoother than the
  sheet's stony pitting and the ears are plain.

## Round 4: troll skin and ears (25 Dec 2026)

Troll only. Face (eyes, brow, nose, mouth), body shape, roots, brooch, dagger and the villager untouched. Still staged only; nothing is in the game.

- **Skin** (`build_barrow_troll_colab.py`: `worley`, `stony_skin`, `head_lumps`, `colour_high`): three scales of cellular noise on the colour over the whole body (pebbles with dark cracks, pits, fine grit; about
  60% strength on the face so round 3's features stay clear). 69 raised stony lumps, 1 to 2 cm high, are carved on the crown, sides and back of the head and painted (pale dome, dark rim)
  from the same list. Moss on the head cut to 30% and the sheet's green back-panel colour blended toward the face skin, so the back of the head is no longer plain green.
- **Ears** (`flatten_ear_stubs`, `ear_shell`): the generator's stubs are pressed back to the skull; each ear is a new thin pointed, cupped leaf flared out and up, tip near brow height.
  The high mesh carries a dense copy for the bake; the low mesh gets a clean 224-triangle copy joined after the cut-down (a decimated thin shell went to slivers with no atlas room), with its own UV share.
- Budget: 7,852 triangles (body 3,000, head 2,800, hands and feet 1,100, ears 448, extras). `preview_colab.py` lights a view named `*back*` from behind. `colab_contact_sheet.py` adds two rows: ears and back of the head beside the sheet's.
- Still wrong: the pitting is painted colour, not lit relief, so it reads softer than the sheet's deep stony pits; the head lumps are broader and fewer than the sheet's small round nodules;
  the ears are plain leaves with no inner folds or rim and a slightly ruddy cup; the back of the head still sits under moss fringe cards at the neck, so full-body back views stay green-dark.
- Round 3b (designer: "villager head too narrow"): the new head is 24% wider (`WS` in `build_villager_colab.py`), face features widened with it.

## Round 5: troll ears (25 Dec 2026)

Ears only. Face, skin, body, roots, brooch, dagger and the villager untouched. Still staged only; nothing is in the game. Waiting for the designer's approval.

- **Ears** (`build_barrow_troll_colab.py`: `ear_shell`, `ear_fold`, `ear_fold_vertices`): round 4's big flat blades are replaced by small gnarled ears standing close to the skull: about 6 cm out and 12 cm tall (was 21 cm out, 15 up),
  leaning back, the width running fore and aft so they lie against the head. Each has a thick rolled rim, an inner ridge and a deep pit at the ear hole, and a lumpy outline.
  The same fold function shapes the geometry and darkens the colour, so the paint sits in the grooves. The ruddy cup tint is gone: the ears take the head's own stony skin at full strength, rim paler, folds darker.
- Budget: 7,908 triangles (ears 504, 252 each, up from 448 in total; the low ear is 10 x 7 points). `colab_contact_sheet.py` ear rows: sheet beside the ears from the front, right ear side, three-quarter, from behind, left ear.
- Checked against the sheet from the front, side, three-quarter and back.
- Still different from the sheet: its ears have a sharper point and are a little larger; our folds are painted dark and a few low-poly steps, not fine carved wrinkles; the side view reads as a curled shell more than a pointed ear;
  from behind the ear sits under the moss fringe cards. Round 4's other gaps (pitting painted not lit, head lumps broader than the sheet's nodules) are unchanged.

## Villager rounds 4 to 8: from a generated body to the game (25 Dec 2026)

- **Round 4**: a real CC0 head grafted on the generated body. Good face; the hair sat like a cap and the neckerchief like a plate.
- **Round 5**: the generated body dropped, the figure rebuilt on `ranger-man` with his own clothes and skeleton. *Much better.* The cloak came out teal, the hood was lost, the boots were torn by the cut to 8,000 triangles.
- **Round 6**: an older face, worn cloth and leather, a cleaner cloak, still 7,898 triangles.
- **Round 7** (the designer: *Agreed, another round on head etc*): friendlier face, solid locks for hair, a soft hood, the cloak as bright as the game's people. 22,581 triangles.
- **Round 8** (*Agreed. Another round*): a cloak draped over both arms in every movement, loose waves at the back, grey-green leg wraps, a slimmer neckerchief. 29,425 triangles.
- **In the game** (*This will do. Put him in*): the new Corin Vale replaces the first one. Photographing him in the running game showed that he, and the first one before him, stood 1.1 m tall because his staff was counted in his height; fixed in `docs/js/townlife.js`.

What it all taught is `tools/blender/characters/README.md`, the guide for the next person.
