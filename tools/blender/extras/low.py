"""The cheap copy of every crew member, for a ship seen across the water: docs/world/models/crews/low.glb.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/extras/low.py -- [--tris 520]      # after mix.py; every recipe whose `where` is ships, pirates or places

One file. Each of them is a few hundred triangles with a colour at every point and no picture, on the main bones of their
own skeleton, standing as the idle clip stands them; docs/js/crews.js poses them as it does the full one and joins a whole
ship's company into one mesh. `sizeM` on each is the full model's own height, which the page scales by.
"""
import argparse
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K

SRC = os.path.join(K.ROOT, "assets", "models", "extras")
OUT = os.path.join(K.ROOT, "docs", "world", "models", "crews", "low.glb")
WHERE = ("ships", "pirates", "places")
ALSO = ("smith", "carter", "farmer", "fisher")                  # people of the streets who work aboard too: engine drivers, rowers, a fisher
MAIN = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"] + [f"{b}_{s}" for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")]


def one(i, tris):
    p = K.Person(i)
    K.bones_from(p)
    part = p.part(i)
    size = part.P[:, 2].max() - part.P[:, 2].min()
    low = K.thin(part, tris)
    # each point's colour: the picture round its corners, softened first, since a point stands for a hand's breadth of cloth
    img = p.image(0)[..., :3]
    h, w = img.shape[0] // 16, img.shape[1] // 16
    fine = img[:h * 16, :w * 16].reshape(h * 4, 4, w * 4, 4, 3).mean((1, 3))
    mid = low.UV * 0.7 + low.UV.mean(1, keepdims=True) * 0.3
    c = K.sample(fine.astype(np.float32), mid.reshape(-1, 2))[:, :3]
    col, n = np.zeros((len(low.P), 3)), np.zeros(len(low.P))
    np.add.at(col, low.F.reshape(-1), c)
    np.add.at(n, low.F.reshape(-1), 1)
    col /= np.maximum(n, 1)[:, None]
    lin = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
    # weights on the main bones only: a finger's go to its hand
    J = np.zeros((len(low.P), len(MAIN)))
    for k, b in enumerate(K.BONES):
        while b not in MAIN:
            b = p.parent[b]
        J[:, MAIN.index(b)] += low.J[:, k]
    clip = next(a for a in p.g["animations"] if a["name"] == "Idle_Loop")
    pose = {}
    for ch in clip["channels"]:
        t = ch["target"]
        pose[(p.g["nodes"][t["node"]]["name"], t["path"])] = p.acc(clip["samplers"][ch["sampler"]]["output"])[0].astype(float)
    bones = []
    for b in MAIN:
        nd = p.node[b]
        bones.append({"name": b, "translation": np.round(pose.get((b, "translation"), nd.get("translation", [0, 0, 0])), 5).tolist(), "rotation": np.round(pose.get((b, "rotation"), nd.get("rotation", [0, 0, 0, 1])), 5).tolist(), "parent": p.parent[b]})
    ib = np.stack([np.linalg.inv(p.rest[b]).T for b in MAIN]).astype(np.float32)
    return {"P": K.blend_down(low.P), "N": K.blend_down(K.normals(low.P, low.F)), "C": lin, "J": J, "F": low.F, "bones": bones, "ib": ib, "size": size}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tris", type=int, default=420)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    K.PEOPLE = SRC
    ids = [q["id"] for q in json.load(open(os.path.join(K.HERE, "recipes.json"), encoding="utf8"))["extras"] if any(w in WHERE for w in q["where"]) or q["id"] in ALSO]
    blob, views, accs, nodes, meshes, skins, tops = bytearray(), [], [], [], [], [], []

    def acc(v, typ, ct, norm=False, box=False, stride=None):
        while len(blob) % 4:
            blob.append(0)
        d = np.ascontiguousarray(v).tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(d), **({"byteStride": stride} if stride else {})})
        blob.extend(d)
        accs.append({"bufferView": len(views) - 1, "componentType": ct, "count": len(v), "type": typ, **({"normalized": True} if norm else {}), **({"min": v.min(0).tolist(), "max": v.max(0).tolist()} if box else {})})
        return len(accs) - 1
    pad = lambda v: np.concatenate([v, np.zeros((len(v), 1), v.dtype)], 1)
    for i in ids:
        q = one(i, a.tris)
        o = np.argsort(-q["J"], axis=1)[:, :4]
        w = np.take_along_axis(q["J"], o, 1)
        w8 = np.floor(w / w.sum(1, keepdims=True) * 255 + 0.5).astype(int)
        w8[:, 0] += 255 - w8.sum(1)
        at = {"POSITION": acc(q["P"].astype(np.float32), "VEC3", 5126, box=True), "NORMAL": acc(pad(np.round(q["N"] * 127).astype(np.int8)), "VEC3", 5120, norm=True, stride=4),
              "COLOR_0": acc(pad(np.round(np.clip(q["C"], 0, 1) * 255).astype(np.uint8)), "VEC3", 5121, norm=True, stride=4), "JOINTS_0": acc(o.astype(np.uint8), "VEC4", 5121), "WEIGHTS_0": acc(w8.astype(np.uint8), "VEC4", 5121, norm=True)}
        meshes.append({"name": i, "primitives": [{"attributes": at, "indices": acc(q["F"].reshape(-1).astype(np.uint16), "SCALAR", 5123), "material": 0}]})
        n0 = len(nodes)
        for b in q["bones"]:
            nodes.append({"name": b["name"], "translation": b["translation"], "rotation": b["rotation"]})
        for k, b in enumerate(q["bones"]):
            if b["parent"]:
                nodes[n0 + MAIN.index(b["parent"])].setdefault("children", []).append(n0 + k)
        skins.append({"joints": list(range(n0, n0 + len(MAIN))), "inverseBindMatrices": acc(q["ib"].reshape(-1, 16), "MAT4", 5126)})
        nodes.append({"name": f"low-{i}", "mesh": len(meshes) - 1, "skin": len(skins) - 1})
        nodes.append({"name": f"extra-{i}", "children": [n0, len(nodes) - 1], "extras": {"sizeM": round(float(q["size"]), 4)}})
        tops.append(len(nodes) - 1)
        print(f"{i:18s} {len(q['F'])} triangles  {len(q['P'])} points")
    while len(blob) % 4:
        blob.append(0)
    js = {"asset": {"version": "2.0", "generator": "game1 tools/blender/extras/low.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"], "scene": 0, "scenes": [{"nodes": tops}], "nodes": nodes, "meshes": meshes, "skins": skins,
          "materials": [{"name": "Low", "doubleSided": True, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.9}}], "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    j = json.dumps(js, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    print(OUT, (28 + len(j) + len(blob)) // 1000, "KB")


main()
