"""Athena (CHR-21), disguised as old Mentor, as a 32 mm miniature that prints
with NO supports.

    python3 tools/minis/athena.py            # about 3 minutes
    python3 tools/minis/athena.py --draft    # coarse and quick, for posing

Writes docs/minis/athena-doorway.stl and a proof sheet under docs/minis/proof/
(git-ignored: a proof is a photograph, not the piece).

Read off her card plate, docs/art/renders/character-chr-21.png: an old Ithacan
in a patched grey-green cloak with the hood fallen behind his neck, a long
knee-length tunic belted with rope, rag-bound shins and old boots, leaning back
in a stone doorway with one foot crossed over the other, a staff in his left
hand, looking down and away to his right at the quay. A swallow sits on the
stone above him. Grey beard, wild grey hair.

What was changed from the card so that nothing needs a support - the rules in
docs/minis/README.md, under "Printing with no supports", each one used here:

  - the cloak reaches the ground all round his back and sides, and is solid
    from the cloth to the body, so it is one column from the base up;
  - his right arm is under the cloak (on the card it crosses his belly, which
    would be a forearm lying level in the air);
  - his left forearm RISES from the elbow to the hand on the staff, steeper than
    45 degrees, and the elbow is inside the cloak, so the arm grows out of
    something at every layer, and the staff stands on the ground under the hand;
  - the beard fills the space under the chin, the hood fills it under the back
    of the head;
  - the tunic's hem, the belt, the cowl and the rag bindings all end underneath
    in a 45 degree bevel, never a step;
  - the crossed foot stands on its toe and the other is sunk into the earth;
  - the stone he leans on rises from the base, and the swallow is crouched low
    on top of it, not perched out over the edge;
  - the name round the base is V-cut, so the top of each letter is a slope.

Units are millimetres. The figure faces -y; his right is -x. z = 0 is the
underside of the base.
"""

import sys
import numpy as np
import sdf
from sdf import (v, norm, rot, sphere, ellipsoid, cone, capsule, chain, rbox, torus,
                 Shape, union, carve, smax, displace, noise, lay, F, plane_cut)

BASE_R, BASE_H = 12.5, 3.0      # a 25 mm round base, 3 mm tall, as Corin's
UP = v(0, 0, 1)
GROUND = BASE_H + 0.2           # roughly where the earth's surface is


def lift(p):
    """Pose coordinates are above the base top; the model's are above its underside."""
    return np.asarray(p, F) + v(0, 0, BASE_H)


def bend(a, c, l1, l2, pole):
    """The middle joint (knee, elbow) of a two-bone limb from a to c."""
    a, c, pole = np.asarray(a, F), np.asarray(c, F), norm(pole)
    d = c - a
    dist = min(float(np.linalg.norm(d)), l1 + l2 - 0.02)
    dirn = d / np.linalg.norm(d)
    along = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = max(l1 * l1 - along * along, 0) ** 0.5
    p = pole - dirn * float(np.dot(pole, dirn))
    p = p / np.linalg.norm(p)
    return a + dirn * along + p * h


THIGH, SHIN = 6.8, 6.7
UPPER, FORE = 5.5, 4.9


# ---------------------------------------------------------------- the joints

def joints():
    J = dict(
        pelvis=(0.1, -0.1, 14.8), waist=(0.2, 0.05, 17.6), chest=(0.35, 0.3, 20.5),
        neck=(0.5, 0.45, 23.0), facing=(0.2, -1, 0),
        head=(0.15, -0.45, 25.75), head_fwd=(-0.6, -0.78, -0.22),
        hip_r=(-1.4, 0.1, 14.6), ankle_r=(-0.8, 0.6, 1.05), toe_r=(-0.1, -1, 0),
        hip_l=(1.5, 0.0, 14.6), ankle_l=(-2.7, -0.9, 2.45),
        foot_l=(-0.2, -0.5, -0.84),     # the crossed foot, standing on its toe
        grip_l=None,                      # worked out from the staff below
    )
    J = {k: (np.asarray(val, F) if val is not None else None) for k, val in J.items()}
    for k in ("pelvis", "waist", "chest", "neck", "head", "hip_r", "hip_l", "ankle_r", "ankle_l"):
        J[k] = lift(J[k])
    up_t = norm(J["neck"] - J["pelvis"])
    fwd_t = norm(J["facing"] - up_t * float(np.dot(J["facing"], up_t)))
    left = np.cross(up_t, fwd_t)
    J["frame"] = (up_t, fwd_t, left)
    J["sh_r"] = J["neck"] - left * 2.9 - up_t * 0.85
    J["sh_l"] = J["neck"] + left * 2.9 - up_t * 0.85
    J["knee_r"] = bend(J["hip_r"], J["ankle_r"], THIGH, SHIN, (0, -1, 0.1))
    J["knee_l"] = bend(J["hip_l"], J["ankle_l"], THIGH, SHIN, (0.1, -1, 0.25))
    # the staff, and the left hand on it a little below the shoulder
    J["staff_foot"] = lift((3.9, -5.2, -0.15))
    J["staff_top"] = lift((2.35, -2.45, 30.6))
    t = (lift((0, 0, 20.9))[2] - J["staff_foot"][2]) / (J["staff_top"][2] - J["staff_foot"][2])
    J["grip_l"] = J["staff_foot"] + (J["staff_top"] - J["staff_foot"]) * t
    J["wr_l"] = J["grip_l"] + v(0.25, 0.75, -0.55)
    J["el_l"] = bend(J["sh_l"], J["wr_l"], UPPER, FORE, (0.35, 0.55, -1))
    hf = norm(J["head_fwd"])
    J["head_up"] = norm(UP - hf * float(np.dot(UP, hf)))
    fa = J["wr_l"] - J["el_l"]
    rise = np.degrees(np.arctan2(fa[2], np.hypot(fa[0], fa[1])))
    print(f"  left forearm rises {rise:.0f} degrees from the elbow (45 or more prints unsupported)")
    return J


# ---------------------------------------------------------------- the old man

def head(c, fwd):
    fwd = norm(fwd)
    up = norm(UP - fwd * float(np.dot(UP, fwd)))
    side = np.cross(fwd, up)
    R = np.stack([side, fwd, up])
    skull = ellipsoid(c, (1.78, 2.0, 2.22), R)
    jaw = ellipsoid(c + fwd * 0.6 - up * 1.0, (1.3, 1.3, 1.1), R)
    nose = cone(c + fwd * 1.8 + up * 0.25, c + fwd * 2.38 - up * 0.55, 0.27, 0.33)
    brow = capsule(c + fwd * 1.62 + up * 0.55 + side * 0.9, c + fwd * 1.62 + up * 0.55 - side * 0.9, 0.36)
    cheeks = [sphere(c + fwd * 1.4 + s * side * 0.95 - up * 0.35, 0.48) for s in (1, -1)]
    ears = [ellipsoid(c + s * side * 1.72 - up * 0.15, (0.28, 0.45, 0.66), R) for s in (1, -1)]
    face = union(skull, jaw, nose, brow, *cheeks, *ears, k=0.45)
    # shallow sockets under the brow: at this size an eye is a shadow, and a
    # deep cut runs down into the beard and reads as a weeping mask
    eyes = [ellipsoid(c + fwd * 2.08 + s * side * 0.64 + up * 0.12, (0.34, 0.2, 0.19), R) for s in (1, -1)]
    face = carve(face, *eyes, k=0.16)
    # the beard: from the cheeks and chin down onto the chest, so nothing under
    # the jaw is left hanging. The moustache hides the underside of the nose.
    beard = union(
        ellipsoid(c + fwd * 0.8 - up * 1.55, (1.5, 1.2, 1.0), R),
        chain([c + fwd * 1.45 - up * 1.55, c + fwd * 1.55 - up * 2.7, c + fwd * 1.35 - up * 3.9,
               c + fwd * 1.0 - up * 4.7],
              [1.25, 1.1, 0.85, 0.5]),
        *[chain([c + fwd * 1.1 + s * side * 1.2 - up * 0.95, c + fwd * 1.2 + s * side * 1.05 - up * 2.2,
                 c + fwd * 1.15 + s * side * 0.6 - up * 3.4], [0.5, 0.5, 0.4]) for s in (1, -1)],
        k=0.45)
    # combed strands below the mouth only, fading out up the cheeks
    strands = lambda P: ((np.sin(((P - c) @ side) * 9.0 + 2.0 * noise(P, 0.6, 1, seed=17)) * 0.6
                          + 0.4 * noise(P, 0.35, 2, seed=18))
                         * np.clip((-((P - c) @ up) - 1.0) / 0.8, 0.15, 1))
    beard = displace(beard, strands, 0.11)
    tache = [chain([c + fwd * 2.05 - up * 0.62 + s * side * 0.05, c + fwd * 1.95 - up * 0.85 + s * side * 0.6,
                    c + fwd * 1.7 - up * 1.3 + s * side * 0.95], [0.3, 0.28, 0.22]) for s in (1, -1)]
    # hair: thin on top, wild over the ears and the collar
    cap = ellipsoid(c + up * 0.25 - fwd * 0.35, (1.98, 2.15, 2.25), R)
    hairline = Shape(lambda P: ((P - c) @ fwd) - 0.55 - 0.9 * ((P - c) @ up), cap.lo, cap.hi)
    cap = sdf.intersect(cap, hairline, k=0.4)
    locks = []
    rng = np.random.default_rng(23)
    for i in range(11):
        a = np.radians(-115 + i * 23)
        out = side * np.sin(a) - fwd * np.cos(a)
        p0 = c + up * 1.5 + out * 0.9
        p1 = c + up * 0.5 + out * 2.05 + v(*rng.normal(0, 0.18, 3))
        p2 = c - up * 0.9 + out * 2.2 - fwd * 0.25
        p3 = c - up * 2.0 + out * 1.85 - fwd * 0.55
        locks.append(chain([p0, p1, p2, p3], [0.6, 0.58, 0.5, 0.42]))
    hair = union(cap, *locks, k=0.35)
    hair = displace(hair, lambda P: noise(P, 0.25, 2, seed=29), 0.12)
    return union(face, beard, *tache, hair, k=0.22)


def leg(hip, knee, ankle, foot_dir, flat):
    """Trousers, rag bindings round the shin, and an old boot. flat=True: the
    sole on the ground and sunk into it; else the boot stands on its toe."""
    shin_dir = norm(knee - ankle)
    trouser = union(cone(hip, knee, 1.75, 1.35), cone(knee, ankle, 1.35, 1.02), k=0.5)
    trouser = displace(trouser, lambda P: noise(P, 0.45, 2, seed=3), 0.1)
    parts = [trouser]
    for t in (0.32, 0.5, 0.68):          # rag bindings, bevelled underneath
        parts.append(lay(trouser, 0.22, ankle + (knee - ankle) * t, shin_dir, 0.38))
    fd = norm(foot_dir)
    if flat:
        sole = GROUND - 0.35
        t = norm((fd[0], fd[1], 0))
        heel = v(ankle[0], ankle[1], sole + 0.5) - t * 0.7
        toe = v(ankle[0], ankle[1], sole + 0.42) + t * 3.0
        shaft = cone(v(ankle[0], ankle[1], sole + 0.3), ankle + shin_dir * 1.9, 1.08, 1.15)
    else:
        sole = GROUND - 0.3
        heel = ankle - fd * 0.55
        toe = ankle + fd * 2.85
        shaft = cone(ankle - fd * 0.2, ankle + shin_dir * 1.9, 1.05, 1.12)
    foot = union(cone(heel, toe, 0.98, 0.78), shaft, k=0.6)
    boot = plane_cut(foot, v(0, 0, sole), v(0, 0, -1))
    boot = displace(boot, lambda P: noise(P, 0.5, 2, seed=7), 0.06)
    parts.append(boot)
    return union(*parts, k=0.25)


def arm_left(J):
    """The arm with the staff: sleeve, bare forearm rising to a fist on the staff."""
    sh, el, wr, grip = J["sh_l"], J["el_l"], J["wr_l"], J["grip_l"]
    sleeve = cone(sh, el, 1.35, 1.2)
    sleeve = displace(sleeve, lambda P: noise(P, 0.4, 2, seed=5), 0.12)
    fore = cone(el, wr, 0.92, 0.66)
    cuff = lay(fore, 0.3, el + norm(wr - el) * 0.6, norm(wr - el), 0.6)
    staff_dir = norm(J["staff_top"] - J["staff_foot"])
    fist = union(ellipsoid(grip, (0.88, 0.88, 0.95), sdf.frame(staff_dir)),
                 cone(wr, grip, 0.62, 0.7), k=0.3)
    # the fist ends underneath in a taper onto the staff, not a ledge
    taper = cone(grip - staff_dir * 1.05, grip, 0.72, 0.88)
    return union(sleeve, fore, cuff, fist, taper, k=0.3)


def torso(J, thighs):
    """thighs: the bare legs, which the tunic's hem is hung from."""
    up_t, fwd_t, left = J["frame"]
    R = np.stack([left, fwd_t, up_t])
    pelvis = ellipsoid(J["pelvis"] + up_t * 0.3, (2.5, 1.85, 1.95), R)
    belly = ellipsoid(J["waist"], (2.45, 1.85, 2.0), R)
    chest = ellipsoid(J["chest"], (2.85, 1.95, 2.4), R)
    yoke = capsule(J["sh_r"], J["sh_l"], 1.12)
    neck = cone(J["neck"] - up_t * 0.5, J["head"] - J["head_up"] * 1.3, 0.92, 0.8)
    body = union(pelvis, belly, chest, yoke, k=1.0)
    body = displace(body, lambda P: noise(P, 0.6, 2, seed=1), 0.06)
    # the tunic's skirt, to the knee, its hem ragged. Underneath it is a tent
    # hung from the legs: lowest where it touches a leg and rising at 45
    # degrees away from it in every direction - out to the hem, and in to the
    # crotch - so no part of the underside is lower than what holds it up
    top_c = J["pelvis"] + up_t * 1.9      # tucked up under the belt
    hem_z = lift((0, 0, 8.3))[2]
    ax = v(J["pelvis"][0], J["pelvis"][1] - 0.15, 0)
    R_top, R_hem = 2.75, 3.65

    def skirt_f(P):
        z = P[:, 2]
        dx, dy = P[:, 0] - ax[0], P[:, 1] - ax[1]
        rho = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dx, dy)
        tt = np.clip((top_c[2] - z) / (top_c[2] - hem_z), 0, 1)
        Rz = R_top + (R_hem - R_top) * tt + 0.22 * np.sin(ang * 10 + z * 0.6)
        # ragged by nicks cut UP into the cloth near the hem, not by teeth that
        # hang down: every tooth of a hanging rag is a point in mid-air
        nick = 0.32 * np.maximum(0, np.sin(ang * 9 + 1.0)) ** 4 * np.clip((hem_z + 1.6 - z) / 1.6, 0, 1)
        d = rho - (Rz - nick)
        under = (hem_z - 1.1 + np.maximum(thighs(P), 0)) - z
        d = np.maximum(d, under * 0.7071)
        return np.maximum(d, z - top_c[2])
    skirt = Shape(skirt_f, ax + v(-R_hem - 1, -R_hem - 1, hem_z - R_hem - 1), ax + v(R_hem + 1, R_hem + 1, top_c[2] + 1))
    skirt = displace(skirt, lambda P: noise(P, 0.5, 2, seed=13), 0.08)
    # a knotted rope belt, bevelled underneath
    belt_c = J["pelvis"] + up_t * 1.7
    tunic = union(body, skirt, k=0.6)
    rope = lay(tunic, 0.32, belt_c, up_t, 0.36)
    rope = displace(rope, lambda P: np.sin(((P - belt_c) @ up_t) * 14 + np.arctan2(*(P[:, :2] - belt_c[:2]).T) * 9), 0.05)
    knot = union(ellipsoid(belt_c + fwd_t * 2.05 - left * 0.6, (0.55, 0.45, 0.5), R),
                 chain([belt_c + fwd_t * 2.0 - left * 0.6, belt_c + fwd_t * 2.25 - left * 0.75 - up_t * 1.4,
                        belt_c + fwd_t * 2.35 - left * 0.7 - up_t * 2.6], [0.3, 0.27, 0.22]), k=0.2)
    # the pouch on his right hip, hung tilted so its bottom tucks into the tunic
    out = norm(-left * 0.75 + fwd_t * 0.66)
    pc = J["pelvis"] + out * 2.6 - up_t * 0.6
    across = norm(np.cross(UP, out))
    Rb = np.stack([across, np.cross(out, across), out]) @ rot(across, 32).T
    pouch = union(rbox(pc, (1.0, 1.05, 0.55), 0.35, Rb),
                  rbox(pc + out * 0.4 + UP * 0.45, (1.05, 0.65, 0.15), 0.12, Rb), k=0.15)
    return union(tunic, rope, knot, pouch, neck, k=0.3), neck


# ---------------------------------------------------------------- the cloak

def cloak(J):
    """The cloak, a shell of cloth hung through horizontal rings from the
    shoulders to the ground, so it stands on the base like a wall and every
    layer of it sits on the one below. It is open at the front; his right arm
    is under it.

    rings: (z above base top, centre x, centre y, half depth, half width, folds)."""
    up_t, fwd_t, left = J["frame"]
    rings = [(23.2, 0.5, 0.9, 2.45, 3.55, 0.08),
             (19.5, 0.4, 1.05, 2.9, 4.05, 0.3),
             (13.0, 0.2, 1.3, 3.4, 4.4, 0.5),
             (6.0, 0.1, 1.55, 3.95, 4.75, 0.62),
             (0.0, 0.0, 1.75, 4.45, 5.1, 0.7),
             (-1.0, 0.0, 1.8, 4.55, 5.15, 0.7)]
    zs = np.array([r[0] + BASE_H for r in rings], F)[::-1]
    cols = [np.array([r[i] for r in rings], F)[::-1] for i in range(1, 6)]
    back = v(0, 1, 0)
    side = np.cross(UP, back)          # his right
    # held shut at the chest by his hidden right hand, falling open below the
    # belt. The edge moves round slowly enough (under 45 degrees from upright)
    # that each layer of it stands on the one below.
    lz = np.array([0, 9, 16, 30], F) + BASE_H
    lim_r_at = np.radians(np.array([118, 122, 150, 152], F))
    lim_l_at = np.radians(np.array([110, 114, 126, 126], F))
    hug_at = np.array([0.3, 0.4, 1.4, 1.2], F)       # how far the edge turns in to the body
    TH = 0.95
    rng = np.random.default_rng(4)
    ph = rng.uniform(0, 6.28, 2)

    def f(P):
        z = P[:, 2]
        cx, cy, ab, aw, amp = (np.interp(z, zs, c) for c in cols)
        dx, dy = P[:, 0] - cx, P[:, 1] - cy
        r = np.sqrt(dx * dx + dy * dy) + 1e-6
        ang = np.arctan2(dx * side[0] + dy * side[1], dx * back[0] + dy * back[1])
        Re = 1.0 / np.sqrt((np.cos(ang) / ab) ** 2 + (np.sin(ang) / aw) ** 2)
        fold = np.sin(7 * ang + ph[0] + 0.12 * z) * 0.65 + np.sin(11 * ang + ph[1] - 0.08 * z) * 0.35
        slope = amp * (7 * 0.65 * np.cos(7 * ang + ph[0] + 0.12 * z)
                       + 11 * 0.35 * np.cos(11 * ang + ph[1] - 0.08 * z)) / Re
        # near the open edges the cloth comes in to lie on the body
        edge = np.minimum(np.interp(z, lz, lim_r_at) - ang, np.interp(z, lz, lim_l_at) + ang)
        hug = np.interp(z, lz, hug_at) * np.clip(1 - edge / np.radians(30), 0, 1) ** 1.5
        R = Re + amp * fold - hug
        d = np.abs(r - R) / np.sqrt(1 + slope * slope) - TH / 2
        d = np.maximum(d, -edge * r)
        return np.maximum(d, z - zs[-1])
    lo = v(-6.5, -6, BASE_H - 1.5)
    hi = v(6.5, 8, zs[-1] + 1)
    skirt = displace(Shape(f, lo, hi), lambda P: noise(P, 0.9, 2, seed=4), 0.06)
    skirt = plane_cut(skirt, v(0, 0, BASE_H - 0.6), v(0, 0, -1))
    # patches sewn on, as on the card: thin, and bevelled like everything else
    patches = []
    for (a, z, w, h) in ((0.25, 10.0, 1.3, 1.5), (-1.0, 17.0, 1.1, 1.3), (2.3, 15.0, 1.2, 1.1)):
        zz = z + BASE_H
        cx, cy, ab, aw, _ = (float(np.interp(zz, zs, c)) for c in cols)
        dirn = back * np.cos(a) + side * np.sin(a)
        Re = 1.0 / np.sqrt((np.cos(a) / ab) ** 2 + (np.sin(a) / aw) ** 2)
        pc = v(cx, cy, zz) + dirn * (Re + 0.2)
        # the cloth thickened 0.13 mm inside a small box: a patch with its own
        # thin bevelled edge all round
        patches.append(sdf.intersect(Shape(lambda P, s=skirt: s(P) - 0.13, skirt.lo, skirt.hi),
                                     rbox(pc, (w, w, h / 2), 0.2, sdf.frame(UP, hint=dirn)), k=0.05))
    # the cowl over the shoulders: thickness fading to nothing 1.2 mm under its
    # edge, which is a bevel the printer can climb
    chest = ellipsoid(J["chest"], (2.75, 1.85, 2.35), np.stack([left, fwd_t, up_t]))
    under = union(chest, capsule(J["sh_r"], J["sh_l"], 1.12), k=1.0)
    n0 = J["neck"]

    def cowl_f(P):
        q = P - n0
        h = q @ up_t
        ang = np.arctan2(q @ left, -(q @ fwd_t))
        edge = -2.7 + 0.35 * np.sin(6 * ang + 1.0)
        t = 1.0 * np.clip((h - edge) / 1.2, 0, 1)
        d = under(P) - t
        return smax(d, np.abs(q @ left) - 3.4, 0.5)
    cowl = Shape(cowl_f, under.lo - 2, under.hi + 2)
    hood = ellipsoid(n0 - fwd_t * 1.85 + up_t * 0.35, (2.25, 1.3, 1.75), np.stack([left, fwd_t, up_t]))
    hood = displace(hood, lambda P: noise(P, 0.5, 2, seed=5), 0.16)
    brooch = sphere(n0 + fwd_t * 1.0 + left * 1.25 - up_t * 0.45, 0.42)
    return union(skirt, *patches, cowl, hood, brooch, k=0.3)


# ---------------------------------------------------------------- the stone, the staff, the swallow

def staff(foot, top):
    foot, top = np.asarray(foot, F), np.asarray(top, F)
    d = top - foot
    pts = [foot + d * t + v(0.07 * np.sin(9 * t), 0.07 * np.cos(7 * t), 0) for t in np.linspace(0, 1, 7)]
    shaft = chain(pts, [0.74, 0.72, 0.7, 0.7, 0.68, 0.7, 0.78])
    # knots are long swellings, not balls, so their undersides are gentle
    knots = [cone(foot + d * (t - 0.035), foot + d * (t + 0.02), 0.72, 0.86) for t in (0.3, 0.55, 0.85)]
    cap = sphere(top - norm(d) * 0.25, 0.9)
    return union(shaft, *knots, cap, k=0.3)


def jamb(x0, x1, y0, y1, top):
    """The stone doorpost he leans on: two courses of dressed blocks. Joints are
    V-grooves, so the upper face of each groove is a slope, not a ceiling."""
    c = v((x0 + x1) / 2, (y0 + y1) / 2, (BASE_H - 0.5 + top) / 2)
    blk = rbox(c, ((x1 - x0) / 2, (y1 - y0) / 2, (top - BASE_H + 0.5) / 2), 0.45)

    def grooves(P):
        z = P[:, 2] - BASE_H
        course = 5.6
        dz = np.abs(((z + 1.2) % course) - course / 2)
        g = np.clip(1 - (course / 2 - dz) / 0.32, 0, 1)       # V across each bed joint
        row = np.floor((z + 1.2) / course)
        off = np.where(row % 2 == 0, 0.0, 1.6)
        u = P[:, 0] + P[:, 1] * 0.3 + off
        du = np.abs((u % 3.6) - 1.8)
        h = np.clip(1 - (1.8 - du) / 0.28, 0, 1)                # V up each head joint
        return np.maximum(g, h)
    stone = displace(blk, lambda P: 0.32 * grooves(P) + 0.45 * noise(P, 0.6, 3, seed=31), 0.5)
    chips = [sphere(v(x1, y0 + 0.8, BASE_H + 9.0), 0.55), sphere(v(x0 + 1.2, y0, BASE_H + 20.0), 0.5)]
    return carve(stone, *chips, k=0.2)


def swallow(at, facing_deg):
    """Crouched low on the stone, wings folded, forked tail laid along the top,
    head up. Sunk to its belly so it does not sit on a point."""
    at = np.asarray(at, F)
    Rz = rot((0, 0, 1), facing_deg)
    f = Rz @ v(1, 0, 0)
    s = Rz @ v(0, 1, 0)
    body = ellipsoid(at + v(0, 0, 0.3), (1.45, 0.72, 0.62), np.stack([f, s, UP]))
    breast = ellipsoid(at + f * 0.65 + v(0, 0, 0.35), (0.7, 0.62, 0.6), np.stack([f, s, UP]))
    headb = sphere(at + f * 1.25 + v(0, 0, 0.95), 0.5)
    beak = cone(at + f * 1.6 + v(0, 0, 1.0), at + f * 2.0 + v(0, 0, 1.22), 0.2, 0.07)
    wings = [chain([at + s * sg * 0.55 + f * 0.6 + v(0, 0, 0.6), at + s * sg * 0.5 - f * 1.4 + v(0, 0, 0.45),
                    at + s * sg * 0.3 - f * 2.4 + v(0, 0, 0.25)], [0.32, 0.25, 0.14]) for sg in (1, -1)]
    tail = [chain([at - f * 1.2 + v(0, 0, 0.2), at - f * 2.4 + s * sg * 0.5 + v(0, 0, 0.12),
                   at - f * 3.0 + s * sg * 0.85 + v(0, 0, 0.1)], [0.25, 0.18, 0.13]) for sg in (1, -1)]
    eye = [sphere(at + f * 1.55 + s * sg * 0.42 + v(0, 0, 1.08), 0.12) for sg in (1, -1)]
    bird = union(body, breast, headb, beak, *wings, *tail, k=0.25)
    return carve(bird, *eye, k=0.05)


def rope_coil(c, turns=3):
    """A coil of rope on the quay, each turn sitting on the one below."""
    c = np.asarray(c, F)
    rings = [torus(c + v(0, 0, 0.15 + 0.62 * i), (0, 0, 1), 1.9 - 0.25 * i, 0.42) for i in range(turns)]
    coil = union(*rings, k=0.18)
    return displace(coil, lambda P: np.sin(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]) * 22 + P[:, 2] * 9), 0.05)


def tuft(at, n=5, h=1.4, seed=0):
    rng = np.random.default_rng(seed)
    at = lift(at)
    blades = []
    for _ in range(n):
        a = rng.uniform(0, 6.28)
        lean = rng.uniform(0.2, 0.5)            # under 45 degrees off upright
        tip = at + v(np.cos(a) * lean * h, np.sin(a) * lean * h, h * rng.uniform(0.75, 1.0))
        blades.append(cone(at + v(np.cos(a) * 0.2, np.sin(a) * 0.2, -0.1), tip, 0.4, 0.2))
    return union(*blades, k=0.15)


def base(name, extras=()):
    """A 25 mm round base, as Corin's, with the name V-cut round the front."""
    def radius_at(z):
        return BASE_R - 0.4 * (np.asarray(z, F) / BASE_H)

    def disc(P):
        r = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2)
        z = P[:, 2]
        d = np.maximum(r - radius_at(z), np.maximum(-z, z - BASE_H))
        top_round = np.sqrt(np.maximum(r - (radius_at(z) - 0.5), 0) ** 2
                            + np.maximum(z - (BASE_H - 0.5), 0) ** 2) - 0.5
        return np.where((r > radius_at(z) - 0.5) & (z > BASE_H - 0.5), top_round, d)
    plinth = Shape(disc, v(-BASE_R, -BASE_R, 0), v(BASE_R, BASE_R, BASE_H))

    def earth(P):
        r = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2)
        surf = BASE_H + 0.22 + 0.18 * noise(P * v(1, 1, 0), 1.6, 3, seed=41)
        return np.maximum(r - (BASE_R - 1.0), np.maximum(P[:, 2] - surf, BASE_H - 0.5 - P[:, 2]))
    ground = Shape(earth, v(-BASE_R, -BASE_R, BASE_H - 1), v(BASE_R, BASE_R, BASE_H + 1))
    rng = np.random.default_rng(53)
    pebbles = []
    for _ in range(8):
        a, rr = rng.uniform(0, 6.28), rng.uniform(5.5, 10.5)
        s = rng.uniform(0.35, 0.7)
        # sunk to their widest, so none bulges out over the earth
        pebbles.append(ellipsoid(v(rr * np.cos(a), rr * np.sin(a), BASE_H + 0.12),
                                 (s * 1.3, s, s * 0.55), rot((0, 0, 1), rng.uniform(0, 180))))
    b = union(plinth, ground, *pebbles, *extras, k=0.2)
    return sdf.engrave_wall(b, name, 1.6, radius_at, BASE_H / 2 - 0.1, depth=0.32, vee=True)


# ---------------------------------------------------------------- the piece

def athena():
    J = joints()
    up_t, fwd_t, left = J["frame"]
    # the exact distance to the bare legs everywhere (a union() only looks a
    # couple of mm out from each part, which would flatten the tent into a ceiling)
    bones = [cone(J["hip_r"], J["knee_r"], 1.75, 1.35), cone(J["knee_r"], J["ankle_r"], 1.35, 1.02),
             cone(J["hip_l"], J["knee_l"], 1.75, 1.35), cone(J["knee_l"], J["ankle_l"], 1.35, 1.02)]
    thighs = Shape(lambda P: np.min([b(P) for b in bones], axis=0), bones[0].lo, bones[0].hi)
    body, neck = torso(J, thighs)
    legs = [leg(J["hip_r"], J["knee_r"], J["ankle_r"], J["toe_r"], flat=True),
            leg(J["hip_l"], J["knee_l"], J["ankle_l"], J["foot_l"], flat=False)]
    man = union(body, *legs, arm_left(J), head(J["head"], J["head_fwd"]), k=0.3)
    stick = staff(J["staff_foot"], J["staff_top"])
    figure = union(man, cloak(J), stick, k=0.25)
    x0, x1, y0, y1, top = 1.2, 6.4, 4.6, 8.4, BASE_H + 30.8
    door = jamb(x0, x1, y0, y1, top)
    bird = swallow(v((x0 + x1) / 2 - 0.3, (y0 + y1) / 2, top + 0.05), 200)
    rope = rope_coil(lift((7.4, -3.9, 0)))
    grass = [tuft((-7.5, -5.0, 0), 6, 1.4, 1), tuft((-8.5, 3.5, 0), 5, 1.2, 2),
             tuft((8.6, 2.2, 0), 5, 1.3, 3), tuft((5.6, -7.6, 0), 4, 1.1, 4)]
    return union(figure, base("ATHENA", [door, bird, rope, *grass]), k=0.3)


if __name__ == "__main__":
    import json
    from pathlib import Path
    draft = "--draft" in sys.argv
    root = Path(__file__).resolve().parents[2]
    out_dir = root / "docs" / "minis"
    proof_dir = out_dir / "proof"
    proof_dir.mkdir(parents=True, exist_ok=True)
    print("athena-doorway: sculpting")
    report = sdf.build("athena-doorway", athena(),
                       "Athena as Mentor (CHR-21) - doorway - 32 mm scale, 25 mm base, no supports",
                       proof_dir if draft else out_dir, proof_dir,
                       step=0.13 if draft else 0.075, faces_target=60_000 if draft else 300_000,
                       supportless=not draft)
    (proof_dir / "athena-report.json").write_text(json.dumps(report, indent=1))
