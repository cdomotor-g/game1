"""Nine and the Drum, the dog sled (VEH-13), from docs/art/sheets/nine-and-the-drum.md: a long freight sled, a roped ochre load, a tall handlebar, and the dogs' harness.

    python tools/blender/vehicles-3/build_nine_and_the_drum.py          # writes staged/nine-and-the-drum.glb and staged/dog-harness.glb, and checks them

`brake` (the iron claw) turns down about X, `lantern` swings about X. `cargo-half` is shown in place of `cargo-full`. dog-harness.glb is fitted to the game's own husky in its rest
pose, in the husky file's own units; each strap point carries the weights of the nearest point of the dog, so it runs with it (scene_nine_and_the_drum.py does that on load).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "airships"))
import bpy  # noqa: E402
import air_kit as A  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, box, beam, lathe, tube, sweep, panel, post, quad  # noqa: E402

CFG = {
    "id": "nine-and-the-drum", "seed": 13,
    "materials": {
        "wood": (A.tex_grain(1.3, 12, .10), "#a27846", .8, 256),
        "bent": (A.tex_grain(1.0, 7, .08), "#b0844e", .8, 128),
        "plank": (A.tex_grain(1.5, 23, .14), "#8d6a43", .8, 128),
        "canvas": ("canvas", "#c69650", .55, 256),
        "grey": ("canvas", "#8b867e", .4, 128),
        "rope": (A.C.tex_rope, "#c3a672", .25, 64),
        "iron": ("iron", "#4a4643", .5, 64),
        "steel": ("iron", "#8f8b84", .5, 64),
        "red": ("leather", "#a8452f", .5, 64),
        "brass": ("iron", "#d2a545", .4, 64),
        "glow": (A.tex_glass, "#f3cf84", .3, 64),
        "dark": (None, "#1d1a18", .5, 64),
    },
    "glow": ("glow",), "stain": {"canvas": (.20, .55), "wood": (.12, .7), "plank": (.16, .5)}, "floor": .5, "reach": 1.0, "tris": 10000, "mb": 1.0, "moving_out": ("cargo-half",),
    "sizes": [("bow to footboards", "hi.y - lo.y", 3.24, .06), ("handlebar off the snow", "hi.z", 1.45, .03), ("top of the load", "b['cargo-full'][1].z", 1.12, .04), ("across", "hi.x - lo.x", 1.02, .08), ("runners on the snow", "lo.z", 0, .01)],
}
try:
    A.begin(CFG)
except Exception as e:                                               # no leather swatch: the harness takes plain grain
    CFG["materials"]["red"] = (A.tex_grain(.6, 3, .04), "#a8452f", .5, 64)
    A.begin(CFG)
WO, BE, PK, CV, GY, RO, IR, ST, RD, BR, GW, DK = (CAT[n] for n in ("wood", "bent", "plank", "canvas", "grey", "rope", "iron", "steel", "red", "brass", "glow", "dark"))
V = lambda *p: Vector(p)
lerp = lambda a, b, t: a + (b - a) * t
rr = A.rng
B = Part("nine-and-the-drum")

# ------------------------------------------------------------------ runners: one bent ash bar a side, up and over at the front to meet in a round bow
RX = .36
path = [V(RX, 1.80, .055), V(RX, 1.2, .055), V(RX, .5, .055), V(RX, -.2, .055), V(RX, -.72, .055), V(RX, -.94, .072), V(RX, -1.10, .125), V(RX, -1.235, .215), V(RX * .99, -1.325, .33),
        V(RX * .95, -1.37, .46), V(RX * .84, -1.39, .58), V(RX * .62, -1.40, .675), V(RX * .33, -1.40, .725), V(0, -1.40, .74)]
ring = path + [V(-p.x, p.y, p.z) for p in reversed(path[:-1])]
axes = []
for i, p in enumerate(ring):
    d = (ring[min(i + 1, len(ring) - 1)] - ring[max(i - 1, 0)]).normalized()
    c = V(0, .30, .36)                                                # the inside of the bend
    n = (c - p) if abs(p.x) < RX * .99 or p.y < -.8 else Z
    n = (n - d * n.dot(d)).normalized()
    k = min(1, max(0, (-.75 - p.y) / .6))
    axes.append((d.cross(n), n))
sweep(B, BE, ring, axes, .034, .034)
for sg in (1, -1):                                                    # iron shoes, turned up over the ends
    sh = [V(sg * p.x, p.y, p.z) for p in path[:10]]
    ax = [axes[i] if sg > 0 else (V(-axes[i][0].x, axes[i][0].y, axes[i][0].z), V(-axes[i][1].x, axes[i][1].y, axes[i][1].z)) for i in range(10)]
    sweep(B, IR, [p - a[1] * .044 for p, a in zip(sh, ax)], ax, .039, .011)
    for y in (1.68, .95, .1, -.6):
        for dx in (1, -1):
            A.rivet(B, ST, V(sg * RX + dx * .038, y, .02), X * dx, .022, .008)
    # the footboards: a tread nailed on each runner behind the bed
    box(B, PK, (sg * RX, 1.55, .102), (.115, .44, .026))
    for y in (1.40, 1.50, 1.60, 1.70):
        box(B, DK, (sg * RX, y, .119), (.10, .018, .010), skip=(0,))
# the cross-bar of the bow, lashed, and the ring the traces make fast to
beam(B, BE, V(-RX * .97, -1.345, .40), V(RX * .97, -1.345, .40), .045, .05, up=Z)
for sg in (1, -1):
    for q in (-.028, 0, .028):
        A.ring_bar(B, RO, V(sg * RX * .95, -1.352 + .002, .40 + q), Z, .052, .010, seg=8, sides=3)

# ------------------------------------------------------------------ posts, cross-bearers and the bed
BZ = .40
for y in (-.86, 0, .92):
    for sg in (1, -1):
        post(B, WO, V(sg * RX, y, .085), V(sg * .335, y, BZ - .06), .062, .085, up=Y)
        for z in (.13, BZ - .10):
            A.rivet(B, ST, V(sg * (RX + .024), y, z), X * sg, .026, .012)
            A.rivet(B, ST, V(sg * RX, y - .046, z), -Y, .022, .010)
        for q in (0, .022, .044):                                    # rope lashings where a post meets its bearer
            A.ring_bar(B, RO, V(sg * .335, y, BZ - .115 + q - .03), Z, .058, .010, seg=8, sides=3)
    beam(B, WO, V(-.43, y, BZ - .035), V(.43, y, BZ - .035), .075, .055, up=Z)
    for sg in (1, -1):                                               # a knee each side
        beam(B, WO, V(sg * RX, y + .03, .13), V(sg * RX, y + (.30 if y < .5 else -.30), BZ - .02), .035, .035, up=X, ends=False)
for sg in (1, -1):
    post(B, WO, V(sg * .385, -1.24, BZ + .012), V(sg * .385, 1.24, BZ + .012), .05, .06)
W = .70 / 6
for k in range(6):                                                   # six planks, a finger apart
    x = -.35 + W * (k + .5)
    B.tone = rr.uniform(.86, 1.10)
    e = rr.uniform(-.015, .015)
    post(B, PK, V(x, -1.20 + e, BZ + .012), V(x, 1.21 + e, BZ + .012), W - .010, .028)
    for y in (-.86, 0, .92):
        A.rivet(B, IR, V(x, y, BZ + .025), Z, .014, .005)
B.tone = 1.0
for sg in (1, -1):                                                   # from the bed's nose to the bow: two rope stays, hauled tight
    A.rope(B, V(sg * .36, -1.20, BZ + .02), V(sg * RX * .93, -1.375, .53), .013, c="rope")
    for q in range(3):
        A.ring_bar(B, RO, V(sg * .385, -1.17 + q * .022, BZ + .012), Y, .044, .009, seg=8, sides=3)

# ------------------------------------------------------------------ handlebar
HT = V(0, 1.30, 1.42)
for sg in (1, -1):
    foot, top = V(sg * RX, 1.14, .09), V(sg * .40, 1.30, 1.40)
    post(B, WO, foot, top + Z * .035, .046, .060, up=Y)
    at = lambda z: foot.lerp(top, (z - .09) / 1.31)
    beam(B, WO, at(1.26) + X * sg * .042, V(sg * .435, .56, BZ + .03), .036, .046, up=X * sg)
    A.rivet(B, ST, at(1.26) + X * sg * .066, X * sg, .032, .014)
    A.rivet(B, ST, V(sg * .456, .60, BZ + .065), X * sg, .032, .014)
    for q in range(5):                                               # lashings: at the bed, and the grips on the bar
        A.ring_bar(B, RO, at(BZ + .035 + q * .021), top - foot, .046, .011, seg=8, sides=3)
    for q in range(4):
        A.ring_bar(B, RO, top + V(sg * (-.022 + q * .018) - sg * .005, 0, .018), X, .040, .010, seg=8, sides=3)
    lathe(B, RD, V(sg * .13 if sg > 0 else -.31, HT.y, HT.z), X, Y, [(0, .0305, .0305), (.18, .0305, .0305)], sides=8)
lathe(B, BE, V(-.475, HT.y, HT.z), X, Y, [(0, 0, 0), (.004, .024, .024), (.02, .028, .028), (.93, .028, .028), (.946, .024, .024), (.95, 0, 0)], sides=8)
beam(B, WO, V(-.38, 1.215, .78), V(.38, 1.215, .78), .036, .05, up=Z)

# ------------------------------------------------------------------ brake: an iron claw on a treadle, hinged to the last bearer
K = Part("brake")
HK = V(0, 1.245, .30)
lathe(K, IR, HK - X * .20, X, Y, [(0, .018, .018), (.40, .018, .018)], sides=6, caps=(True, True))
for sg in (1, -1):
    beam(K, WO, HK + X * sg * .10, V(sg * .07, 1.72, .235), .04, .05, up=Z)
    box(B, IR, (sg * .20, 1.245, .33), (.03, .05, .13))
for q, y in enumerate((1.53, 1.60, 1.67)):
    beam(K, PK, V(-.13, y, .275 - q * .010), V(.13, y, .275 - q * .010), .052, .022, up=Z)
beam(K, IR, V(-.14, 1.73, .235), V(.14, 1.73, .235), .035, .035, up=Z)
for x in (-.12, -.04, .04, .12):
    tube(K, IR, [V(x, 1.725, .235), V(x * 1.02, 1.80, .235), V(x * 1.05, 1.845, .19), V(x * 1.05, 1.835, .12), V(x * 1.02, 1.80, .085)], [.014, .014, .013, .010, .002], sides=5)

# ------------------------------------------------------------------ lantern, on a hook under the crossbar
Ln = Part("lantern")
LO = V(.27, HT.y, HT.z - .03)
tube(Ln, IR, [LO + V(0, 0, .02), LO + V(0, .012, -.01), LO + V(0, 0, -.045)], [.005] * 3, sides=3)
g = LO + V(0, 0, -.285)
lathe(Ln, IR, g, Z, X, [(0, .052, .052), (.014, .055, .055), (.036, .050, .050), (.050, .030, .030), (.054, .036, .036)], sides=10, caps=(True, False))
lathe(Ln, GW, g + Z * .054, Z, X, [(0, .034, .034), (.03, .046, .046), (.07, .040, .040), (.095, .030, .030)], sides=10)
lathe(Ln, IR, g + Z * .146, Z, X, [(0, .034, .034), (.012, .046, .046), (.020, .030, .030), (.045, .026, .026), (.052, .032, .032), (.062, 0, 0)], sides=10, caps=(True, False))
for sg in (1, -1):
    tube(Ln, IR, [g + V(sg * .048, 0, .02), g + V(sg * .058, 0, .10), g + V(sg * .045, 0, .165)], [.005] * 3, sides=3)
    tube(Ln, IR, [g + V(sg * .045, 0, .16), g + V(sg * .038, 0, .215), g + V(0, 0, .243)], [.004] * 3, sides=3)
for z in (.085, .115):
    A.ring_bar(Ln, IR, g + Z * z, Z, .050, .003, seg=8, sides=3)

# ------------------------------------------------------------------ the load: a lumpy canvas bundle under a net, a grey blanket rolled in front of it
def bundle(name, y0, y1, H, wide, seed, ny=20, na=16, rings=6, lines=5, roll=True):
    P = Part(name)
    r = A.random.Random(seed) if hasattr(A, "random") else __import__("random").Random(seed)
    ph = [(r.uniform(0, 6.3), r.uniform(5, 13), r.uniform(2, 7)) for _ in range(5)]
    zb = BZ + .03

    def at(s, a, lift=0.0):
        """s: 0 to 1 along it, a: 0 to pi over it."""
        e = 1 - abs(2 * s - 1) ** 3.2
        fat = .30 + .70 * max(0, e) ** .55
        end = max(0, 1 - e) * .05
        lump = 1 + .018 * sum(math.sin(p + s * f + a * g) for p, f, g in ph)
        w = wide * fat * lump + lift
        h = H * (.42 + .58 * max(0, e) ** .55) * (1 + .5 * (lump - 1)) + lift
        ca, sa = math.cos(a), math.sin(a)
        x = w * math.copysign(abs(ca) ** .72, ca) * (1 - .05 * (1 - sa))
        return V(x, lerp(y0, y1, s) + (.5 - s) * end * 0, zb + h * abs(sa) ** .72)
    ss = [0.5 - .5 * math.cos(math.pi * i / ny) for i in range(ny + 1)]
    ss = [lerp(q, i / ny, .45) for i, q in enumerate(ss)]
    knots = [(i + .5) / rings for i in range(rings)]
    pinch = lambda s, a: -.024 * math.exp(-min(abs(s - k) for k in knots) ** 2 / .0006)          # the ropes bite in
    g0 = [[P.bm.verts.new(at(s, math.pi * j / na, pinch(s, 0) + (r.uniform(-.019, .019) if 0 < j < na else 0))) for j in range(na + 1)] for s in ss]
    was, P.smooth = P.smooth, True
    for i in range(ny):
        for j in range(na):
            P.face([g0[i][j], g0[i][j + 1], g0[i + 1][j + 1], g0[i + 1][j]], CV, V(0, lerp(y0, y1, .5), zb))
    for i, s in ((0, -1), (ny, 1)):                                  # its ends, gathered in
        q = P.bm.verts.new(V(0, lerp(y0, y1, 0 if s < 0 else 1) + s * .055, zb + H * .20))
        for j in range(na):
            P.face([g0[i][j], g0[i][j + 1], q], CV, V(0, lerp(y0, y1, .5), zb))
        P.face([g0[i][0], g0[i][na], q], CV, V(0, lerp(y0, y1, .5), zb))
    P.smooth = was
    for k in knots:                                                  # the net: ropes over, made fast under the side rails
        pts = [V(.415, lerp(y0, y1, k), BZ - .03)] + [at(k, math.pi * j / 10, .010) for j in range(11)] + [V(-.415, lerp(y0, y1, k), BZ - .03)]
        tube(P, RO, pts, [.0115] * len(pts), sides=3)
        for sg in (1, -1):
            A.ring_bar(P, RO, V(sg * .39, lerp(y0, y1, k), BZ + .012), Y, .042, .010, seg=8, sides=3)
    for q in range(lines):
        a = math.pi * (q + .55) / (lines + .1)
        pts = [at(s, a, .010) for s in [knots[0] * .15] + [lerp(knots[i], knots[i + 1], f) for i in range(rings - 1) for f in (0, .33, .67)] + [knots[-1], 1 - knots[0] * .15]]
        tube(P, RO, pts, [.0115] * len(pts), sides=3)
        for k in knots:
            p = at(k, a, .010)
            A.knot(P, p, .021, "rope")
    for s in (0, 1):                                                 # a rope round each end
        k = knots[0] * .15 if s == 0 else 1 - knots[0] * .15
        pts = [at(k, math.pi * j / 10, .010) for j in range(11)]
        tube(P, RO, pts, [.0115] * 11, sides=3)
    if roll:
        o, n, turns = V(-.33, y0 - .13, zb + .085), 26, 3.0
        prof = [(0, .078), (.02, .085), (.32, .088), (.64, .085), (.66, .078)]
        lathe(P, GY, o, X, Y, [(t, q, q) for t, q in prof], sides=12)
        for e, sx in ((0, -1), (.66, 1)):                            # its spiral ends
            c0 = o + X * e
            lathe(P, GY, c0, X * sx, Y, [(0, .078, .078), (-.012, .062, .062), (.004, .058, .058), (-.010, .040, .040), (.004, .036, .036), (-.006, .016, .016), (.004, .012, .012), (.004, 0, 0)], sides=12)
        for x in (.14, .52):
            A.ring_bar(P, RO, o + X * x, X, .092, .010, seg=12, sides=3)
    return P


CF = bundle("cargo-full", -.98, 1.09, .665, .405, 4)
CH = bundle("cargo-half", -.70, .62, .36, .385, 9, ny=16, rings=4)

pieces = {"nine-and-the-drum": (B, (0, 0, 0)), "cargo-full": (CF, (0, 0, BZ)), "cargo-half": (CH, (0, 0, BZ)), "brake": (K, tuple(HK)), "lantern": (Ln, tuple(LO))}
empties = {"driver": (0, 1.55, .12), "hands": tuple(HT), "trace": (0, -1.375, .40)}
ok = A.end(CFG, pieces, empties, os.path.join(HERE, "staged", "nine-and-the-drum.glb"))

# ------------------------------------------------------------------ the harness: straps laid on the husky's own shape
from mathutils.bvhtree import BVHTree  # noqa: E402

DOG = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "world", "models", "animals", "husky.glb"))


def dog_shape():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=DOG)
    new = [o for o in bpy.data.objects if o not in before]
    me = next(o for o in new if o.type == "MESH" and o.find_armature())
    arm = next(o for o in new if o.type == "ARMATURE")
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    ev = me.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = [me.matrix_world @ v.co for v in ev.vertices]
    fs = [tuple(p.vertices) for p in ev.polygons]
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return vs, fs


vs, fs = dog_shape()
T = BVHTree.FromPolygons(vs, fs)
HC = {"id": "dog-harness", "seed": 3, "materials": {k: CFG["materials"][k] for k in ("red", "brass", "iron")}, "floor": .75, "reach": 1.0, "tris": 1000, "mb": .25, "sizes": []}
A.begin(HC)
RD, BR, IR = CAT["red"], CAT["brass"], CAT["iron"]
Q = Part("dog-harness")


def loop(c, d, w=.13, n=18, lift=.030, t=.018):
    """A strap round the dog in the plane through c, square to d: found by looking outwards from c for the last skin in the way."""
    c, d = V(*c), V(*d).normalized()
    v = d.cross(X).normalized()
    pts, axes = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        o = X * math.cos(a) + v * math.sin(a)
        hit = T.ray_cast(c, o, 1.5)
        p = hit[0] if hit[0] is not None else c + o * .3
        pts.append(p + o * lift)
    # smooth it a little: leather spans the hollows
    pts = [pts[i] if (pts[i] - c).length >= ((pts[i - 1] + pts[(i + 1) % n]) / 2 - c).length else (pts[i - 1] + pts[(i + 1) % n]) / 2 for i in range(n)]
    for i in range(n):
        axes.append((d, (pts[i] - c).normalized()))
    sweep(Q, RD, pts, axes, w / 2, t, closed=True)
    return pts


def run(pts, up, w=.12, t=.018, lift=.032):
    """A strap along the skin: each point is dropped on to the dog from outside, along -up."""
    out, axes = [], []
    for p, u in zip(pts, up):
        p, u = V(*p), V(*u).normalized()
        hit = T.ray_cast(p + u * 1.2, -u, 2.4)
        out.append((hit[0] if hit[0] is not None else p) + u * lift)
    for i, u in enumerate(up):
        d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized()
        u = V(*u)
        u = (u - d * u.dot(d)).normalized()
        axes.append((d.cross(u), u))
    sweep(Q, RD, out, axes, w / 2, t)
    return out


def buckle(p, n, s=.10):
    n = V(*n).normalized()
    a = n.cross(X).normalized() if abs(n.x) < .9 else Z
    b = n.cross(a)
    c = [p + a * s * i + b * s * .8 * j + n * .03 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        beam(Q, BR, c[i], c[(i + 1) % 4], .03, .03, up=n)


collar = loop((0, -1.62, 2.34), (0, -.50, .86), .13)
chest = loop((0, -1.20, 1.98), (0, -.86, .50), .14, 20)
girth = loop((0, -.52, 1.76), (0, -1, .08), .12, 18)
back = run([(0, y, 2) for y in (-1.02, -.75, -.45, -.1, .25, .55, .74)], [(0, 0, 1)] * 7, .13)
for sg in (1, -1):
    side = run([(0, lerp(-1.42, .74, i / 9), lerp(1.66, 2.10, i / 9)) for i in range(10)], [(sg, 0, .9 * max(0, i / 9 - .5) * 2) for i in range(10)], .11)
    run([(0, lerp(-.52, .20, i / 5), lerp(1.86, 2.2, i / 5)) for i in range(6)], [(sg, 0, .25 + 1.2 * i / 5) for i in range(6)], .10)
buckle(collar[5], (0, -.8, -.4) if collar[5].y < -1.7 else (0, .6, .7), .085)
buckle(girth[0], (1, 0, 0))
buckle(girth[9], (-1, 0, 0))
ringp = back[-1] + V(0, .07, .02)
A.ring_bar(Q, IR, ringp, X, .085, .020, seg=10, sides=4)
ok2 = A.end(HC, {"dog-harness": (Q, (0, 0, 0))}, {"tug": tuple(ringp)}, os.path.join(HERE, "staged", "dog-harness.glb"))
sys.exit(0 if ok and ok2 else 1)
