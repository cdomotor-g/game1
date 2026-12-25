# Barrow troll rebuilt on a clean body (staged, not in the game)

Why: the live troll (`docs/world/models/animals/barrow-troll.glb`, from 3f8d913) was made from a
picture-to-3D shape. Its body has no sides under the arms, so its arms dragged sheets of skin from
the thighs in every move, and the fix in 48e07b5 (never shipped) opened black holes instead.

What this does: grows a new, closed body round the live troll's own shape and keeps everything the
owner approved: the head shell, face, small ears, roots, dagger, sapling, size and the seven clips.

| Step | Script | Writes (in `/tmp/rb`) |
|---|---|---|
| 1 | `dump.py` | the live model's points, weights, triangles and its two textures |
| 2 | `fit.py` | each point's body part (head, torso, arms, legs) |
| 3 | `sdf.py 0.01` | a smooth solid body: one shape per limb segment and the torso, arms kept 3-4 cm off the legs, flat soles; meshed at 10 mm |
| 4 | `stage2.py` | the new skin pulled onto the live surface (-35 mm to +12 mm), tucked under the head shell |
| 5 | `build.py` | body in Blender, cut to about 4,600 triangles |
| 6 | `build2b.py` | UVs (xatlas) and the old texture baked across; where the old skin is far off or faces away, the troll-skin swatch with the local colour fills in |
| 7 | `build3.py -- out.glb` | weights (skin follows only its own bones), live pieces kept and re-weighted, roots moved onto the new skin, one file with all seven clips |
| check | `stretch2.py`, `render_moves.py -- glb out set\|video` | worst-stretched skin per clip; front, side, back and under a raised arm |

Source model: `git show 3f8d913:docs/world/models/animals/barrow-troll.glb > /tmp/rb/live.glb`.
Needs `pip install bpy scikit-image scipy xatlas`. Scripts expect the scratch folder `/tmp/rb`.

Result: `../staged/barrow-troll-rebuilt.glb` (7,974 triangles, 1.1 MB, 1024 px atlas, all 7 clips).
Previews: `../previews/troll-rebuild-*`. It goes into the game only on the owner's yes: copy it over
`docs/world/models/animals/barrow-troll.glb` (its `components.json` entry needs no change).
