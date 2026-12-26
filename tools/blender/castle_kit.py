"""Pieces the middle castle is made of, outside (build_castle.py) and in (build_castle_interior.py), so that the other castles and the Labyrinth
can use them: walls with holes, round-headed openings, stairs, battlements, vaults, trusses.

The castle's own frame is the plan's (docs/art/sheets/castle.md, data/castle.json): metres, x east, y up, z towards the gate. Blender's is Z up with
the front on -Y, so a plan point (x, y, z) is Blender's (x, -z, y): `P` turns one into the other, and every piece here is given in plan numbers.
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402

rng = bh.rng
UP = Vector((0, 0, 1))
FACE = {"n": 90, "s": -90, "e": 0, "w": 180}          # the compass way a thing looks, as round_kit.facing wants it (north is -z, away from the gate)
WANT = {"n": (0, 1, 0), "s": (0, -1, 0), "e": (1, 0, 0), "w": (-1, 0, 0)}


def P(x, y, z):
    return Vector((x, -z, y))


def D(x, y, z):
    """A direction in plan terms."""
    return Vector((x, -z, y))


def at(x, y, z, look):
    """The frame a window or a door is set in: standing at (x, y, z) and looking `look`."""
    return K.facing(P(x, y, z), FACE[look])


def box(B, tile, x0, x1, y0, y1, z0, z1, bevel=0.0, ref=1.0, orient=None, **k):
    return B.box(tile, P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(z1 - z0), abs(y1 - y0)), bevel=bevel, ref=ref, orient=orient, **k)


def course(B, tile, x0, x1, y0, y1, z0, z1, each=1.5, **k):
    """A long box laid as a row of stones along its longest way, so that its tile is never stretched."""
    spans = [(x0, x1), (y0, y1), (z0, z1)]
    way = max(range(3), key=lambda i: abs(spans[i][1] - spans[i][0]))
    a, b = spans[way]
    n = max(1, round(abs(b - a) / each))
    for i in range(n):
        spans[way] = (a + (b - a) * i / n, a + (b - a) * (i + 1) / n)
        box(B, tile, *spans[0], *spans[1], *spans[2], **k)


def quad(B, tile, ps, want, ref=1.0, orient=None):
    """One flat face through plan points, facing the plan direction `want`."""
    f = B.quad([B.bm.verts.new(P(*p)) for p in ps], D(*want))
    B.assign([f], tile, ref=ref, orient=orient)
    return f


def wall(B, tile, a, b, y0, y1, look, ref=3.0, holes=(), roof=None, step=2, off=0.0, voff=0.0):
    """A flat wall from plan point a=(x, z) to b, looking `look`, its courses unbroken, with square `holes` [(from, to, bottom, top)] left in it,
    measured in metres from a. `roof`: (ends, middle) makes a gable of it."""
    (xa, za), (xb, zb) = a, b
    L = math.hypot(xb - xa, zb - za)
    ux, uz = (xb - xa) / L, (zb - za) / L

    def piece(u0, u1, v0, v1, rf=None):
        if u1 - u0 > 1e-4 and v1 - v0 > 1e-4:
            K.flat_wall(B, tile, P(xa + ux * u0, 0, za + uz * u0), P(xa + ux * u1, 0, za + uz * u1), v0, v1, WANT[look], ref=ref, roof=rf, step=step, off=off + u0, voff=voff)
    us = sorted({0, L, *[h[0] for h in holes], *[h[1] for h in holes]})
    for u0, u1 in zip(us, us[1:]):
        m, v = (u0 + u1) / 2, y0
        for h in sorted((h for h in holes if h[0] < m < h[1]), key=lambda h: h[2]):
            piece(u0, u1, v, h[2])
            v = h[3]
        piece(u0, u1, v, y1)
    if roof:
        piece(0, L, y1, y1 + 1e-3)
        K.flat_wall(B, tile, P(xa, 0, za), P(xb, 0, zb), y1, y1, WANT[look], ref=ref, roof=roof, step=step, off=off, voff=voff)


def merlons(B, tile, x0, x1, z0, z1, y, h=1.2, w=1.1, n=None):
    """Battlements along the longer way of a strip of wall top."""
    along_x = (x1 - x0) > (z1 - z0)
    L = (x1 - x0) if along_x else (z1 - z0)
    n = n or max(1, int(L // (2 * w)))
    for i in range(n):
        c = (x0 if along_x else z0) + (i + 0.5) * L / n
        q = (c - w / 2, c + w / 2, z0, z1) if along_x else (x0, x1, c - w / 2, c + w / 2)
        box(B, tile, q[0], q[1], y - 0.02, y + h, q[2], q[3], bevel=0.05, ref=2.4)
    if along_x:
        course(B, tile, x0, x1, y - 0.02, y + 0.35, z0 + 0.04, z1 - 0.04, each=2.2, ref=3.0)
    else:
        course(B, tile, x0 + 0.04, x1 - 0.04, y - 0.02, y + 0.35, z0, z1, each=2.2, ref=3.0)


def ring_merlons(B, tile, x, z, r, y, n=10, h=1.1, t=0.6):
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        rr = r - t / 2
        wide = 2 * math.pi * r / n * 0.55
        B.box(tile, P(x + rr * math.cos(a), y + h / 2 - 0.02, z - rr * math.sin(a)), (t, wide, h), rotm=Matrix.Rotation(a, 3, "Z"), bevel=0.05, ref=2.4)
    K.round_wall(B, tile, (x, -z), [(r - 0.04, y - 0.02), (r - 0.04, y + 0.35), (r - t + 0.04, y + 0.35), (r - t + 0.04, y)], n=32, ref=3.0, smooth=False)


def corbels(B, tile, x, z, r0, r1, y, n=20, h=0.55):
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = (r0 + r1) / 2
        B.box(tile, P(x + rr * math.cos(a), y - h / 2, z - rr * math.sin(a)), (r1 - r0 + 0.05, 0.34, h), rotm=Matrix.Rotation(a, 3, "Z"), ref=2.4)


def stair(B, tile, axis, at0, at1, lo, hi, y0, y1, n, side=None, ref=2.0, solid=True, under=None):
    """A flight between two places on `axis` ('x' or 'z'), climbing from y0 at at0 to y1 at at1, between lo and hi across it. `side`: the tile of its flanks."""
    d = (at1 - at0) / n
    r = (y1 - y0) / n
    base = min(y0, y1)
    for i in range(n):
        a, b = sorted((at0 + d * i, at0 + d * (i + 1)))
        top = y0 + r * (i + 1) if r > 0 else y0 + r * i
        bot = base if solid else top - abs(r) - 0.12
        q = (a, b, bot, top, lo, hi) if axis == "x" else (lo, hi, bot, top, a, b)
        t = (q[0], q[1], top, q[4], q[5])
        w = (b - a)
        # tread, riser and the two flanks; nothing that nobody sees
        x0, x1, zz0, zz1 = t[0], t[1], t[3], t[4]
        quad(B, tile, [(x0, top, zz0), (x1, top, zz0), (x1, top, zz1), (x0, top, zz1)], (0, 1, 0), ref=ref)
        front = at0 + d * i
        s = -1 if d * r > 0 else 1
        if r < 0:
            front = at0 + d * (i + 1)
        lowr = top - abs(r) - 0.005
        if axis == "x":
            quad(B, tile, [(front, lowr, lo), (front, lowr, hi), (front, top, hi), (front, top, lo)], (s, 0, 0), ref=ref)
        else:
            quad(B, tile, [(lo, lowr, front), (hi, lowr, front), (hi, top, front), (lo, top, front)], (0, 0, s), ref=ref)
        if side:
            for c, sg in ((lo, -1), (hi, 1)):
                if axis == "x":
                    quad(B, side, [(a, bot, c), (b, bot, c), (b, top, c), (a, top, c)], (0, 0, sg), ref=3.0)
                else:
                    quad(B, side, [(c, bot, a), (c, bot, b), (c, top, b), (c, top, a)], (sg, 0, 0), ref=3.0)
    if under:
        pass


def arch_head(B, tile, w, spring, kind="round", rise=None):
    """The outline of an opening's head from the right springing to the left: [(x, y)], round or pointed."""
    h = w / 2
    if kind == "round":
        n = 10
        return [(h * math.cos(math.pi * i / n), spring + h * math.sin(math.pi * i / n)) for i in range(n + 1)]
    rise = rise or w * 0.85                                 # pointed: two arcs that meet at the top
    r = (h * h + rise * rise) / (2 * h)
    n = 6
    t1 = math.atan2(rise, r - h)
    one = [(h - r + r * math.cos(t1 * i / n), spring + r * math.sin(t1 * i / n)) for i in range(n + 1)]
    return one + [(-x, y) for x, y in one[-2::-1]]


def opening(B, w, sill, spring, top, depth, stone="stone", trim="stone", kind="round", ref=3.0, rim=0.24, splay=0.0, back=None, floor=True, jamb=True):
    """The dressed hole of a door or a window, in a frame set by `at` with its foot on the frame's floor and looking -Y (out of the wall, into the
    room): the corners above the arch filled in, the hole's sides, and a rim of dressed stones. The wall must have a square hole w wide from `sill` to
    `top`. `back`: a tile that closes it `depth` metres in."""
    pts = arch_head(B, stone, w, spring, kind)
    h = w / 2
    # the corners between the arch and the square hole
    for s in (0, 1):
        side = [p for p in pts if (p[0] >= -1e-6 if s == 0 else p[0] <= 1e-6)]
        if s == 1:
            side = side[::-1]
        sx = 1 if s == 0 else -1
        for (xa, ya), (xb, yb) in zip(side, side[1:]):
            vs = [B.bm.verts.new(q) for q in ((xa, 0, ya), (xb, 0, yb), (xb, 0, top), (xa, 0, top))]
            if abs(xa - xb) < 1e-5:
                continue
            f = B.quad(vs, (0, -1, 0))
            B.assign([f], stone, ref=ref)
    # its sides, going in
    line = [(h, sill)] + pts + [(-h, sill)]
    kx = (h + splay) / h if splay else 1.0
    kx = (h - splay) / h if splay else 1.0
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        if abs(xa - xb) + abs(ya - yb) < 1e-5:
            continue
        q = [(xa, 0, ya), (xb, 0, yb), (xb * kx, depth, yb), (xa * kx, depth, ya)]
        mid = Vector((-(xa + xb) / 2, 0, spring - (ya + yb) / 2 if (ya + yb) / 2 > spring else 0))
        B.assign([B.quad([B.bm.verts.new(p) for p in q], mid)], stone, ref=ref)
    if floor:
        B.assign([B.quad([B.bm.verts.new(p) for p in ((-h, 0, sill), (h, 0, sill), (h * kx, depth, sill), (-h * kx, depth, sill))], (0, 0, 1))], stone, ref=ref)
    if back:
        poly = [(x * kx, depth - 0.01, y) for x, y in line]
        B.assign([B.quad([B.bm.verts.new(p) for p in poly], (0, -1, 0))], back, ref=ref)
    # the rim
    if rim:
        n = max(1, round((spring - sill) / 0.5))
        for s in (-1, 1):
            if not jamb:
                break
            for i in range(n):
                wide = rim + (0.10 if i % 2 else 0)
                a, b = sill + (spring - sill) * i / n, sill + (spring - sill) * (i + 1) / n
                B.box(trim, (s * (h + wide / 2 - 0.02), 0.02, (a + b) / 2), (wide, 0.14, b - a - 0.012), ref=2.0)
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            L = math.hypot(xb - xa, yb - ya)
            a = math.atan2(yb - ya, xb - xa)
            nx, ny = (yb - ya) / L, -(xb - xa) / L
            if nx * mx + ny * (my - spring) < 0:
                nx, ny = -nx, -ny
            B.box(trim, (mx + nx * (rim / 2 - 0.02), 0.02, my + ny * (rim / 2 - 0.02)), (L * (1 + rim / max(w, 0.5) * 0.75), 0.14, rim), rotm=Matrix.Rotation(-a, 3, "Y"), ref=2.0)


def barrel_vault(B, tile, axis, a0, a1, lo, hi, spring, rise=None, n=12, ref=3.0, cut=1.5):
    """A round (or flattened) stone ceiling along `axis` between a0 and a1, from lo to hi across it."""
    c, h = (lo + hi) / 2, (hi - lo) / 2
    rise = rise or h
    pts = [(c + h * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    m = max(1, round((a1 - a0) / cut))
    for (u0, y0), (u1, y1) in zip(pts, pts[1:]):
        for j in range(m):
            p, q = a0 + (a1 - a0) * j / m, a0 + (a1 - a0) * (j + 1) / m
            ps = [(p, y0, u0), (q, y0, u0), (q, y1, u1), (p, y1, u1)] if axis == "x" else [(u0, y0, p), (u0, y0, q), (u1, y1, q), (u1, y1, p)]
            mu, my = (u0 + u1) / 2, (y0 + y1) / 2
            want = (0, spring - my - 0.01, c - mu) if axis == "x" else (c - mu, spring - my - 0.01, 0)
            f = quad(B, tile, ps, want, ref=ref)
            f.smooth = True
    return pts


def vault_end(B, tile, axis, a, lo, hi, spring, look, rise=None, n=12, ref=3.0):
    """The wall that closes a vault's end, above its springing."""
    c, h = (lo + hi) / 2, (hi - lo) / 2
    rise = rise or h
    pts = [(c + h * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (u0, y0), (u1, y1) in zip(pts, pts[1:]):
        ps = [(a, spring, u0), (a, spring, u1), (a, y1, u1), (a, y0, u0)] if axis == "x" else [(u0, spring, a), (u1, spring, a), (u1, y1, a), (u0, y0, a)]
        ps = [p for i, p in enumerate(ps) if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) > 1e-5 for q in ps[:i])]
        if len(ps) > 2:
            w = {"n": (0, 0, -1), "s": (0, 0, 1), "e": (1, 0, 0), "w": (-1, 0, 0)}[look]
            quad(B, tile, ps, w, ref=ref)


# ------------------------------------------------------------------ a smaller file
def pack(path, squeeze=()):
    """Make a finished glb about 40% smaller, with nothing a phone can see changed: normals as signed bytes and picture positions as 16-bit fractions
    (KHR_mesh_quantization, which the game's glTF loader reads), and for the nodes whose names start with one of `squeeze` the corners' places as
    16-bit fractions of the mesh's own box too (the node then carries the scale; never for a node that turns about its own origin)."""
    import json
    import struct
    import numpy as np
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + n])
    blob = data[28 + n:]
    views, accs = j["bufferViews"], j["accessors"]
    raw = [bytearray(blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]) for v in views]
    done = set()

    def floats(a, w):
        acc = accs[a]
        return np.frombuffer(bytes(raw[acc["bufferView"]]), dtype="<f4", count=acc["count"] * w, offset=acc.get("byteOffset", 0)).reshape(-1, w)

    def put(a, arr, kind, typ, stride, norm=True):
        acc = accs[a]
        raw[acc["bufferView"]] = bytearray(arr.tobytes())
        acc["componentType"], acc["type"] = kind, typ
        if norm:
            acc["normalized"] = True
        for k in ("min", "max"):
            acc.pop(k, None)
        views[acc["bufferView"]]["byteStride"] = stride
    used = {}
    for nd in j["nodes"]:
        if "mesh" in nd:
            used.setdefault(nd["mesh"], []).append(nd)
    for mi, mesh in enumerate(j["meshes"]):
        nds = used.get(mi, [])
        sq = len(nds) == 1 and nds[0].get("name", "").startswith(tuple(squeeze)) and not nds[0].get("children") and "rotation" not in nds[0] and "scale" not in nds[0] if squeeze else False
        if sq:
            ps = [floats(p["attributes"]["POSITION"], 3) for p in mesh["primitives"]]
            lo = np.min([p.min(axis=0) for p in ps], axis=0)
            size = float(max(np.max([p.max(axis=0) for p in ps], axis=0) - lo)) or 1.0
        for p in mesh["primitives"]:
            at = p["attributes"]
            if at["NORMAL"] not in done:
                done.add(at["NORMAL"])
                q = np.zeros((accs[at["NORMAL"]]["count"], 4), dtype=np.int8)
                q[:, :3] = np.clip(np.rint(floats(at["NORMAL"], 3) * 127), -127, 127)
                put(at["NORMAL"], q, 5120, "VEC3", 4)
            if "TEXCOORD_0" in at and at["TEXCOORD_0"] not in done:
                done.add(at["TEXCOORD_0"])
                u = floats(at["TEXCOORD_0"], 2)
                if u.min() >= 0 and u.max() <= 1:
                    put(at["TEXCOORD_0"], np.rint(u * 65535).astype("<u2"), 5123, "VEC2", 4)
            if sq and at["POSITION"] not in done:
                done.add(at["POSITION"])
                f = np.zeros((accs[at["POSITION"]]["count"], 4), dtype="<u2")
                f[:, :3] = np.rint((floats(at["POSITION"], 3) - lo) / size * 65535)
                put(at["POSITION"], f, 5123, "VEC3", 8)
                acc = accs[at["POSITION"]]
                acc["min"], acc["max"] = [int(v) for v in f[:, :3].min(axis=0)], [int(v) for v in f[:, :3].max(axis=0)]
        if sq:
            t = nds[0].get("translation", [0, 0, 0])
            nds[0]["translation"] = [float(t[i] + lo[i]) for i in range(3)]
            nds[0]["scale"] = [size] * 3
    for k in ("extensionsUsed", "extensionsRequired"):
        j[k] = sorted(set(j.get(k, [])) | {"KHR_mesh_quantization"})
    out = b""
    for v, c in zip(views, raw):
        v["byteOffset"], v["byteLength"] = len(out), len(c)
        out += bytes(c) + b"\0" * (-len(c) % 4)
    j["buffers"][0]["byteLength"] = len(out)
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(out), 0x004E4942) + out)
