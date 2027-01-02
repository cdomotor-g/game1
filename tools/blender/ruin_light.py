"""The light in the ruined castle, worked out once and kept with the model, and the model cut into the game's two files (build_ruin.py calls it).

The ruin is walked in the world's own daylight, and the world lights everything as if it stood in the open. So every corner of the model carries two
numbers of its own in a second set of picture positions (TEXCOORD_1, one byte each):
    x   how much of the open sky's light gets there, straight or off the walls (1 is a wall in the open, 0 is the dark)
    y   how much of the sky it can see at all, which says whether the sun can ever reach it
docs/js/ruin.js multiplies the world's light by them. The files are packed as castle_kit.pack packs the castle's.
"""
import json
import math
import os
import struct
import sys

import numpy as np

RAYS, BOUNCES, ALBEDO = 96, 3, .55
LOOSE = ("shut", "lid")                               # what moves throws none either, or its shade would stay behind
LEAVES = (2, 3, 4, 6, 7)                              # grass and ivy throw no shade: their leaves are too few and too big for it


def read(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20:20 + n]), data[28 + n:]


def arr(j, blob, a):
    acc = j["accessors"][a]
    v = j["bufferViews"][acc["bufferView"]]
    kind = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[acc["componentType"]]
    w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    return np.frombuffer(blob, dtype=kind, count=acc["count"] * w, offset=v.get("byteOffset", 0) + acc.get("byteOffset", 0)).reshape(-1, w)


def hemisphere(n):
    """Directions about +z, thick towards it as light on a surface is."""
    k = np.arange(n) + .5
    r, t = np.sqrt(k / n), k * 2.399963
    return np.stack([r * np.cos(t), r * np.sin(t), np.sqrt(1 - k / n)], axis=1)


def shine(tree, owner, P, N, tri):
    """For every corner: the share of its rays that end in the sky, the share of the upward ones that do, and where the others end."""
    from mathutils import Vector
    H = hemisphere(RAYS)
    workers = min(4, os.cpu_count() or 1)
    parts = [range(w, len(P), workers) for w in range(workers)]

    def work(rows):
        out = np.zeros((len(rows), 2), np.float32)
        hits = np.full((len(rows), RAYS), -1, np.int32)
        for r, i in enumerate(rows):
            n = N[i]
            a = np.array([0, 0, 1.0]) if abs(n[2]) < .9 else np.array([1.0, 0, 0])
            u = np.cross(a, n)
            u /= np.linalg.norm(u) or 1
            v = np.cross(n, u)
            t = (i * 0.618034 % 1) * 2 * math.pi
            c, s = math.cos(t), math.sin(t)
            d = (H[:, :1] * c - H[:, 1:2] * s) * u + (H[:, :1] * s + H[:, 1:2] * c) * v + H[:, 2:] * n
            o = Vector(P[i] + n * .03)
            sky = up = 0
            for k in range(RAYS):
                x, _, f, _ = tree.ray_cast(o, Vector(d[k]), 90)
                if d[k][2] > .02:
                    up += 1
                if x is None:
                    sky += 1
                    out[r, 1] += d[k][2] > .02
                else:
                    hits[r, k] = owner[f]
            out[r, 0], out[r, 1] = sky / RAYS, out[r, 1] / max(1, up)
        return out, hits
    got = []
    for rows in parts:
        r, w = os.pipe()
        if os.fork() == 0:
            os.close(r)
            a, b = work(rows)
            with os.fdopen(w, "wb") as f:
                np.savez(f, a=a, b=b)
            os._exit(0)
        os.close(w)
        got.append(r)
    out, hits = np.zeros((len(P), 2), np.float32), np.zeros((len(P), RAYS), np.int32)
    import io
    for rows, r in zip(parts, got):
        with os.fdopen(r, "rb") as f:
            z = np.load(io.BytesIO(f.read()))
        out[list(rows)], hits[list(rows)] = z["a"], z["b"]
        os.wait()
    return out, hits


def bake(whole, out, holes, keep, files=("ruin.glb", "ruin-rooms.glb")):
    from mathutils.bvhtree import BVHTree
    import build_house as bh
    j, blob = read(whole)
    meshes = {nd["name"]: j["meshes"][nd["mesh"]]["primitives"][0] for nd in j["nodes"] if "mesh" in nd}
    V = {k: {"pos": arr(j, blob, p["attributes"]["POSITION"]), "nor": arr(j, blob, p["attributes"]["NORMAL"]), "uv": arr(j, blob, p["attributes"]["TEXCOORD_0"]),
             "col": arr(j, blob, p["attributes"]["COLOR_0"]), "tri": arr(j, blob, p["indices"]).reshape(-1, 3).astype(np.int64)} for k, p in meshes.items()}
    z_up = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], axis=1).astype(np.float64)                         # noqa: E731
    names, at, pos, nor, tri, shade = list(V), {}, [], [], [], []
    leaf = [((bh.SW_X0 + i * bh.SW_CELL) / bh.ATLAS, 0, (bh.SW_X0 + (i + 1) * bh.SW_CELL) / bh.ATLAS, bh.SW_H / bh.ATLAS) for i in LEAVES]
    off = 0
    for k in names:
        m = V[k]
        at[k] = (off, off + len(m["pos"]))
        pos.append(z_up(m["pos"]))
        nor.append(z_up(m["nor"]))
        tri.append(m["tri"] + off)
        mid = m["uv"][m["tri"]].mean(axis=1)
        green = np.zeros(len(mid), bool)
        for u0, v0, u1, v1 in leaf:
            green |= (mid[:, 0] > u0) & (mid[:, 0] < u1) & (1 - mid[:, 1] > v0) & (1 - mid[:, 1] < v1)
        shade.append(~green & (k not in LOOSE))
        off += len(m["pos"])
    pos, nor, tri, shade = np.concatenate(pos), np.concatenate(nor), np.concatenate(tri), np.concatenate(shade)
    solid = tri[shade]
    # the ground the ruin stands on, everywhere but in its two holes (and not under the keep's floor, which is the model's)
    xs = sorted({-60.0, 60.0, keep[0], keep[1]})
    zs = sorted({-60.0, 60.0, keep[2], keep[3]})
    gv, gf = [], []
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            if (x0, z0) == (keep[0], keep[2]):
                continue
            b = len(gv) + len(pos)
            gv += [(x0, -z1, -.08), (x1, -z1, -.08), (x1, -z0, -.08), (x0, -z0, -.08)]
            gf += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    tree = BVHTree.FromPolygons(np.concatenate([pos, np.array(gv)]).tolist(), solid.tolist() + gf, all_triangles=True)
    owner = np.concatenate([np.flatnonzero(shade), np.full(len(gf), len(tri))])                                  # a polygon of the tree: which triangle it is
    key = np.round(np.concatenate([pos * 200, nor * 12], axis=1)).astype(np.int64)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    back = back.reshape(-1)
    seen, hits = shine(tree, owner, pos[first], nor[first], tri)
    light = seen[:, 0].copy()
    for _ in range(BOUNCES):
        lit = light[back][tri].mean(axis=1)
        lit = np.append(lit, 1.0 / ALBEDO)                                # open ground is as bright as the sky the world lights it with
        light = seen[:, 0] + ALBEDO * np.where(hits >= 0, lit[hits], 0).sum(axis=1) / RAYS
    both = np.clip(np.stack([light, seen[:, 1]], axis=1), 0, 1)[back]
    print("RUIN_LIGHT", len(first), "corners;", *("%s %.2f" % (k, both[at[k][0]:at[k][1], 0].mean()) for k in names))
    img = blob[j["bufferViews"][j["images"][0]["bufferView"]].get("byteOffset", 0):][:j["bufferViews"][j["images"][0]["bufferView"]]["byteLength"]]
    done = []
    for name, ks, picture in ((files[0], ("model",), img), (files[1], tuple(k for k in names if k != "model"), None)):
        path = os.path.join(out, name)
        done.append((path, write(path, [(k, V[k], both[at[k][0]:at[k][1]]) for k in ks], picture)))
    return done


def write(path, parts, picture):
    views, accs, blobs, nodes, meshes, tris = [], [], [], [], [], 0

    def add(a, comp, typ, norm=False, target=34962, stride=None, box=None):
        views.append({"buffer": 0, "byteLength": a.nbytes, "target": target, **({"byteStride": stride} if stride else {})})
        blobs.append(a.tobytes())
        accs.append({"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": typ, **({"normalized": True} if norm else {}), **(box or {})})
        return len(accs) - 1
    pad4 = lambda a, t: np.concatenate([a, np.zeros((len(a), 1), a.dtype)], axis=1).astype(t)                    # noqa: E731
    for name, m, light in parts:
        p = m["pos"]
        lo = p.min(axis=0)
        size = float((p.max(axis=0) - lo).max())
        q = np.rint((p - lo) / size * 65535)
        nor = np.clip(np.rint(m["nor"] * 127), -127, 127)
        uv = np.rint(np.clip(m["uv"], 0, 1) * 65535)
        l = np.rint(light * 255)
        # corners that are the same in every way are kept once
        every = np.concatenate([q, nor, uv, m["col"][:, :3], l], axis=1).astype(np.int64)
        _, first, back = np.unique(every, axis=0, return_index=True, return_inverse=True)
        idx = back.reshape(-1)[m["tri"]]
        idx = idx[(idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])]
        q, nor, uv, l, col = q[first], nor[first], uv[first], l[first], m["col"][first]
        at = {"POSITION": add(pad4(q, "<u2"), 5123, "VEC3", True, stride=8, box={"min": [float(v) / 65535 for v in q.min(axis=0)], "max": [float(v) / 65535 for v in q.max(axis=0)]}),
              "NORMAL": add(pad4(nor, "i1"), 5120, "VEC3", True, stride=4), "TEXCOORD_0": add(uv.astype("<u2"), 5123, "VEC2", True, stride=4),
              "TEXCOORD_1": add(np.concatenate([l, l * 0], axis=1).astype("u1"), 5121, "VEC2", True, stride=4), "COLOR_0": add(col.astype("u1"), 5121, "VEC4", True, stride=4)}
        big = len(q) > 65535
        ix = add(idx.reshape(-1).astype("<u4" if big else "<u2"), 5125 if big else 5123, "SCALAR", target=34963)
        meshes.append({"name": name, "primitives": [{"attributes": at, "indices": ix, "material": 0}]})
        nodes.append({"name": name, "mesh": len(meshes) - 1, "translation": [float(v) for v in lo], "scale": [size] * 3})
        tris += len(idx)
    mat = {"name": "house", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .95}}
    j = {"asset": {"version": "2.0", "generator": "build_ruin.py"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"], "scene": 0,
         "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": [mat], "accessors": accs, "bufferViews": views}
    if picture:
        views.append({"buffer": 0, "byteLength": len(picture)})
        blobs.append(picture)
        j.update(images=[{"name": "house_atlas", "mimeType": "image/jpeg", "bufferView": len(views) - 1}], textures=[{"source": 0, "sampler": 0}], samplers=[{"magFilter": 9729, "minFilter": 9987}])
        mat["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}
    body, off = b"", 0
    for v, b in zip(views, blobs):
        v["byteOffset"] = off
        b += b"\0" * (-len(b) % 4)
        body += b
        off += len(b)
    j["buffers"] = [{"byteLength": len(body)}]
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(body)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(body), 0x004E4942) + body)
    return tris
