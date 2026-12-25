"""Is this person's GLB fit for the game? Plain Python, no Blender: reads the file and fails on what the game or a phone cannot take.

    python3 tools/blender/characters/check_person.py <person.glb> [<another.glb> ...]

It checks: the 65 bones by name against ranger-man; the seven clips; every point weighted, four bones at most; no blended material; textures no larger than 1024 px;
triangles and bytes within what the people already in the game have. It cannot see: LOOK at the pictures (README.md beside this file).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = os.path.join(HERE, "..", "..", "..", "docs", "world", "models", "people")
CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Interact", "PickUp_Table"]
MAX_TRIS, MAX_BYTES = 33000, 3_900_000


def read(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[20 + n + 8:], len(b)


def accessor(g, blob, i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    fmt, size = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    off, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride") or n * size
    return [struct.unpack_from("<%d%s" % (n, fmt), blob, off + k * step) for k in range(a["count"])]


def image_size(g, blob, im):
    v = g["bufferViews"][im["bufferView"]]
    b = blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
    if b[:4] == b"\x89PNG":
        return struct.unpack(">II", b[16:24])
    i = 2
    while i < len(b):
        mark, ln = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= mark <= 0xCF and mark not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + ln
    return 0, 0


def bones(g):
    return {g["nodes"][j].get("name") for s in g.get("skins", []) for j in s["joints"]}


def main():
    want = bones(read(os.path.join(PEOPLE, "ranger-man.glb"))[0])
    bad = 0
    for path in sys.argv[1:]:
        g, blob, size = read(path)
        print(path)

        def say(name, ok, x=""):
            nonlocal bad
            bad += not ok
            print("  %s %s%s" % ("ok  " if ok else "FAIL", name, " - " + str(x) if x != "" else ""))
        have, clips = bones(g), [a.get("name") for a in g.get("animations", [])]
        say("bones", have == want, "%d, missing %s, extra %s" % (len(have), sorted(want - have)[:5], sorted(have - want)[:5]))
        say("clips", all(c in clips for c in CLIPS), "missing %s" % [c for c in CLIPS if c not in clips])
        skinned = {n["mesh"] for n in g["nodes"] if "skin" in n and "mesh" in n}
        tris = loose = 0
        for i, m in enumerate(g["meshes"]):
            for p in m["primitives"]:
                tris += g["accessors"][p["indices"] if "indices" in p else p["attributes"]["POSITION"]]["count"] // 3
                if i in skinned:
                    if "JOINTS_1" in p["attributes"]:
                        say("four bones a point", False, m.get("name"))
                    if "WEIGHTS_0" not in p["attributes"]:
                        say("weights", False, "%s has none" % m.get("name"))
                        continue
                    loose += sum(1 for w in accessor(g, blob, p["attributes"]["WEIGHTS_0"]) if sum(w) < 1e-4)
        say("every point weighted", loose == 0, "%d loose" % loose)
        say("triangles", tris <= MAX_TRIS, "%d of %d" % (tris, MAX_TRIS))
        say("size", size <= MAX_BYTES, "%.2f MB" % (size / 1e6))
        blend = [m.get("name") for m in g.get("materials", []) if m.get("alphaMode") == "BLEND"]
        say("no blended material", not blend, blend or "")
        px = {im.get("name") or str(k): image_size(g, blob, im) for k, im in enumerate(g.get("images", []))}
        say("textures 1024 px at most", all(max(s) <= 1024 for s in px.values()), ", ".join("%s %dx%d" % (k, *s) for k, s in px.items()))
        print("  materials: %s" % ", ".join(m.get("name", "?") for m in g.get("materials", [])))
        free = [n.get("name") for n in g["nodes"] if "mesh" in n and "skin" not in n]
        if free:
            print("  carried, not skinned: %s (name it in components.json `carries`, or its height counts as the person's)" % ", ".join(map(str, free)))
    sys.exit(1 if bad or len(sys.argv) < 2 else 0)


if __name__ == "__main__":
    main()
