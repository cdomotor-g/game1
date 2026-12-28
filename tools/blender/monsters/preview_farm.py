"""Pictures and a film of the horse, donkey, pig, dog and hen at the sizes the game gives them. The stage is preview_animals.py's.

    <python with bpy> preview_farm.py -- stills OUTDIR [animal ...]     side, front, back, corner, the face from the front and the corner, the old body
    <python with bpy> preview_farm.py -- family OUTDIR                  all of them beside the cow
    <python with bpy> preview_farm.py -- film OUTDIR PART PARTS [pet]   the film's frames, or the hero's own dog's (share the work: run PARTS of these at once)
    <python with bpy> preview_farm.py -- join OUTDIR FILE.mp4 [pet]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview_animals as P  # noqa: E402

FPS = 24
# metres to a unit of the file, as docs/js/wildlife.js works it out from data/husbandry.json
UNIT = {"cow": 2.31 / 8.07, "sheep": 1.43 / 5.92, "horse": 2.31 / 5.82, "horse-grey": 2.31 / 5.82, "donkey": 1.76 / 4.72, "pig": 1.43 / 9.97, "dog": 0.58 / 2.93, "dog-red": 0.58 / 2.93,
        "pet": 0.58 / 2.93, "pet-red": 0.58 / 2.93, "hen": 0.396 / 2.83}
# in the file's units: the middle of the animal, how far off to stand, the middle of the face, how far off for that; the body it replaces
VIEW = {"horse": ((0, -0.55, 2.42), 16.5, (0, -2.80, 3.95), 5.6, "horse"), "horse-grey": ((0, -0.55, 2.42), 16.5, (0, -2.80, 3.95), 5.6, "horse-white"),
        "donkey": ((0, -0.55, 2.02), 13.6, (0, -2.40, 3.12), 5.4, "donkey"), "pig": ((0, -0.5, 2.55), 23.5, (0, -4.4, 3.35), 10.5, "pig"),
        "dog": ((0, -0.42, 1.45), 10.0, (0, -2.0, 2.47), 3.3, "husky"), "dog-red": ((0, -0.42, 1.45), 10.0, (0, -2.0, 2.47), 3.3, "shiba"),
        "pet": ((0, -0.42, 1.45), 10.0, (0, -2.0, 2.47), 3.3, None), "pet-red": ((0, -0.42, 1.45), 10.0, (0, -2.0, 2.47), 3.3, None),
        "hen": ((0, 0.0, 1.52), 9.6, (0, -1.0, 2.52), 2.9, None)}
SIDES = (("side", (-1, 0, .06)), ("front", (0, -1, .08)), ("back", (0, 1, .1)), ("corner", (-.8, -1, .22)))
ACTS = [("Standing", "idle", 2.4), ("Walking", "walk", 3.0), ("Running", "run", 2.2), ("Feeding", "graze", 3.0), ("Down", "down", 1.5)]
CLIP = {"idle": "Idle", "walk": "Walk", "run": "Gallop", "graze": "Eating", "down": "Death"}
OWN = {"pig": {"run": "Run", "graze": "Idle"}}
CAST = [([("horse", (-1.25, -0.2, 0)), ("horse-grey", (0.15, 0.35, 0)), ("donkey", (1.35, -0.1, 0))], (0, -0.1, 0.92), 10.4),
        ([("pig", (-0.95, 0.15, 0)), ("dog", (-0.15, 0.05, 0)), ("dog-red", (0.45, 0.35, 0)), ("hen", (0.85, -0.15, 0)), ("hen", (1.28, 0.30, 0))], (0.05, 0.05, 0.36), 5.6)]

PETS = [([("pet", (-0.30, 0.05, 0)), ("pet-red", (0.32, 0.0, 0))], (0.0, 0.02, 0.30), 3.5)]


def model(n):
    return os.path.join(HERE, "staged", "animal-%s.glb" % n)


def stills(out, *which):
    for n in which or VIEW:
        mid, far, face, near, old = VIEW[n]
        sc, cam = P.stage(640, 520, 24, 4)
        P.bring(model(n), 1.0)
        for v, d in SIDES:
            P.aim(cam, d, mid, far)
            P.shoot(sc, os.path.join(out, "%s-%s.png" % (n, v)))
        for v, d in (("face", (0, -1, .05)), ("face2", (-.8, -1, .12))):
            P.aim(cam, d, face, near)
            P.shoot(sc, os.path.join(out, "%s-%s.png" % (n, v)))
        if old:
            sc, cam = P.stage(640, 520, 24, 4)
            arm, _ = P.bring(os.path.join(P.OLD, old + ".glb"), 1.0)
            P.bpy.context.view_layer.update()
            pts = [o.matrix_world @ P.Vector(c) for o in P.bpy.data.objects if o.type == "MESH" and o.parent for c in o.bound_box]
            lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
            size = max(hi[1] - lo[1], hi[2] - lo[2])
            P.aim(cam, SIDES[3][1], [(a + b) / 2 for a, b in zip(lo, hi)], size * 2.75)
            P.shoot(sc, os.path.join(out, n + "-old.png"))


def pose(arm, act, t):
    ad = arm.animation_data
    ad.action = act
    if act.slots:
        ad.action_slot = act.slots[0]
    P.bpy.context.scene.frame_set(int(t), subframe=t % 1)
    return {p.name: p.matrix_basis.copy() for p in arm.pose.bones}


def family(out):
    sc, cam = P.stage(1360, 620, 32, 4)
    cast = [("cow", (-2.55, 0.5, 0)), ("horse", (-1.05, 0.9, 0)), ("horse-grey", (0.25, 1.1, 0)), ("donkey", (1.45, 0.6, 0)), ("sheep", (2.45, 0.3, 0)),
            ("pig", (-1.65, -1.2, 0)), ("dog", (-0.55, -1.35, 0)), ("dog-red", (0.10, -1.05, 0)), ("hen", (0.70, -1.65, 0)), ("hen", (1.15, -1.30, 0))]
    for n, at in cast:
        P.bring(model(n), UNIT[n], at, math.radians(-18))
    P.aim(cam, (-.10, -1, .24), (-0.25, -0.2, 0.66), 13.6)
    P.shoot(sc, os.path.join(out, "family.png"))


def film(out, part, parts, cast_=CAST):
    f = 0
    n_scene = sum(int(s * FPS) for _, _, s in ACTS)
    for cast, mid, far in cast_:
        sc, cam = P.stage(704, 396, 6, 1)
        sc.render.use_persistent_data = True
        A = [(n, *P.bring(model(n), UNIT[n], at)) for n, at in cast]
        g = 0
        for cap, move, secs in ACTS:
            for i in range(int(secs * FPS)):
                if f % parts == part:
                    poses = []
                    for k, (n, arm, acts) in enumerate(A):
                        act = acts[dict(CLIP, **OWN.get(n, {}))[move]]
                        L = act.frame_range[1] - act.frame_range[0]
                        t = min(i, L) if move == "down" else (i * (1.3 if move == "graze" else 1.0) + 0.37 * k * L) % L
                        poses.append(pose(arm, act, t))
                    for (n, arm, _), ps in zip(A, poses):
                        arm.animation_data.action = None
                        for p in arm.pose.bones:
                            p.matrix_basis = ps[p.name]
                    ang = math.radians(-58 + 190 * g / n_scene)
                    P.aim(cam, (math.sin(ang), -math.cos(ang), 0.22), mid, far)
                    P.shoot(sc, os.path.join(out, "f%04d.png" % f))
                f += 1
                g += 1


def join(out, path, cast_=CAST):
    P.FILM = [(c, None, None, s) for _ in cast_ for c, _, s in ACTS]
    P.join(out, path)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(a[1], exist_ok=True)
    {"stills": lambda: stills(*a[1:]), "family": lambda: family(a[1]), "film": lambda: film(a[1], int(a[2]), int(a[3]), PETS if "pet" in a else CAST), "join": lambda: join(a[1], a[2], PETS if "pet" in a else CAST)}[a[0]]()
