# Barrow Troll round 3: free image-to-3D test (fresh session on SilverDell, game1)

Start this in a FRESH Claude Code session in the game1 folder on SilverDell, with the art-pipeline skill. No money, no new accounts, no new terms accepted.

1. Input: the front view of the approved sheet, docs/art/sheets/monster-barrow-troll.png (left third), cut out on a plain background. tools/blender/monsters/staged/barrow-troll-b-input-front.png is a start; a cleaner, larger crop is better.
2. Run two free Hugging Face spaces with gradio_client (the HF login already on the PC, if any):
   - microsoft/TRELLIS.2 (MIT licence), best quality settings, textured GLB.
   - tencent/Hunyuan3D-2.1 (Tencent community licence; note it in the batch log), shape plus texture, textured GLB.
   The old B used TRELLIS v1 at 12 steps and 0.95 simplify; use the spaces' full settings this time. If a space is down or out of free quota, say so and stop that one. Do not try a paid service.
3. Clean each one up the way B was (tools/blender/monsters/build_barrow_troll_b.py as the start): under 8,000 triangles and 1.5 MB, the people skeleton with its clips, one 1024 px atlas (bake the generated colours, then pull them to the sheet's palette and swatches), the darkness check against the sheet.
4. Keep the raw outputs and the cleaned models in tools/blender/monsters/staged/: barrow-troll-c-trellis2.glb and barrow-troll-c-hunyuan.glb.
5. One contact sheet: the sheet, A2, C-TRELLIS.2 and C-Hunyuan, front/side/back plus a raw-output column, saved as tools/blender/monsters/previews/barrow-troll-round3-contact-sheet.png. Push to main. Do not wire anything into the game.
6. Report: triangles, size and time for each, and which is closest to the sheet.
