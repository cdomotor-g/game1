"""Checks that the aged models are the same buildings as the ones Blender made: every point, face, name and place byte for
byte, only the picture sheet and the colours repainted, each file under 1 MB. Needs only Python and pillow.

    python3 tools/check-aged.py <folder of models as made> <folder of aged models>
"""
import io, json, os, struct, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ages = json.load(open(os.path.join(HERE, "blender", "ages.json"), encoding="utf8"))["models"]


def read(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    j, b = json.loads(d[20:20 + n]), d[28 + n:]
    return j, [b[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in j["bufferViews"]], len(d)


src, dst = sys.argv[1:3]
bad = []
for m in (m for m, r in ages.items() if "wear" in r):
    (j0, v0, _), (j1, v1, size) = read(os.path.join(src, m + ".glb")), read(os.path.join(dst, m + ".glb"))
    paint = {im["bufferView"] for im in j0["images"]}
    for me in j0["meshes"]:
        for p in me["primitives"]:
            paint.add(j0["accessors"][p["attributes"]["COLOR_0"]]["bufferView"])
            if ages[m].get("hip"):                                           # the manor's roof picture is laid again
                paint.add(j0["accessors"][p["attributes"]["TEXCOORD_0"]]["bufferView"])
    why = [f"part {i} changed" for i in range(len(v0)) if i not in paint and v0[i] != v1[i]]
    for k in j0:
        if k not in ("asset", "bufferViews", "buffers") and j0[k] != j1[k]:
            why.append(k + " changed")
    for im in j0["images"]:
        a, b = (Image.open(io.BytesIO(v[im["bufferView"]])) for v in (v0, v1))
        if a.size != b.size or b.size[0] > 1024:
            why.append("sheet size")
        if im["mimeType"] == "image/png" and a.convert("RGBA").getchannel("A").tobytes() != b.convert("RGBA").getchannel("A").tobytes():
            why.append("the straw's outline changed")
    if size >= 1_000_000:
        why.append(f"{size} bytes")
    if "aged" not in j1["asset"].get("extras", {}):
        why.append("not aged")
    bad += [(m, why)] if why else []
print("\n".join(f"FAIL {m}: {', '.join(w)}" for m, w in bad) or f"ok: {sum('wear' in r for r in ages.values())} aged models, same shapes, under 1 MB each")
sys.exit(bool(bad))
