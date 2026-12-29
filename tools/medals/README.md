# How the medals are made

Each medal is one height map in millimetres (`relief.py` for the blank, its border and its wear; `designs.py`, `designs2.py` and `designs3.py` for the 24 faces). The picture in the game and the print file both come from it, so they cannot disagree.

```bash
mkdir -p /tmp/medals
gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC tools/medals/render.c -o /tmp/medals/render.so -lm
gcc -O3 -shared -fPIC tools/medals/mesh.c -o /tmp/medals/mesh.so -lm
export RENDER_SO=/tmp/medals/render.so MESH_SO=/tmp/medals/mesh.so
python3 tools/medals/web.py docs/world/medals [id ...]       # the game's pictures (slow: about a minute each)
python3 tools/medals/prints.py docs/models/medals [id ...]   # the print files
python3 tools/medals/scene.py sheet.jpg                      # all of them on their ribbons
node tools/check-medals.mjs
```

It needs Python with numpy and Pillow, gcc, and the Caladea font for the lettering. `web.py` leaves a picture that is already there unless its id is named.
