"""Mixes extras: ordinary people for the rooms and the streets, put together from the finished people's faces, clothes and hands.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/extras/mix.py -- [--only scholar,copyist] [--jobs 4]      # recipes.json -> assets/models/extras/<id>.glb
    ... -- --random 6 --seed 40 --outdir <folder>                                                                    # six nobody wrote: a look at what the mixer does by itself; prints their recipes

README.md says what a recipe holds and how to add somebody. One extra takes about ten seconds.
"""
import argparse
import io
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

import heads
import kit as K
import sew
import wardrobe
from kit import G, S, hexc, noise

ATLAS, HAIR_PX = 1024, 176
OUTDIR = os.path.join(K.ROOT, "assets", "models", "extras")
BASE = {"m": "ranger-man", "w": "ranger-woman"}
DUST = np.array([0.50, 0.42, 0.32])
CLOTH = {"weave": ("penelope", "Penelope_Shawl"), "wool": ("corin-vale", "Corin_Hood")}
_thin = {}


class Piece:
    """a part on its way into the new person. Q: where each point lay on the resting body, for the paint; dens: how much of the picture it gets"""

    def __init__(self, part, how, dens=1.0, opt=None, kind="cloth"):
        self.p, self.how, self.dens, self.opt, self.kind = part, how, dens, opt or {}, kind
        self.Q = part.P.copy()


def tone_ratio(part):
    """the part's own plain colour: the middle of what its faces show"""
    c = K.sample(part.img, part.UV.mean(1))
    l = K.lum(c)
    k = (l >= np.percentile(l, 40)) & (l <= np.percentile(l, 90))
    return np.median(c[k], 0)


def get(person, name, tris, mat=None):
    key = (person, name, tris, mat)
    if key not in _thin:
        _thin[key] = K.thin(K.Person(person).part(name, mat), tris)
    return _thin[key].copy()


def bone_w(J, *words):
    return J[:, [i for i, b in enumerate(K.BONES) if any(w in b.lower() for w in words)]].sum(1)


def fatten(P, J, base, q):
    """the build. Every layer is moved by the same rule, so the clothes stay outside the skin."""
    P = P.copy()
    g = lambda k: float(q.get(k, 0.0))
    trunk = 1 - np.clip(bone_w(J, "arm", "hand", "thumb", "index", "middle", "ring", "pinky", "head", "foot", "ball", "calf", "clav"), 0, 1)
    x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    front, back = S((0.03 - y) / 0.06), S((y - 0.0) / 0.06)
    b = g("belly")
    hi, lo = 0.12, 0.20
    m = np.where(z > 1.12, G((z - 1.12) / hi), G((z - 1.12) / lo)) * trunk
    P[:, 1] -= 0.080 * b * m * front * (0.4 + 0.6 * G(x / 0.16))
    P[:, 0] += x * 0.24 * b * m
    P[:, 1] += 0.022 * b * m * back
    s = g("stout")
    P[:, 0] += x * 0.15 * s * trunk * S((1.50 - z) / 0.10)
    P[:, 1] += (y - 0.01) * 0.16 * s * trunk * S((1.50 - z) / 0.10)
    P[:, 1] -= 0.030 * g("bust") * G((z - 1.30) / 0.055) * front * trunk * G((np.abs(x) - 0.07) / 0.06)
    for w in ("upperarm", "lowerarm", "thigh", "calf"):
        for sd in ("_l", "_r"):
            a = base.head[w + sd]
            c = base.head[{"upperarm": "lowerarm", "lowerarm": "hand", "thigh": "calf", "calf": "foot"}[w] + sd]
            d = (c - a) / np.linalg.norm(c - a)
            i = K.BONES.index(w + sd)
            v = P - a
            r = v - (v @ d)[:, None] * d
            k = 0.20 * (g("stout") + g("limbs")) * J[:, i] * (0.6 if w in ("lowerarm", "calf") else 1.0)
            P += r * np.minimum(k, 0.40)[:, None] * S((0.16 - np.linalg.norm(r, axis=1)) / 0.10)[:, None]
    return P


def frame(q, base):
    """how big each bone's flesh is: the height, a child's proportions"""
    age = q.get("years", 30)
    if q.get("child"):
        # by age: the head, trunk, legs, arms, hands and feet against a grown body's
        t = np.clip((age - 3) / 11.0, 0, 1)
        head, trunk, legs, arms, ends = 0.87 + 0.08 * t, 0.555 + 0.26 * t, 0.455 + 0.36 * t, 0.50 + 0.31 * t, 0.62 + 0.23 * t
        neck = trunk * 0.92
    else:
        head = trunk = legs = arms = ends = neck = 1.0
    h = q.get("height", 1.0)
    head, trunk, legs, arms, ends, neck = head * (1 + (h - 1) * 0.45), trunk * (1 + (h - 1) * 0.85), legs * (1 + (h - 1) * 1.2), arms * (1 + (h - 1) * 1.1), ends * h, neck * h
    head *= q.get("head", 1.0)
    out = {}
    for b in base.bones:
        n = b.lower()
        if n == "head":
            k = head
        elif "neck" in n:
            k = neck
        elif any(w in n for w in ("hand", "thumb", "index", "middle", "ring", "pinky", "foot", "ball")):
            k = ends
        elif "arm" in n:
            k = arms
        elif "thigh" in n or "calf" in n:
            k = legs
        elif "clav" in n:
            k = trunk * q.get("shoulders", 1.0)
        else:
            k = trunk
        out[b] = float(k)
    root = [b for b in base.bones if base.parent[b] is None][0]
    out[root] = 1.0
    nh = K.new_heads(base, out)
    foot = base.head["foot_l"][2]
    out[root] = 1.0 + (foot * out["foot_l"] - nh["foot_l"][2]) / base.head["pelvis"][2]
    return out


# ------------------------------------------------------------------ colour
def dye(c, refs, slots, strength=0.95):
    """c: the picture's texels; refs: [(its own colour, the new one)]. The light and dark stay, a little of the old mottling too."""
    c = np.asarray(c, np.float64)
    R = np.array([r for r, _ in refs])
    l = np.maximum(K.lum(c), 1e-3)
    if len(refs) > 1:
        ch, rc = c / (c.sum(-1, keepdims=True) + 0.05), R / (R.sum(-1, keepdims=True) + 0.05)
        d = ((ch[..., None, :] - rc) ** 2).sum(-1) * 14 + (np.log(l[..., None] + 0.03) - np.log(K.lum(R) + 0.03)) ** 2 * 0.10
        w = np.exp(-(d - d.min(-1, keepdims=True)) / 0.012)
        w /= w.sum(-1, keepdims=True)
    else:
        w = np.ones(c.shape[:-1] + (1,))
    out = np.zeros_like(c)
    for i, (r, s) in enumerate(refs):
        t = np.asarray(slots[s])
        k = np.clip(l / K.lum(r), 0.15, 2.2)
        k = np.where(k > 1, 1 + (k - 1) * 0.55, k)
        v = t * k[..., None]
        hi = np.clip(k - 1, 0, 1)[..., None] * 0.25
        v = v * (1 - hi) + hi * (0.75 + 0.25 * t)
        v += 0.05 * (c / l[..., None] - r / K.lum(r)) * K.lum(v)[..., None]
        out += w[..., i:i + 1] * v
    return np.clip(out, 0, 1)


def weather(col, p, age, sd):
    """painted wear (WEATHERING.md): dust at the hem and the knees, sun on the shoulders, darker where it creases. age: 0 new, 1 worn"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    n1, n2 = noise(p, 26, sd), noise(p, 110, sd + 3)
    dust = np.clip(S((0.62 - z) / 0.55) * (0.55 + 0.45 * n1) + 0.35 * G((z - 0.55) / 0.07) * S((0 - y) / 0.05), 0, 1) * 0.42 * age
    col = col * (1 - dust[..., None]) + DUST * (0.7 + 0.5 * K.lum(col))[..., None] * dust[..., None]
    sun = S((z - 1.36) / 0.12) * 0.16 * age
    g = K.lum(col)[..., None]
    col = col * (1 - sun[..., None]) + (0.7 * g + 0.3 * col + 0.05) * sun[..., None]
    return np.clip(col * (1 + age * (0.055 * n1 + 0.045 * n2))[..., None], 0, 1)


def skin(col, base, tone, p, sd, smooth=0.0):
    k = np.maximum(S((p[..., 2] - 1.42) / 0.05) * 0.85, smooth)[..., None]                                # towards the neck it is all one colour, so that no seam shows
    w = 0.02 if smooth > 0.9 else 0.07                                                                     # a child has none of the pictures' hair on chest and shins
    col = col * (1 - k) + K.lum(col)[..., None].clip(K.lum(base) * (1 - w), K.lum(base) * (1 + w)) / K.lum(base) * base * k
    r = np.clip(0.75 * (K.lum(col) / K.lum(base))[..., None] + 0.25 * col / base, 0.35, 1.18)              # its light and dark, and little of its own colour: hands, neck and face come from different pictures
    return np.clip(tone * r ** 0.9 * (1 + 0.025 * noise(p, 120, sd))[..., None], 0, 1)


def trims(c, p, x, q, slots):
    """what is painted on: stripes, a coat's buttons and facings, soot. p: where each texel lies on the resting body"""
    name, ax, y, z = x.p.name, np.abs(p[..., 0]), p[..., 1], p[..., 2]
    lerp = lambda m, k: c * (1 - np.clip(m, 0, 1)[..., None]) + np.asarray(k) * (0.55 + 0.75 * K.lum(c)[..., None] / max(1e-3, float(np.median(K.lum(c))))).clip(0.6, 1.25) * np.clip(m, 0, 1)[..., None]
    st = q.get("stripes")
    if st and name.endswith(("Waistcoat", "Sleeves", "SleeveRolls", "Armhole", "Gown", "Bodice")):
        w = st.get("wide", 0.052)
        arm = S((ax - 0.165) / 0.004) if not name.endswith("Waistcoat") else 0 * ax
        u = np.where(arm > 0.5, ax, z + 0.004 * np.sin(p[..., 0] * 30))
        c = lerp(S(0.5 + (np.cos(2 * math.pi * u / w) - st.get("thin", 0.0)) * 5), hexc(st["to"]))
    if name == "over_Coat" or name == "Made_Tails":
        edge = 0.040 + 0.034 * S((z - 1.20) / 0.24)
        if q.get("facing") and name == "over_Coat":                                      # the turned-back edge, in the second colour
            c = lerp(S((edge + 0.024 + 0.030 * S((z - 1.22) / 0.2) - ax) / 0.003) * (y < 0.02), hexc(q["facing"]))
        if q.get("buttons") and name == "over_Coat":
            b = edge + (0.040 + 0.030 * S((z - 1.22) / 0.2) if q.get("facing") else 0.018)
            dz = (z - 1.10 + 0.034) % 0.068 - 0.034
            r = np.hypot(ax - b, dz)
            c = lerp(S((0.0150 - r) / 0.002) * (y < 0.03) * 0.55, (0.05, 0.04, 0.03))
            c = lerp(S((0.0112 - r) / 0.002) * (y < 0.03), slots["M"] * 1.1)
    if q.get("soot") and "hat" not in name:
        n = K.noise(p, 14, 5) * 0.5 + 0.5
        c = c * (1 - float(q["soot"]) * 0.45 * S((n - 0.45) / 0.35) * S((1.6 - z) / 0.2))[..., None]
    return np.clip(c, 0, 1)


# ------------------------------------------------------------------ hats and scarves: cloth laid over the hair
def lathe(rings, n, uvscale=1.0):
    """rings: [(z, rx, ry, cx, cy)] -> points, faces, uv"""
    P, UV, F = [], [], []
    for j, (z, rx, ry, cy) in enumerate(rings):
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            P.append((rx * math.sin(a), cy - ry * math.cos(a), z))
            UV.append((i / n * uvscale, j / (len(rings) - 1)))
    m = n + 1
    for j in range(len(rings) - 1):
        for i in range(n):
            a = j * m + i
            F += [(a, a + 1, a + m + 1), (a, a + m + 1, a + m)]
    P, UV, F = np.array(P), np.array(UV), np.array(F)
    return P, F, UV[F]


def headwear(kind, HP, HF, q):
    import hairs
    h = hairs.Hair(HP, HF, 7)
    c = h.sk.c
    if kind == "kerchief":                                                           # tied behind, over the ears
        line = [(0, 58), (30, 54), (52, 40), (70, 20), (84, 4), (100, -8), (130, -22), (180, -30)]
        h.shell(line, lambda az, t: 0.017 + 0.008 * S(t * 2) + 0.002 * math.sin(az * 0.3) * (1 - t), NA=40, NE=8, jag=0.4, lift0=0.010, comb=0.0016)
        k = h.sk.at(h.sk.d(180, -26), 0.022)[0]
        for sg in (-1, 1):
            h.strand([k, k + hairs.Vector((sg * 0.016, 0.014, -0.012)), k + hairs.Vector((sg * 0.030, 0.016, -0.045)), k + hairs.Vector((sg * 0.034, 0.008, -0.085))], 0.034, 0.012, 0.002, sg, 0.1, 6, tip=0.2)
    elif kind == "cap":                                                              # soft felt, a turned-up edge
        line = [(0, 44), (60, 38), (90, 32), (180, 14)]
        h.shell(line, lambda az, t: 0.020 + 0.010 * G((t - 0.10) / 0.10) + 0.022 * S((t - 0.3) / 0.6), NA=36, NE=10, jag=0.0, lift0=0.004, comb=0.0)
    elif kind == "skullcap":
        line = [(0, 58), (90, 44), (180, 30)]
        h.shell(line, lambda az, t: 0.016 + 0.003 * S(t * 2), NA=32, NE=6, jag=0.0, lift0=0.0, comb=0.0)
    elif kind == "straw":
        z0 = 1.752
        R = [(z0 - 0.012, 0.205, 0.225, c.y), (z0 - 0.002, 0.150, 0.170, c.y), (z0 + 0.004, 0.101, 0.128, c.y), (z0 + 0.040, 0.096, 0.122, c.y), (z0 + 0.078, 0.080, 0.104, c.y), (z0 + 0.094, 0.046, 0.062, c.y), (z0 + 0.098, 0.001, 0.001, c.y)]
        return lathe(R, 28)
    P, F, uv = h.tris()
    return P, F, uv


# ------------------------------------------------------------------ one extra
def mix(q, path, quiet=False):
    sex = q["sex"]
    base = K.Person(BASE[sex])
    K.bones_from(base)
    sd = int(q.get("seed", 1))
    tone = hexc(q["skin"])
    hairc = hexc(q["hairColour"])
    beardc = hexc(q.get("beardColour", q["hairColour"]))
    slots = {"L": "#5b3b24", "M": "#8d8a80", "R": "#8f7a55", "D": "#8a8574", "B": "#4a3a2a", "X": "#1d1a18"}
    slots.update(q["colours"])
    slots = {k: hexc(v) for k, v in slots.items()}
    age = float(q.get("wear", 0.7))
    pieces = []
    # the clothes
    for name in q["wears"]:
        gs, items = wardrobe.GARMENTS[name]
        for it in items:
            person, part, tris, how = it[:4]
            opt = dict(it[4]) if len(it) > 4 else {}
            if person == "over":
                src = next(x for x in pieces if x.p.name.endswith(part))
                p = src.p.copy()
                n = K.normals(p.P, p.F)
                a = np.abs(p.P[:, 0])
                z = p.P[:, 2]
                arm = 0.168 - 0.022 * S((z - 1.36) / 0.06) - a                         # inside the armhole
                lap = (0.012, 0.060) if opt["mask"] != "coat" else (0.040, 0.034)
                open_ = a - (lap[0] + lap[1] * S((z - 1.20) / 0.24)) + 1.0 * S((p.P[:, 1] - 0.0) / 0.03)          # and either side of the front opening
                p.P = p.P + n * opt["off"]
                if opt["mask"] != "vest":                                                 # over the shoulder in one piece
                    arm = (0.176 if opt["mask"] == "coat" else 0.170 if opt["mask"] == "tabard" else 0.158 - 0.010 * S((z - 1.36) / 0.06)) - a
                p = K.cut(p, np.minimum(np.minimum(arm, open_), (1.530 if opt["mask"] == "vest" else 1.60) - z))
                p.name = "over" if opt["mask"] not in ("coat", "tabard") else "over_Coat"
                if p.name == "over_Coat":
                    sew.wrap(p)
            elif person == "sewn":                                                    # what sew.py makes
                if part == "sleeves":
                    pieces = [x for x in pieces if not x.p.name.endswith(("Sleeves", "SleeveRolls", "Armhole"))]
                    for x in pieces:                                                    # no arm inside to come through at the elbow
                        if x.p.name.endswith("Hands"):
                            x.p, was = K.cut(x.p, np.abs(x.p.P[:, 0]) - 0.592), x.p
                            x.Q = x.p.P.copy()
                    p = sew.sleeves(cuff=opt.get("cuff", 0.0))
                elif part == "tails":
                    p = sew.tails(next(x.p for x in pieces if x.p.name == "over_Coat"), base, robe=next((x.p for x in pieces if x.p.name == "Made_Skirt"), None), **{k: v for k, v in dict(opt, **q.get("coat", {})).items() if k in ("hem", "gap", "full")})
                elif part == "collar":
                    p = sew.collar(opt.get("gap", 38))
                else:
                    p = sew.cutlass()[int(part[-1])]
                if sex == "w":
                    p = K.retarget(p, K.Person("ranger-man"), base)
            elif person == "made":
                p = made_skirt(base, **{k: v for k, v in dict(opt, **q.get("skirt", {})).items() if k in ("hem", "pleats", "full")})
                if sex == "m":
                    p = K.retarget(p, K.Person("ranger-woman"), base)
            else:
                p = get(person, part, tris, opt.get("mat"))
                src = K.Person(person)
                if ("w" if "Superhero_Female" in src.names() else "m") != sex:
                    p = K.retarget(p, src, base)
                if "above" in opt:
                    p = K.cut(p, p.P[:, 2] - opt["above"])
                if "below" in opt:
                    p = K.cut(p, opt["below"] - p.P[:, 2])
                if q.get("stripes") and part.endswith("Waistcoat"):
                    sew.wrap(p)
                if "within" in opt:
                    p = K.cut(p, opt["within"] - np.abs(p.P[:, 0]))
                if "grow" in opt:
                    p.P[:, :2] *= opt["grow"]
            pieces.append(Piece(p, how, 1.25 if how == "skin" and "Hands" in part else 0.9 if how == "skin" else 1.0, opt, "skin" if how == "skin" else "cloth"))
    # the head
    src = BASE[sex]
    face = dict(q.get("face", {}))
    line = q.get("line")
    import hairs
    if line is None and q.get("hair"):
        line = {"ring": "bald", "bald": "bald"}.get(q["hair"], "child" if q.get("child") else "woman" if sex == "w" else "man")
    pq = dict(face, tone=tone, hair=hairc * 0.75, beardHair=beardc, age=q.get("lines", 0.0), child=1.0 if q.get("child") else 0.0, seed=sd, beard=q.get("beard") not in (None, "tash"),
              line=(hairs.BALD_LOW["bald"] if line == "bald" else hairs.LINES[line]) if q.get("hair") else None, top=hairs.LINES["bald"] if line == "bald" else None, shaven=q.get("hair") == "bald")
    if q.get("child"):
        face["child"] = 1.0
    hd = get(src, "SuperHero_Male" if sex == "m" else "Superhero_Female", 2200)
    pq["base"] = tone_ratio(hd)
    lift = heads.LIFT[sex]
    H = Piece(hd, "head", 2.3, kind="head")
    H.Q = hd.P + lift
    HP = heads.shape(H.Q, face)
    hd.P = HP - lift
    pieces.append(H)
    ey = get(src, "Eyes", 420)
    E = Piece(ey, "eye", 2.0, kind="eye")
    ey.P = eyes_follow(ey.P, H.Q, HP) if sex == "w" or face else ey.P
    pieces.append(E)
    neck(pieces, H)
    layer(pieces)
    tuck(pieces, base, sex)
    # hair: on the finished face, over the finished clothes
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    cl = [x for x in pieces if x.kind in ("cloth", "skin")]
    off, VV, FF = 0, [], []
    for x in cl:
        VV.append(x.p.P + lift)
        arms = bone_w(x.p.J, "arm", "hand", "thumb", "index", "middle", "ring", "pinky") > 0.35                              # they are held out in the resting pose
        FF.append(x.p.F[~arms[x.p.F].any(1)] + off)
        off += len(x.p.P)
    solid = BVHTree.FromPolygons([Vector(v) for v in np.concatenate(VV)], [tuple(int(i) for i in f) for f in np.concatenate(FF)])
    pic = hairs.picture(hairc, beardc, q.get("grey", 0.0), seed=sd)
    ih = K.BONES.index("Head")

    def on_head(P, F, UV, img, name, how, kind, dens=1.0):
        J = np.zeros((len(P), len(K.BONES)))
        z = P[:, 2]
        t = S((1.575 - z) / 0.12) * (1.0 if how != "beard" else 0.0)
        J[:, ih] = 1 - t
        J[:, K.BONES.index("spine_03")] = t
        x = Piece(K.Part(name, P - lift, J, F, UV, img, "made"), how, dens, kind=kind)
        x.Q = P
        pieces.append(x)
    hq = dict(q.get("hairShape", {}), line=hairs.LINES[line or "man"])
    if q.get("hair") and q["hair"] != "bald":
        h = hairs.Hair(HP, hd.F, sd + 11, solid)
        hairs.STYLES["under" if q.get("hat") and q["hair"] not in ("loose", "bob", "plait", "back", "ring") else q["hair"]](h, hq)
        P, F, UV = h.tris()
        if q.get("hat"):                                                              # nothing of it above the hat's edge
            el = np.degrees(np.arctan2(P[:, 2] - 1.69, np.hypot(P[:, 0], P[:, 1] - h.sk.c.y)))
            k = el[F].mean(1) < 62
            F, UV = F[k], UV[k]
            for i in np.nonzero(el > 20)[0]:
                v = Vector(P[i]) - h.sk.c
                s = h.sk.at(v, 0.009)[0] - h.sk.c
                if v.length > s.length:
                    P[i] = (h.sk.c + s)[:]
        on_head(P, F, UV, pic, "hair", "block", "hair")
    if q.get("beard"):
        h = hairs.beard(HP, hd.F, q)
        P, F, UV = h.tris()
        on_head(P, F, UV, pic, "beard", "block", "hair")
    P, F, UV = heads.brows(HP, hd.F, face)
    on_head(P, F, np.stack([UV[..., 0] + (0.0 if q.get("grey", 0) < 0.6 else 0.5), UV[..., 1]], -1)[F], pic, "brows", "block", "hair")
    if q.get("hat"):
        more = []
        if q["hat"] in ("tricorn", "peaked", "kettle"):
            (P, F, UV), more = getattr(sew, q["hat"])(hairs.Hair(HP, hd.F, 7).sk.c.y)
        else:
            P, F, UV = headwear(q["hat"], HP, hd.F, q)
        a = K.Person("penelope").part("Penelope_Shawl") if q["hat"] != "straw" else K.Person("ariadne").part("Ariadne_Tier_ochre")
        u0, u1 = np.percentile(a.UV.reshape(-1, 2), 25, 0), np.percentile(a.UV.reshape(-1, 2), 70, 0)
        c = K.Part("hat", P, None, F, u0 + (u1 - u0) * UV, a.img, "made")
        on_head(P, F, c.UV, a.img, "hat", "T", "cloth", 1.1)
        for n, (P, F, UV, slot) in enumerate(more):
            on_head(P, F, UV, sew.cloth(0.02, 3), "hat%d" % n, slot, "cloth", 1.1)
        slots.setdefault("T", slots["A"])
    if q.get("patch"):
        P, F, UV = sew.patch(hairs.Hair(HP, hd.F, 7), q["patch"])
        on_head(P, F, UV, sew.cloth(0.02, 3), "patch", "X", "cloth", 1.3)
    # the build and the bones
    sc = frame(q, base)
    if q.get("child") and sex == "w":
        q.setdefault("build", {})["bust"] = -1.5
    for x in pieces:
        x.p.P = fatten(x.p.P, x.p.J, base, q.get("build", {})) if x.kind not in ("head", "eye", "hair") else x.p.P
        x.N = K.normals(x.p.P, x.p.F)
        x.p.P = K.reproportion(base, sc, x.p.P, x.p.J)
    # the picture: every piece's charts packed into one, each given room for its size on the body
    rects, where, items = [(HAIR_PX, HAIR_PX)], [], []
    for n, x in enumerate(pieces):
        if x.how == "block":
            continue
        ch = K.charts(x.p)
        h, w = x.p.img.shape[:2]
        T = x.p.P[x.p.F]
        A3 = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
        U = x.p.UV * [w, h]
        e, f = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
        A2 = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]) / 2
        whole = math.sqrt(A3.sum() / max(A2.sum(), 1e-6))
        for c in range(ch.max() + 1):
            m = ch == c
            s = math.sqrt(A3[m].sum() / max(A2[m].sum(), 1e-6))
            s = min(max(s, whole * 0.4), whole * 2.5) * x.dens * 430
            lo, hi = U[m].reshape(-1, 2).min(0), U[m].reshape(-1, 2).max(0)
            items.append((n, np.nonzero(m)[0], lo, s, hi - lo))
            rects.append(((hi[0] - lo[0]) * s, (hi[1] - lo[1]) * s))
    scale, at = K.pack(rects, ATLAS, 2, fixed=(0,))
    out, tag = np.zeros((ATLAS, ATLAS, 5), np.float32), np.zeros((ATLAS, ATLAS), np.int16)
    for x in pieces:
        x.px = np.zeros((len(x.p.F), 3, 2))
        x.rate = []
    for (n, faces, lo, s, size), (ox, oy) in zip(items, at[1:]):
        x = pieces[n]
        h, w = x.p.img.shape[:2]
        t = (x.p.UV[faces] * [w, h] - lo) * s * scale + [ox, oy]
        x.px[faces] = t
        x.rate.append(1 / max(s * scale, 1e-6))
        K.raster(t, np.concatenate([x.p.UV[faces], x.Q[x.p.F[faces]]], -1), ATLAS, out, tag, n + 1)
    pict = np.zeros((ATLAS, ATLAS, 3))
    for n, x in enumerate(pieces):
        m = tag == n + 1
        if x.how == "block" or not m.any():
            continue
        im = K.even(x.p.img) if x.opt.get("even") else x.p.img[..., :3]
        for _ in range(int(max(0, round(math.log2(max(1.0, float(np.median(x.rate)))))))):
            if min(im.shape[:2]) > 64:
                im = (im[0::2, 0::2] + im[1::2, 0::2] + im[0::2, 1::2] + im[1::2, 1::2]) / 4
        p = out[m][:, 2:].astype(np.float64)
        if x.how == "eye":
            im = heads.iris(im, hexc(q.get("eyes", "#5a3a22")))
        c = K.sample(im, out[m][:, :2].astype(np.float64)).astype(np.float64)
        if x.how == "head":
            c = heads.paint(c, p, pq)
        elif x.how == "eye":
            c = np.clip(c * 1.02, 0, 1)
        elif x.how == "skin":
            c = skin(c, x.opt.get("base", tone_ratio(x.p)), tone, p, sd, 0.97 if q.get("child") else 0.35 if sex == "w" else float(q.get("smooth", 0.0)))
            if q.get("buttoned") and x.p.name.endswith("Chest"):                          # a shirt closed to the neck, where the finished men go bare-chested
                hid = S((1.500 + 0.012 * S((p[..., 1] - 0.0) / 0.06) - p[..., 2]) / 0.003)[..., None]
                c = c * (1 - hid) + hid * np.clip(slots[q["buttoned"]] * (0.94 + 0.05 * noise(p, 60, sd) - 0.25 * G(p[..., 0] / 0.0016) + 0.03 * np.sin(p[..., 0] * 260))[..., None], 0, 1)
        else:
            refs = [(hexc(a), b) for a, b in x.how] if isinstance(x.how, list) else [(tone_ratio(x.p) * (1.0 if not x.opt.get("even") else K.lum(im).mean() / K.lum(x.p.img[..., :3]).mean()), x.how)]
            if "flat" in x.opt:
                u = out[m][:, :2]
                f = x.opt["flat"]
                k = (u[:, 0] >= f[0]) & (u[:, 0] <= f[2]) & (u[:, 1] >= f[1]) & (u[:, 1] <= f[3])
                c[k] = refs[0][0] * 0.82
            c = trims(dye(c, refs, slots), p, x, q, slots)
            c = weather(c, p, age, sd)
        pict[m] = c
    ox, oy = at[0]
    hp = np.asarray(Image.fromarray((pic * 255).astype(np.uint8)).resize((HAIR_PX, HAIR_PX), Image.LANCZOS), np.float64) / 255
    pict[oy:oy + HAIR_PX, ox:ox + HAIR_PX] = hp[::-1]
    tag[oy:oy + HAIR_PX, ox:ox + HAIR_PX] = 999
    pict = K.bleed(pict, tag > 0, 5)
    pict[~K_grow(tag > 0, 5)] = pict[tag > 0].mean(0)
    # one mesh
    PP, NN, UU, JJ, FF, off = [], [], [], [], [], 0
    for x in pieces:
        uv = (x.p.UV * HAIR_PX + [ox, oy]) if x.how == "block" else x.px
        uv = uv / ATLAS
        key = np.concatenate([x.p.F.reshape(-1, 1), np.round(uv.reshape(-1, 2) * ATLAS * 8)], 1).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        v = x.p.F.reshape(-1)[first]
        PP.append(x.p.P[v]); NN.append(x.N[v]); JJ.append(x.p.J[v]); UU.append(uv.reshape(-1, 2)[first])
        FF.append(inv.reshape(-1, 3) + off)
        off += len(first)
    P, N, U, J, F = (np.concatenate(a) for a in (PP, NN, UU, JJ, FF))
    buf = io.BytesIO()
    Image.fromarray((np.clip(pict[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(buf, "JPEG", quality=84, subsampling=0, optimize=True)
    size = K.write(path, base, sc, P, N, U, J, F, buf.getvalue(), q["id"], {"recipe": q["id"], "mixedFrom": sorted({x.p.src for x in pieces} - {"made"})})
    if not quiet:
        print("%-14s %5d triangles %5d points %4d KB (picture %d KB), %.2f m tall" % (q["id"], len(F), len(P), size // 1024, len(buf.getvalue()) // 1024, P[:, 2].max()))
    return {"tris": len(F), "bytes": size, "height": float(P[:, 2].max())}


def eyes_follow(P, was, now):
    """each eye goes, in one piece, where the skin round it went"""
    out = P.copy()
    for sg in (-1, 1):
        m = P[:, 0] * sg > 0
        c = P[m].mean(0)
        d = np.linalg.norm(was - c, axis=1)
        k = np.argsort(d)[:40]
        w = np.exp(-(d[k] / 0.02) ** 2)
        go = ((now - was)[k] * w[:, None]).sum(0) / w.sum()
        out[m] += go
    return out


OVER = ("over", "Belt", "Rope", "Pouch", "Hood", "Cowl", "Cloak", "Neckerchief", "Sash", "Girdle", "Shawl", "Knot", "Apron", "Cord", "Tails")


def layer(pieces, gap=0.007):
    """what is worn over something lies outside it: the clothes come from different people, cut for different hips"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    under = []
    for x in pieces:
        if x.kind != "cloth" and x.kind != "skin":
            continue
        if any(w in x.p.name for w in OVER) and under and "SashEnd" not in x.p.name:
            P = np.concatenate([u.p.P for u in under])
            F = np.concatenate([u.p.F + o for u, o in zip(under, np.cumsum([0] + [len(u.p.P) for u in under]))])
            t = BVHTree.FromPolygons([Vector(v) for v in P], [tuple(int(i) for i in f) for f in F])
            q, go = x.p.P, np.zeros(len(x.p.P))
            ax = np.stack([np.zeros(len(q)), np.full(len(q), 0.01), q[:, 2]], 1)
            for i in np.nonzero((q[:, 2] < 1.42) & (np.abs(q[:, 0]) < 0.30))[0]:             # how far out, level, is what lies under it
                d = q[i] - ax[i]
                r = np.linalg.norm(d)
                if r < 0.03:
                    continue
                d /= r
                h = t.ray_cast(Vector(ax[i] + d * 0.45), Vector(-d), 0.45)[0]
                if h is not None:
                    go[i] = max(0.0, np.linalg.norm(np.array(h) - ax[i]) + x.opt.get("gap", gap) - r)
            go = np.where(go > (0.16 if "Cloak" in x.p.name else 0.09), 0, go)
            e = np.concatenate([x.p.F[:, [0, 1]], x.p.F[:, [1, 2]], x.p.F[:, [2, 0]]])
            for _ in range(3):                                                              # and its neighbours come along, so that no spikes stand out
                n, c = np.zeros(len(q)), np.zeros(len(q))
                for a, b in ((0, 1), (1, 0)):
                    np.add.at(n, e[:, a], go[e[:, b]]); np.add.at(c, e[:, a], 1)
                go = np.maximum(go, n / np.maximum(c, 1) * 0.9)
            d = q - ax
            x.p.P = q + d / np.maximum(np.linalg.norm(d, axis=1), 0.03)[:, None] * go[:, None]
        under.append(x)


def tuck(pieces, base, sex):
    """a neck under every collar; collars that lie against it; nothing kept that a shawl or a cloak hides"""
    from mathutils import Vector
    for x in pieces:
        if x.opt.get("under"):                                                          # the chest inside a tunic: it must not show through
            t = K.tree(*[y.p for y in pieces if y.kind == "cloth" and any(w in y.p.name for w in ("Body", "Arms"))])
            for i, v in enumerate(x.p.P):
                p, n, _, d = t.find_nearest(Vector(v))
                if p is not None and d < 0.06 and (Vector(v) - p).dot(n) > -0.016:
                    x.p.P[i] = p - n * 0.016
    skins = [x.p for x in pieces if x.kind in ("skin", "head") and "Hands" not in x.p.name]
    if skins:
        t = K.tree(*skins)
        for x in pieces:
            if x.p.name.endswith("Waistcoat"):
                q = x.p.P
                for i in np.nonzero((q[:, 2] > 1.44) & (np.abs(q[:, 0]) < 0.135))[0]:
                    p, n, _, d = t.find_nearest(Vector(q[i]))
                    if p is not None and 0.012 < d < 0.09:
                        w = float(S((q[i, 2] - 1.44) / 0.05) * S((0.135 - abs(q[i, 0])) / 0.03))
                        q[i] = np.array(Vector(q[i]).lerp(p + (Vector(q[i]) - p).normalized() * 0.012, w))
    for n, x in enumerate(pieces):
        if x.kind == "cloth" and any(w in x.p.name for w in ("Shawl", "Cloak", "Hood", "Cowl")):
            t = K.tree(x.p)
            far = 0.16 if "Cloak" in x.p.name else 0.06
            for y in pieces[:n]:
                if y.kind != "cloth" or any(w in y.p.name for w in ("Cloak", "Hood", "Knot")):
                    continue
                N = K.normals(y.p.P, y.p.F)
                hid = np.zeros(len(y.p.P), bool)
                for i, v in enumerate(y.p.P):
                    p, _, _, d = t.find_nearest(Vector(v))
                    hid[i] = p is not None and ("Cloak" not in x.p.name or v[1] > 0.05) and (d < 0.004 or (d < (0.06 if "Sleeve" in y.p.name else far) and abs((Vector(v) - p).normalized().dot(Vector(N[i]))) > 0.75))
                keep = ~hid[y.p.F].all(1)
                if keep.any() and not keep.all():
                    y.p, y.Q = y.p.keep(keep), y.Q[np.unique(y.p.F[keep])]


def made_skirt(base, hem=0.24, pleats=22, full=1.0, n=56):
    """a closed, pleated skirt, on the women's frame: as wide as the goddess's, whose own is open to the hip at one side. Its knees bend with the knees, so whoever wears it can sit."""
    g = K.Person("athena-goddess").part("Goddess_Skirt")
    from mathutils import Vector
    t = K.tree(g)
    zs = np.concatenate([np.linspace(1.105, 0.90, 5), np.linspace(0.82, hem, 9)])
    az = np.linspace(0, 2 * math.pi, n + 1)
    c = np.array([0, 0.035])
    R = np.full((len(zs), n), np.nan)
    for j, z in enumerate(zs):
        for i in range(n):
            d = Vector((math.sin(az[i]), -math.cos(az[i]), 0))
            h = t.ray_cast(Vector((c[0], c[1], max(z, 0.27))) + d * 0.5, -d, 0.5)[0]
            if h is not None and (h - Vector((c[0], c[1], h.z))).length > 0.09:
                R[j, i] = (h - Vector((c[0], c[1], h.z))).length
    for j in range(len(zs)):
        ok, k = ~np.isnan(R[j]), np.arange(n)
        if ok.sum() < n // 3:
            continue
        R[j] = np.interp(k, np.concatenate([k[ok] - n, k[ok], k[ok] + n]), np.tile(R[j][ok], 3))
        for _ in range(4):
            R[j] = np.maximum(R[j] * 0.3, 0.25 * np.roll(R[j], 1) + 0.5 * R[j] + 0.25 * np.roll(R[j], -1))
    good = [j for j in range(len(zs)) if not np.isnan(R[j]).any()]
    R = np.stack([R[min(good, key=lambda g: abs(g - j))] for j in range(len(zs))])
    for i in range(n):                                                                  # and even from top to bottom, never narrower than above it
        R[:, i] = np.maximum.accumulate(R[:, i] * np.linspace(1, 1.0, len(zs)))
        R[1:-1, i] = (R[:-2, i] + 2 * R[1:-1, i] + R[2:, i]) / 4
    P, J, F, UV = [], [], [], []
    B = {b: K.BONES.index(b) for b in ("pelvis", "spine_01", "thigh_l", "thigh_r", "calf_l", "calf_r")}
    for j, z in enumerate(zs):
        v = (zs[0] - z) / (zs[0] - hem)
        for i in range(n + 1):
            a = az[i]
            wave = math.sin(pleats * a + 0.9 * math.sin(3 * a)) * (0.0015 + 0.0125 * v) + 0.006 * v * math.sin(5 * a + 1)
            r = (R[j, i % n] + 0.004) * (1 + (full - 1) * v) + wave + 0.018 * v
            x, y = c[0] + r * math.sin(a), c[1] - r * math.cos(a)
            P.append((x, y, z + 0.010 * v * math.sin(4 * a + 2)))
            w = np.zeros(len(K.BONES))
            th = 0.90 * float(S((0.99 - z) / 0.27))
            ca = 0.80 * float(S((0.60 - z) / 0.26))
            lr = float(S(0.5 + x / 0.17))
            sp = 0.6 * float(S((z - 1.0) / 0.10))
            for s, k in (("l", lr), ("r", 1 - lr)):
                w[B["thigh_" + s]] += th * k * (1 - ca)
                w[B["calf_" + s]] += th * k * ca
            w[B["pelvis"]] += (1 - th) * (1 - sp)
            w[B["spine_01"]] += (1 - th) * sp
            J.append(w)
            UV.append((i / n, 1 - v))
    m = n + 1
    for j in range(len(zs) - 1):
        for i in range(n):
            a = j * m + i
            F += [(a, a + m, a + m + 1), (a, a + m + 1, a + 1)]
    P, UV, F = np.array(P), np.array(UV), np.array(F)
    H, W = 384, 1024                                                                     # its picture: the shade in the pleats, the weave, a stitched hem
    u, v = np.meshgrid((np.arange(W) + 0.5) / W, 1 - (np.arange(H) + 0.5) / H)
    a = u * 2 * math.pi
    ph = np.sin(pleats * a + 0.9 * np.sin(3 * a))
    fine = np.sin(pleats * 2.3 * a + 2 * np.sin(4 * a) + 3 * v)
    r = np.random.default_rng(5)
    th = np.repeat(r.random((1, W)), H, 0) * 0.5 + np.repeat(r.random((H, 1)), W, 1) * 0.35 + r.random((H, W)) * 0.4 - 0.62
    d = 1 - v
    l = 0.60 * (1 + (0.10 + 0.16 * d) * ph + 0.035 * fine + 0.07 * th) * (1 - 0.18 * S((0.06 - d) / 0.06))
    l = l * (1 - 0.22 * G((d - 0.955) / 0.003) * (np.sin(u * 900) > -0.2)) * (1 - 0.12 * S((d - 0.985) / 0.01))
    img = np.repeat(l[..., None], 3, 2).astype(np.float32)[::1]
    return K.Part("Made_Skirt", P, np.array(J), F, UV[F], img, "made")


def neck(pieces, H):
    """the head's neck and the chest it stands on come from two people: the chest is drawn in under the neck, the neck's edge is laid on the chest"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = lambda P, F: BVHTree.FromPolygons([Vector(v) for v in P], [tuple(int(i) for i in f) for f in F])
    P, F = H.p.P, H.p.F
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    u, n = np.unique(e, axis=0, return_counts=True)
    rim = np.unique(u[n == 1])
    rim = rim[P[rim, 2] < 1.56]
    chests = [x for x in pieces if x.kind == "skin" and x.p.P[:, 2].max() > 1.45 and np.abs(x.p.P[:, 0]).min() < 0.03]
    if not chests or not len(rim):
        return
    H.rim = float(P[rim, 2].mean())
    ht = tree(P, F)
    for x in chests:
        q = x.p.P
        for i in np.nonzero((q[:, 2] > H.rim - 0.01) & (np.hypot(q[:, 0], q[:, 1]) < 0.16))[0]:
            v = Vector(q[i])
            p, nn, _, d = ht.find_nearest(v)
            if p is None or d > 0.09:
                continue
            if (v - p).dot(nn) > -0.004:                                                  # outside, or as good as
                t = float(S((q[i, 2] - H.rim + 0.01) / 0.02))
                q[i] = np.array(v.lerp(p - nn * 0.004, t))
    ct = tree(np.concatenate([x.p.P for x in chests]), np.concatenate([x.p.F + o for x, o in zip(chests, np.cumsum([0] + [len(x.p.P) for x in chests]))]))
    go = np.zeros((len(rim), 3))
    for j, i in enumerate(rim):
        p, nn, _, d = ct.find_nearest(Vector(P[i]))
        if p is not None and d < 0.05:
            go[j] = np.array(p + nn * 0.0012) - P[i]
    for i in np.nonzero(P[:, 2] < H.rim + 0.07)[0]:
        d = np.linalg.norm(P[rim] - P[i], axis=1)
        w = np.exp(-(d / 0.008) ** 2) + 1e-9
        P[i] = P[i] + (go * w[:, None]).sum(0) / w.sum() * float(S(1 - d.min() / 0.045))


def K_grow(m, n):
    m = m.copy()
    for _ in range(n):
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m |= np.roll(m, d, (0, 1))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--outdir", default=OUTDIR)
    ap.add_argument("--recipes", default=os.path.join(K.HERE, "recipes.json"))
    ap.add_argument("--random", type=int, default=0)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    os.makedirs(a.outdir, exist_ok=True)
    if a.random:
        import chance
        qs = [chance.recipe(a.seed + i) for i in range(a.random)]
        print(json.dumps(qs, indent=1))
    else:
        qs = json.load(open(a.recipes, encoding="utf8"))["extras"]
        if a.only:
            qs = [q for q in qs if q["id"] in a.only.split(",")]
    if a.jobs > 1 and len(qs) > 1 and not a.random:
        run = os.path.join(K.HERE, "..", "bpy_run.py")
        lots = [qs[i::a.jobs] for i in range(a.jobs)]
        ps = [subprocess.Popen([sys.executable, run, os.path.abspath(__file__), "--", "--jobs", "1", "--outdir", a.outdir, "--recipes", a.recipes, "--only", ",".join(q["id"] for q in l)]) for l in lots if l]
        if any([p.wait() for p in ps]):
            raise SystemExit("an extra failed")
        return
    for q in qs:
        mix(q, os.path.join(a.outdir, q["id"] + ".glb"))


if __name__ == "__main__":
    main()
