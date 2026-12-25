"""Finds faces that lie in the same plane, one on top of the other, in a staged model: they draw black or shimmer.

    python tools/blender/railway/check_flush.py                      # all five carriages and wagons
    python tools/blender/railway/check_flush.py mail-van --list 20   # one, with the places (metres, Blender's axes: Y back from the front buffers)

Plain Python and numpy, no Blender. Two faces count when they face the same way, lie within GAP of each other and overlap where they can be seen: a pair
buried inside a solid does no harm, and neither do two of the truck's loads, which are never shown together. A flat face is sampled every 2 cm.
A place is all the area in one plane. Exit code 1 when any place is over LIMIT.
"""
import json
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = ["carriage", "mail-van", "goods-van", "goods-truck", "guards-van"]
GAP = 0.003          # m: faces closer than this fight on a phone's depth buffer
LOADS = {"load_" + x for x in ("stone", "logs", "coal", "crates")}
LIMIT = 0.08         # m2 one place may keep (a chamfer's edge, a rivet's foot)
STEP = 0.02
TYPES = {5121: "u1", 5123: "u2", 5125: "u4", 5126: "f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def triangles(path):
    """Every triangle of the file in Blender's axes (x, y back, z up), with its node's name."""
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    j, blob = json.loads(d[20:20 + n]), d[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t, w = np.dtype(TYPES[a["componentType"]]), WIDTH[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        s = v.get("byteStride", t.itemsize * w)
        raw = np.frombuffer(blob, np.uint8, count=(a["count"] - 1) * s + t.itemsize * w, offset=o)
        idx = np.arange(a["count"])[:, None] * s + np.arange(t.itemsize * w)[None]
        return raw[idx].copy().view(t).reshape(a["count"], w)
    out, names = [], []
    for node in j["nodes"]:
        if "mesh" not in node or node.get("name", "").startswith("wheel"):
            continue
        for p in j["meshes"][node["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float) + np.array(node.get("translation", [0, 0, 0]))
            f = acc(p["indices"]).reshape(-1, 3).astype(int)
            out.append(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)[f])
            names += [node.get("name", "?")] * len(f)
    return np.concatenate(out), names


def flush(path):
    """[(area, facing, lowest corner, highest corner, node, node)] of every pair of faces in one plane."""
    T, names = triangles(path)
    c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(c, axis=1)
    keep = ln > 2e-4                                           # over 1 cm2
    T, c, names = T[keep], c[keep] / ln[keep][:, None], [m for m, k in zip(names, keep) if k]
    lo, hi = T.min(1), T.max(1)
    names = np.array(names)
    load = np.isin(names, list(LOADS))
    hits = []
    x2 = lambda p, q: p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
    for i in range(len(T)):
        n = c[i]
        same = c @ n > 0.9998
        same[: i + 1] = False
        same &= np.abs((T - T[i, 0]) @ n).max(1) < GAP
        same &= (lo < hi[i] + GAP).all(1) & (hi > lo[i] - GAP).all(1)
        if not same.any():
            continue
        e = T[i, 1] - T[i, 0]
        u = e / np.linalg.norm(e)
        v = np.cross(n, u)
        flat = lambda t: np.stack([(t - T[i, 0]) @ u, (t - T[i, 0]) @ v], -1)
        a = flat(T[i])
        for k in np.nonzero(same)[0]:
            b = flat(T[k])
            l, h = np.maximum(a.min(0), b.min(0)), np.minimum(a.max(0), b.max(0))
            if (h - l <= 1e-4).any():
                continue
            m = np.maximum(3, np.ceil((h - l) / STEP)).astype(int)
            g = np.stack(np.meshgrid(*[l[d] + (np.arange(m[d]) + 0.5) * (h[d] - l[d]) / m[d] for d in (0, 1)]), -1).reshape(-1, 2)
            ok = np.ones(len(g), bool)
            for t in (a, b):
                s = [x2(t[(q + 1) % 3] - t[q], g - t[q]) for q in range(3)]
                ok &= np.all([x > 1e-7 for x in s], 0) | np.all([x < -1e-7 for x in s], 0)
            area = ok.mean() * (h - l).prod()
            if area > 1e-5:
                q = T[i, 0] + g[ok][:, :1] * u + g[ok][:, 1:] * v
                if {names[i], names[k]} <= LOADS and names[i] != names[k] or buried(T[(~load) | (names == names[i]) | (names == names[k])], q[len(q) // 2] + n * 0.006):
                    continue
                hits.append((area, n, q.min(0), q.max(0), names[i], names[k], float(c[k] @ n)))
    return hits


def buried(T, p):
    """True when p is inside a solid: a ray leaves more solids than it enters. Two rays out of three decide, as a cloth or a roof can be open."""
    votes = 0
    for d in np.array([[0.31, 0.52, 0.80], [-0.67, 0.29, 0.68], [0.23, -0.81, 0.54]]):
        e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-12
        f = np.where(ok, 1 / np.where(ok, det, 1), 0)
        w = p - T[:, 0]
        a = f * (w * h).sum(1)
        q = np.cross(w, e1)
        b, t = f * (q @ d), f * (e2 * q).sum(1)
        hit = ok & (a > 0) & (b > 0) & (a + b < 1) & (t > 1e-6)
        votes += -np.sign(det[hit]).sum() > 0
    return votes >= 2


def main():
    a = sys.argv[1:]
    show = int(a[a.index("--list") + 1]) if "--list" in a else 0
    kinds = [x for x in a if x in KINDS] or KINDS
    bad = False
    for kind in kinds:
        hits = flush(os.path.join(HERE, "staged", kind + ".glb"))
        groups = {}
        for area, n, l, h, p, q, _ in hits:
            ax = int(np.abs(n).argmax())
            key = ("%s%s" % ("+-"[int(n[ax] < 0)], "xyz"[ax]), round(float(l[ax]), 2)) if abs(n[ax]) > 0.99 else ("slope", 0)
            g = groups.setdefault(key, [0, l, h])
            groups[key] = [g[0] + area, np.minimum(g[1], l), np.maximum(g[2], h)]
        worst = max((g[0] for g in groups.values()), default=0)
        bad |= worst > LIMIT
        print("%-12s %6.2f m2 in one plane with another face, the worst place %.2f  %s" % (kind, sum(h[0] for h in hits), worst, "FAIL" if worst > LIMIT else "ok"))
        for (way, at), (area, l, h) in sorted(groups.items(), key=lambda g: -g[1][0])[:show]:
            print("   %5.2f m2 facing %-5s x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (area, way, l[0], h[0], l[1], h[1], l[2], h[2]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
