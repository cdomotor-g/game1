# Staged character models

A model waits here until the designer approves it. `living-test-villager-colab.glb` is **Corin Vale and is in the game**
(the designer, 25 Dec 2026: "This will do. Put him in"): the same file is
`assets/models/quaternius-universal-people/corin-vale.glb`. The others are earlier rounds and tests, not in the game.

## ariadne.glb: in the game (29 Dec 2026)

Ariadne (CHR-24), built on `ranger-woman` by `build_ariadne.py` from her approved sheet (`docs/art/sheets/character-ariadne.md`). 32,763 triangles, 2.89 MB, 65 bones,
seven clips. Photographed in a private copy of the running game with `tools/nobrowser/hero-proof.cjs`, and kneeling there beside Theseus and Penelope, 1.66 m tall
(`heightM`); not tried on a phone or in a real browser. Approved ("Put her in the game"): the same file is
`assets/models/quaternius-universal-people/ariadne.glb`.

**The ball of thread** is the node `Ariadne_Thread`, in her right hand. `"carries": { "thread": "Ariadne_Thread" }` in her `personModel.heroes.models` entry
keeps it off her, with data alone. Leave `carries` out and she holds it, as her sheet draws her: that is how she is in the game.

Still off: her ringlets are chunkier than the sheet's fine curls; the skirt stands a little wider, and the cream a little whiter; running, the tiers bunch where a
knee lifts them and the thread's loose end stands out stiffly for a moment; the back foot shows when she runs or kneels.

**Licence.** The body, head and clips are CC0 (Quaternius); everything else was made in this repository.

## theseus.glb: in the game (29 Dec 2026)

Theseus (CHR-23), built on `ranger-man` by `build_theseus.py` from his approved sheet (`docs/art/sheets/character-theseus.md`). 31,910 triangles, 2.79 MB, 65 bones,
seven clips. Photographed in a private copy of the running game with `tools/nobrowser/hero-proof.cjs`, 1.78 m tall (`heightM`), with the thread and without it;
not tried on a phone or in a real browser. Approved ("Put him in the game"): the same file is
`assets/models/quaternius-universal-people/theseus.glb`.

**The ball of thread** is the node `Theseus_Thread`. `"carries": { "thread": "Theseus_Thread" }` in his `personModel.heroes.models` entry keeps it off him, with
data alone, and that is how he is in the game. Leave `carries` out and it hangs at his belt. Changing that during a game, when Ariadne's card is played, needs a small change in
`docs/js/townlife.js` (`wearHero` takes a carried piece off the figure, or puts it in the hand; it has no "on the belt").

Still off: his curls are chunkier than the sheet's; the cloak falls fuller over his left arm; running, a speck of cuff and of the
tunic's hem shows through the cloak from behind for a moment; kneeling, the tunic's hem touches the ground.

**Licence.** The body, head and clips are CC0 (Quaternius); everything else was made in this repository.

## telemachus.glb: in the game (27 Dec 2026)

Telemachus (CHR-15), built on `ranger-man` by `build_telemachus.py` from his approved sheet. 32,701 triangles, 2.73 MB, 65 bones, seven clips. Approved
("Put him in the game"): the same file is `assets/models/quaternius-universal-people/telemachus.glb`. Photographed in the running game with
`tools/nobrowser/hero-proof.cjs`, 1.74 m tall (`heightM`); not tried on
a phone or in a real browser.

Still off: his curls are chunkier than the sheet's; the scarf-cloak is plainer cloth than the drawing's and falls straighter; the pack
is longer and slimmer, and the sword a little shorter; kneeling, the front of the cloak goes into the ground; a faint line shows at the base of the neck close up.

**Licence.** The body, head and clips are CC0 (Quaternius); everything else was made in this repository.

## penelope.glb: in the game (26 Dec 2026)

Penelope (CHR-16), built on `ranger-woman` by `build_penelope.py` from her approved sheet. 31,848 triangles, 2.98 MB, 65 bones, seven clips. Approved
("Put her in the game"): the same file is `assets/models/quaternius-universal-people/penelope.glb`. Photographed in the running game with `tools/nobrowser/hero-proof.cjs`; not tried on a phone.

Round 2, after the designer saw round 1 and said "Touch up first": an older, lined face; loose greying waves, a fuller coiled bun and stray wisps; the shawl
laid close round the neck and shoulders, its point behind reaching the waist; no ragged line where the neck meets the body.

Still off: her hair is chunkier than the sheet's fine strands, and the shawl shows a little chest above the knot; kneeling, the toe of her front shoe comes
through the apron; running, a few small specks show near the apron's hem for a moment, and a bit of shin from low behind.

**Licence.** The body, head and clips are CC0 (Quaternius); everything else was made in this repository.

## odysseus.glb: in the game (26 Dec 2026)

Odysseus (CHR-09), built on `ranger-man` by `build_odysseus.py` from his approved sheet. 32,694 triangles, 2.79 MB, 65 bones, seven clips. Approved
("Put him in the game"): the same file is `assets/models/quaternius-universal-people/odysseus.glb`. Photographed in the running game with `tools/nobrowser/hero-proof.cjs`; not tried on a phone.

Still off: his hair is chunkier than the sheet's; a faint line shows on the neck close up; the cord across his chest is thinner than drawn; a kneeling left
thigh comes out in front of the open coat.

**Licence.** The body, head and clips are CC0 (Quaternius); everything else was made in this repository.

## living-test-villager-colab.glb: round 8, cloak, back hair and leg wraps (25 Dec 2026; round 7 is in git, 0f724787)

Round 8 keeps round 7's face, hood, front hair and brightness. New: the cloak lies over both arms in all seven clips, because its cloth is draped on the body in every clip's frames and then skinned to match (`villager_cloak.py`); loose uneven waves at the back of the hair, resting on the hood; grey-green leg wraps; a thinner neckerchief over an open linen collar. 29,425 triangles (the game's people are 18,800 to 32,600), 2.04 MB, 65 bones, seven clips. Approved and in the game, 25 Dec 2026.

Still off: the hair is chunkier than the look sheet's fine curls; the cloak's patches are smaller than the sheet's; the neckerchief's loose ends hardly show; the bare forearm shows from behind when an arm is raised (jogging, striking, picking up). Checked in the running game with `tools/nobrowser/hero-proof.cjs`; not tried on a phone.

### Round 7 notes

Round 7 rebuilt everything above the collar and recoloured the cloak; the body, the seven clips, the clothes, boots, satchel and cloak edges are round 6's. New: a friendlier weathered face with brown eyes (`villager_face.py`), parted, swept-back hair made as solid locks (`villager_hair.py`), a soft folded hood lying round both shoulders, a full neckerchief, and a grey-green cloak as bright in the game's light as the people already in the game. 22,581 triangles (the game's people are 18,800 to 32,600), 1.82 MB, 65 bones, seven clips. Not in the game: waiting for the designer.

Still off: the arms come out through the sides and back of the cloak (since round 6); the hair is neater and more solid than the look sheet's loose curls, and flat at the back; the ears are nearly hidden; the cloak is a touch lighter and greener than the sheet. Not tried in the live game or on a phone.

### Round 6 notes

Round 6 (`tools/blender/briefs/living-colab-villager-round6.md`): an older, weathered face (broader soft-tipped nose, firm jaw and chin, deeper lines, ruddy skin with stubble), loose wavy swept-back hair to the shoulders, a worn grey-green cloak with clean stitched front edges, ragged only at the hem, and the hood lying on the back; whole laced boots; muted woven and creased-leather textures with ambient occlusion baked in (`villager_paint.py`). 7,898 triangles, 1.37 MB. Not in the game: waiting for the designer.

### Round 5 notes

Corin Vale's clean ranger-man body and clothes with round 4's face. Built by `tools/blender/characters/build_villager_rebuild.py`
(which runs `build_corin_vale.py` in the same Blender session through three small hooks), previewed by `preview_person.py`
and `villager_rebuild_sheet.py`.

(round 5: 7,909 triangles) one 1024 px JPEG atlas (quality 74) plus two cutout PNGs (cloak 256 x 512, hair 256 x 256, `alphaMode: MASK`), 1.35 MB.

**Licence.** `ranger-man` and its seven clips are CC0 (Quaternius). The face is round 4's carving and paint (`villager_head.py`, made in this
repository on a Quaternius CC0 head). No Hunyuan3D output remains in this model, so the Tencent Hunyuan 3D 2.0 Community License no longer
applies to it. The other `living-test-*` files here are earlier rounds and keep their own notes.
