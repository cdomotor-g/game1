"""Turn a building's Blender model into ONE simplified, printable solid (an STL), standing on its own tile.

    blender --background --python tools/blender/print_solid.py -- <building id> [--out PATH] [--voxel MM] [--keep-temp]

What it does, in order (the print rules are docs/models/README.md; every number is read from the repository):

 1. Asks `node tools/build-models.mjs --print-base <id>` for the BASE (the tile's own hexes, 3 mm thick, leaning in a
    touch, the building's name cut into the underside) and the numbers the model must stand to: millimetres to the metre,
    the top of the base as half-planes, the hall the model is fitted to.
 2. Reads the building's Blender model (the `hero` glb), fits it onto the tile exactly as the game does
    (docs/js/world.js sculptOf: scaled to the hall's depth, front on the hall's front, turned with the room).
 3. Rasterises it into a grid of voxels (default 0.12 mm) and keeps what is SOLID: a surface counts, and the outside is
    flooded in from the edge, so single sheets and unclosed shells still make a body.
 4. Drops what cannot print: flat sheets thinner than DROP_MM (window glass, lead bars, cards), everything standing on
    the flat ground patch, and loose bits that do not stand on the base. Thickens what is thinner than MIN_MM but real
    (a column, a pole, a rail) up to MIN_MM. Never makes a hole.
 5. Per-building `OVERRIDES` (below) merge what has to be merged: an open arcade under a floor becomes one block
    (a floor hung over nothing cannot print) with pointed-arch recesses (45 degrees) cut back in so it still reads.
 5b. A building with a drawing in print_plain.py (`PLAIN`) is not cut out of its model at all: its shapes are drawn plainly
    (walls, courses of roof, doors, windows) at the model's own sizes, because game detail comes out as lumps at this
    scale. Everything in FIRST_RULES (what was approved before that, and the scenery) keeps the steps above unchanged.
 6. Makes every overhang lean no more than 45 degrees: wherever a layer sticks out past the one below, the layer below
    is filled out in a 45-degree wedge (the same rule the built models keep, buildingModel.overhang).
 7. Keeps it on the tile (inside the top of the base, never past it), surfaces it with a smooth iso-surface, thins the
    triangles, unions it with the base (exact boolean) and writes the STL: millimetres, z up, the door on -x.
 8. Checks the result and prints PRINT_REPORT: one watertight solid, no loose pieces, the worst overhang, the thinnest
    part, the size and the height, and the count of triangles.

Only numpy and Blender's own modules are used. Nothing is downloaded.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# ------------------------------------------------------------------ the knobs
DROP_MM = 0.25        # a sheet or bar thinner than this is not a part: window glass, lead, straw cards, wire. Dropped.
MIN_MM = 0.60         # nothing that stands is thinner than this (print.minFeatureMm); a real thin part is thickened to it
GROUND_Z_M = 0.08     # the model's own ground patch (cobbles, grass) is flat and lower than this: the base replaces it
SHEET_MM, SHEET_GRID = 0.02, 0.25   # a flat face up and one down this close are a sheet; the grid they are looked for on
BODY_EMBED_MM = 0.4   # the body is sunk this far into the base so the union has real overlap
WEDGE_MM = 1.6       # an overhang is filled out in a 45-degree wedge only this far from what holds it up
SLICE_ANGLE = 45.0
CLOSE_R = 4            # voxels: gaps narrower than this (about 0.6 mm) are closed up
OVER_TOL_MM = 0.10      # the smoothed surface may stand this far past the top of the base (it is 0.5 mm from the tile's edge)
BLUR_SIGMA = 2.0      # voxels: how far edges are rounded (about 0.12 mm); the smoother the field, the fewer lumps
CRISP_SIGMA = 1.3     # the same for buildings after batch 1 (not FIRST_RULES): thin parts come out even, so edges can stay sharper
SLOPE_EVERY = 6        # an overhang's wedge steps in one voxel a layer except every 6th layer, so it stands at about 40 degrees: a margin under 45    # degrees from upright a face may lean out over nothing (buildingModel.overhang)

# Per-building decisions that no rule can read off a mesh. Keyed by the hero model's file id. Anything not listed gets
# the general treatment only. `podium`: an open arcade/undercroft below this height (metres, model's own) is filled to one
# block inside the walls (inset `inset`); `niches`: pointed-arch recesses cut back into it, `depth` deep, between
# `z0` and `z1`, the arches springing at `spring` (metres).
def _courses(top, half, pitch, n, thick, zs):
    """A thatched or shingled roof as `n` plain courses a side, for `solids`: each a wedge, thick at its foot; and before them a cut that clears what
    the model has above the roof's line. top = (gx, h) of the ridge, half = half the roof's width."""
    out = []
    for s in (-1, 1):
        at = lambda u, up=0.0, s=s: (top[0] + s * u, top[1] - u * pitch + up)
        out.append({"name": "off the roof", "along": "z", "z": [zs[0] - 0.6, zs[1] + 0.6], "cut": True,
                    "poly": [at(0), at(half + 0.8), (top[0] + s * (half + 0.8), top[1] + 1.5), (top[0], top[1] + 1.5)]})
        for i in range(n):
            u0, u1 = half * i / n, half * (i + 1) / n
            out.append({"name": "course", "along": "z", "z": zs, "poly": [at(u0, -0.35), at(u0), at(u1, thick), at(u1, -0.35)]})
    return out


OVERRIDES = {
    # the railway station (scenery, run with --scenery): the platform is one block, the space under its canopy solid (the canopy's slate is thinner
    # than a layer) with three shallow pointed-arch recesses between the posts (45 degrees at the head, a touch steeper), the clock a raised disc and
    # the name board a raised plate. gx is across the model (the platform side is -x), gz towards the front door.
    "station": {
        "solids": [
            {"name": "platform", "along": "z", "z": [-4.0, 4.0], "poly": [(-3.4, -0.3), (-1.7, -0.3), (-1.7, 0.6), (-3.4, 0.6)]},
            {"name": "under the canopy", "along": "z", "z": [-4.12, 4.12], "poly": [(-1.75, 0.5), (-3.45, 0.5), (-3.45, 2.2), (-1.75, 2.84)]},
            {"name": "clock", "along": "z", "z": [3.9, 4.2], "cyl": {"c": [0.0, 3.68], "r": 0.31}},
            {"name": "name board", "along": "z", "z": [3.9, 4.15], "poly": [(-0.9, 3.0), (0.9, 3.0), (0.9, 3.3), (-0.9, 3.3)]},
        ],
        "cuts": [
            {"name": "recess %d" % i, "along": "x", "x": [-3.5, -3.12],
             "poly": [(c - 0.85, 0.8), (c + 0.85, 0.8), (c + 0.85, 0.95), (c, 0.95 + 0.85 * 1.1), (c - 0.85, 0.95)]}
            for i, c in enumerate((-2.2, 0.0, 2.2))
        ],
    },
    # the middle castle (scenery, castle_print.py; heights from the ditch's floor, 0.6 under the courtyard): the earth it stands on and the ditch's far
    # bank are solid with 45-degree sides, the drawbridge is a causeway, the fire basket a solid drum, the gate's passage a deep pointed recess
    "castle": {
        "solids": [
            {"name": "earth", "along": "z", "z": [-19.2, 19.2], "poly": [(-19.8, -0.3), (19.8, -0.3), (19.8, 0.0), (19.2, 0.6), (-19.2, 0.6), (-19.8, 0.0)]},
            {"name": "causeway", "along": "z", "z": [19.0, 24.15], "poly": [(-1.9, -0.3), (1.9, -0.3), (1.9, 0.8), (-1.9, 0.8)]},
            {"name": "bank w", "along": "z", "z": [-24.15, 24.15], "poly": [(-24.15, -0.3), (-23.2, -0.3), (-23.2, 0.0), (-23.8, 0.6), (-24.15, 0.6)]},
            {"name": "bank e", "along": "z", "z": [-24.15, 24.15], "poly": [(24.15, -0.3), (23.2, -0.3), (23.2, 0.0), (23.8, 0.6), (24.15, 0.6)]},
            {"name": "bank n", "along": "x", "x": [-24.15, 24.15], "poly": [(-24.15, -0.3), (-23.2, -0.3), (-23.2, 0.0), (-23.8, 0.6), (-24.15, 0.6)]},
            {"name": "bank s", "along": "x", "x": [-24.15, 24.15], "poly": [(24.15, -0.3), (23.2, -0.3), (23.2, 0.0), (23.8, 0.6), (24.15, 0.6)]},
        ],
        "rounds": [{"name": "fire basket", "c": [17, -17], "r": [0.6, 0.85], "h": [21.9, 23.9]}],
    },
    # the ruined castle (scenery, ruin_print.py; its middle is 1.1 m east and 2.4 m south of its own frame's): the yard and the keep's floor are solid, the
    # stair and the hole in the hall's floor closed, so nothing opens under it
    "ruin": {
        "solids": [
            {"name": "yard", "along": "z", "z": [-18.3, 18.3], "poly": [(-18.3, -0.3), (18.3, -0.3), (18.3, 0.0), (-18.3, 0.0)]},
            {"name": "keep floor", "along": "z", "z": [-7.6, 2.8], "poly": [(-9.1, -0.3), (6.9, -0.3), (6.9, 0.3), (-9.1, 0.3)]},
        ],
    },
    # the Labyrinth's gate (scenery, labyrinth_print.py; heights from the ground, z from the middle of the plot, which is 4.94 behind the threshold): the
    # porch is solid behind two columns, under a soffit at 45 degrees, with the doorway a pointed recess, a line between its two leaves, and the double axe standing out over it
    "labyrinth-gate": {
        "blocks": [{"x": sorted((s * 3.1, s * 4.1)), "z": [6.69, 7.3], "h": [1.2, 3.3], "cut": True} for s in (-1, 1)],
        "rounds": [r for s in (-1, 1) for r in (
            {"name": "column", "c": [s * 1.85, 6.27], "r": [0.24, 0.32], "h": [0.7, 4.7]},
            {"name": "foot", "c": [s * 1.85, 6.27], "r": [0.36, 0.36], "h": [0.7, 0.95]},
            {"name": "capital", "c": [s * 1.85, 6.27], "r": [0.32, 0.46], "h": [4.1, 4.35]},
            {"name": "capital", "c": [s * 1.85, 6.27], "r": [0.46, 0.46], "h": [4.35, 4.7]})],
        "solids": [
            {"name": "porch", "along": "z", "z": [4.3, 6.09], "poly": [(-2.5, 0.6), (2.5, 0.6), (2.5, 4.7), (-2.5, 4.7)]},
            {"name": "soffit", "along": "x", "x": [-2.5, 2.5], "poly": [(6.05, 4.05), (6.64, 4.67), (6.05, 4.67)]},
        ],
        "cuts": [{"name": "doorway", "along": "z", "z": [5.0, 6.1], "poly": [(-1.0, 0.72), (1.0, 0.72), (1.0, 2.3), (0, 3.3), (-1.0, 2.3)]},
                 {"name": "between the leaves", "along": "z", "z": [4.75, 5.1], "poly": [(-0.09, 0.72), (0.09, 0.72), (0.09, 3.1), (0, 3.2), (-0.09, 3.1)]}],
        "discs": [{"name": "axe", "along": "z", "z": [6.0, 6.45], "poly": [(s * x, 3.93 + y) for x, y in ((0.0, 0.10), (0.42, 0.40), (0.60, 0.20), (0.63, 0.0), (0.60, -0.20), (0.42, -0.40), (0.0, -0.10))]} for s in (-1, 1)]
                 + [{"name": "haft", "along": "z", "z": [6.0, 6.52], "poly": [(-0.09, 3.42), (0.09, 3.42), (0.09, 4.4), (-0.09, 4.4)]}],
    },
    # The four below: gx is across the model gz towards the front door.
    # the iron rail is a low wall, the glass room one solid drum with its bars standing on it
    "lighthouse-stone": {
        "rounds": [
            {"name": "rail off", "c": [0, -2.0], "r": [2.4, 2.4], "inner": 1.36, "h": [9.34, 10.5], "cut": True},
            {"name": "rail wall", "c": [0, -2.0], "r": [2.04, 2.04], "inner": 1.68, "h": [9.0, 9.95]},
            {"name": "glass room", "c": [0, -2.0], "r": [1.14, 1.14], "h": [9.0, 12.3]},
        ],
    },
    # the dome is solid behind its slit, which stays as a groove
    "observatory-stone": {
        "rounds": [
            {"name": "drum", "c": [0, -2.68], "r": [2.9, 2.9], "h": [-0.3, 5.0]},
            {"name": "dome", "c": [0, -2.68], "r": [2.6, 2.4], "h": [4.9, 6.3]},
            {"name": "dome, upper", "c": [0, -2.68], "r": [2.4, 0.8], "h": [6.3, 7.5]},
        ],
        "solids": [{"name": "hall", "along": "z", "z": [-0.6, 5.5], "poly": [(-2.8, -0.3), (2.8, -0.3), (2.8, 2.6), (0, 4.2), (-2.8, 2.6)]}],
    },
    # the thatch is redrawn as four plain courses (its tufts came out as warts); the inside is solid behind a pointed doorway; the open wagon doors are
    # two thick leaves; the hay hatch and the four stalls are shallow recesses
    "stables-timber": {
        "blocks": [{"x": [-3.0, 3.0], "z": [6.06, 7.8], "h": [0.0, 4.4], "cut": True}]
                  + [{"x": sorted((s * 1.18, s * 1.62)), "z": [5.8, 7.05], "h": [-0.3, 2.35]} for s in (-1, 1)],
        "solids": [{"name": "inside", "along": "z", "z": [-6.0, 6.0], "poly": [(-2.75, -0.3), (2.75, -0.3), (2.75, 2.4), (0, 4.8), (-2.75, 2.4)]}]
                  + _courses((0.0, 5.20), 3.38, 0.88, 4, 0.20, [-6.45, 6.45])
                  + [{"name": "ridge", "along": "z", "z": [-6.5, 6.5], "cyl": {"c": [0.0, 5.18], "r": 0.34}}],
        "cuts": [
            {"name": "doorway", "along": "z", "z": [5.3, 6.3], "poly": [(-1.12, 0.05), (1.12, 0.05), (1.12, 1.55), (0, 2.6), (-1.12, 1.55)]},
            {"name": "hay hatch", "along": "z", "z": [5.72, 6.3], "poly": [(-0.6, 2.95), (0.6, 2.95), (0.6, 3.4), (0, 4.0), (-0.6, 3.4)]},
        ] + [{"name": "stall", "along": "x", "x": [2.42, 3.0], "poly": [(c - 0.56, 0.3), (c + 0.56, 0.3), (c + 0.56, 1.3), (c, 1.85), (c - 0.56, 1.3)]} for c in (-4.35, -1.45, 1.45, 4.35)],
    },
    # the galleries are solid behind a shallow opening. The stage house, the porch and the outside stair are redrawn plain: a stage under a pointed
    # opening, a gabled porch with two discs for its masks, six solid steps. The flag is a thick pennant, sloped underneath so it holds itself up
    "theatre-timber": {
        "blocks": [{"x": [-3.4, 3.4], "z": [-7.3, -2.4], "h": [6.2, 11.2], "cut": True},
                   {"x": [-2.6, 2.6], "z": [6.7, 9.2], "h": [0.0, 5.2], "cut": True},
                   {"x": [-0.28, 0.28], "z": [-3.28, -2.72], "h": [8.0, 11.0]}],
        "rounds": [
            {"name": "galleries", "c": [0, 0], "r": [6.3, 6.3], "inner": 4.55, "sides": 8, "h": [-0.3, 4.6]},
            {"name": "yard", "c": [0, 0], "r": [3.72, 3.72], "sides": 8, "h": [0.9, 8.0], "cut": True},
            {"name": "yard fronts", "c": [0, 0], "r": [4.6, 4.6], "inner": 4.0, "sides": 8, "h": [-0.3, 0.9]},
        ],
        "solids": [
            {"name": "stage house", "along": "z", "z": [-6.62, -2.9], "poly": [(-2.55, -0.3), (2.55, -0.3), (2.55, 6.6), (0, 8.6), (-2.55, 6.6)]},
            {"name": "stage house roof", "along": "z", "z": [-7.0, -2.6], "poly": [(-3.0, 6.25), (3.0, 6.25), (3.0, 6.6), (0, 9.0), (-3.0, 6.6)]},
            {"name": "stage", "along": "z", "z": [-6.5, -1.6], "poly": [(-2.45, -0.3), (2.45, -0.3), (2.45, 1.45), (-2.45, 1.45)]},
            {"name": "porch", "along": "z", "z": [6.2, 7.95], "poly": [(-1.32, -0.3), (1.32, -0.3), (1.32, 3.0), (0, 4.2), (-1.32, 3.0)]},
            {"name": "porch roof", "along": "z", "z": [5.9, 8.15], "poly": [(-1.75, 2.7), (1.75, 2.7), (1.75, 2.95), (0, 4.6), (-1.75, 2.95)]},
            {"name": "pennant", "along": "x", "x": [-0.24, 0.24], "poly": [(-2.8, 9.2), (-2.8, 10.9), (-4.4, 10.9), (-4.4, 10.8)]},
            {"name": "stair off", "facing": [0.7071, -0.7071], "z": [6.56, 7.9], "poly": [(-3.2, 0.0), (2.4, 0.0), (2.4, 4.0), (-3.2, 4.0)], "cut": True},
        ] + [{"name": "step", "facing": [0.7071, -0.7071], "z": [6.2, 7.5], "poly": [(x, -0.3), (1.8, -0.3), (1.8, h), (x, h)]}
             for x, h in ((-2.6 + 0.56 * i, 2.5 * (i + 1) / 6) for i in range(6))],
        "cuts": [
            {"name": "stage opening", "along": "z", "z": [-4.7, -2.3], "poly": [(-1.85, 1.45), (1.85, 1.45), (1.85, 5.3), (0, 7.3), (-1.85, 5.3)]},
            {"name": "porch doors", "along": "z", "z": [7.62, 8.3], "poly": [(-0.8, 0.1), (0.8, 0.1), (0.8, 1.7), (0, 2.55), (-0.8, 1.7)]},
        ],
        "discs": [{"name": "mask", "along": "z", "z": [7.9, 8.3], "cyl": {"c": [s * 0.42, 3.12], "r": 0.31}} for s in (-1, 1)],
    },
    "town-hall-arcade": {
        "trim_across": {"m": 0.02, "above": 5.70},   # no eaves: above this height nothing stands out sideways past the walls (the tile is narrowest where its hexes meet)
        "stair": {"x": [-2.0, 0.0], "gz0": 5.80, "z_top": 3.10, "tread_mm": 0.65, "parapet": {"w": 0.5, "h": 0.55}},
        "podium": {"h": 2.70, "inset": 0.10, "niches": {"depth": 0.55, "z0": 0.30, "z1": 2.60, "spring": 1.75}},
    },
}

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from print_plain import PLAIN      # noqa: E402  every building after batch 1 has its plain shapes there
OVERRIDES.update(PLAIN)


# approved before batch 2: their prints keep the rules they were approved with (loose cards kept; thin parts grown by the same amount whatever their own thickness)
FIRST_RULES = {"hut-log-thatch", "carpenter-timber", "tannery-plaster", "butcher-plaster", "dairy-stone", "town-hall-arcade",
               "lighthouse-stone", "observatory-stone", "stables-timber", "theatre-timber", "station", "castle", "labyrinth-gate"}
CARD_M2 = 0.12        # a loose card (a blade of grass, a straw, a leaf) is one or two triangles joined to nothing, smaller than this


def islands(G, T):
    """Each triangle's island (the triangles it is joined to, corner to corner), as a number."""
    _, inv = np.unique(np.round(G, 4), axis=0, return_inverse=True)
    W = inv.reshape(-1)[T]
    root = np.arange(W.max() + 1)
    while True:                                              # every corner takes the lowest number among the corners it is joined to, until nothing moves
        low = root[W].min(1); new = root.copy()
        for i in range(3):
            np.minimum.at(new, W[:, i], low)
        new = new[new]
        if (new == root).all():
            break
        root = new
    return root[W[:, 0]]


def loose_cards(G, T, small=0.0):
    """Which triangles are loose cards: one or two triangles joined to nothing else. Swollen to MIN_MM they come out as a ring of warts round the
    walls. And, where a building asks for it, every island whose longest side is under `small` metres (stones, tools, pegs)."""
    isl = islands(G, T); m = isl.max() + 1
    area = np.linalg.norm(np.cross(G[T[:, 1]] - G[T[:, 0]], G[T[:, 2]] - G[T[:, 0]]), axis=1) / 2
    n = np.bincount(isl, minlength=m); ar = np.bincount(isl, weights=area, minlength=m)
    lose = (n[isl] <= 2) & (ar[isl] < CARD_M2)
    if small:
        lo, hi = np.full((m, 3), 1e9), np.full((m, 3), -1e9)
        for i in range(3):
            np.minimum.at(lo, isl, G[T[:, i]]); np.maximum.at(hi, isl, G[T[:, i]])
        lose |= ((hi - lo).max(1) < small)[isl]
    return lose


def log(*a):
    print("PRINT:", *a, flush=True)


# ------------------------------------------------------------------ voxel helpers (numpy only)
def dil6(a):
    o = a.copy()
    o[1:] |= a[:-1]; o[:-1] |= a[1:]
    o[:, 1:] |= a[:, :-1]; o[:, :-1] |= a[:, 1:]
    o[:, :, 1:] |= a[:, :, :-1]; o[:, :, :-1] |= a[:, :, 1:]
    return o


def ero6(a):
    """Erode by one voxel (6-neighbourhood). Outside the grid is empty, except below it: the base is there."""
    o = a.copy()
    o[1:] &= a[:-1]; o[0] = False
    o[:-1] &= a[1:]; o[-1] = False
    o[:, 1:] &= a[:, :-1]; o[:, 0] = False
    o[:, :-1] &= a[:, 1:]; o[:, -1] = False
    o[:, :, 1:] &= a[:, :, :-1]
    o[:, :, :-1] &= a[:, :, 1:]; o[:, :, -1] = False
    return o


def dil26(a):
    o = a.copy()
    o[1:] |= a[:-1]; o[:-1] |= a[1:]
    a2 = o.copy()
    o[:, 1:] |= a2[:, :-1]; o[:, :-1] |= a2[:, 1:]
    a3 = o.copy()
    o[:, :, 1:] |= a3[:, :, :-1]; o[:, :, :-1] |= a3[:, :, 1:]
    return o


def dil(a, r):
    """Grow by r voxels, alternating the cube and the octahedron so the growth is round, not faceted."""
    for i in range(r):
        a = dil26(a) if i % 2 == 0 else dil6(a)
    return a


def ero(a, r):
    for i in range(r):
        a = ~(dil26(~a) if i % 2 == 0 else dil6(~a))
        a[0] = a[-1] = False; a[:, 0] = a[:, -1] = False; a[:, :, -1] = False
    return a


def opening(a, r):
    return dil(ero(a, r), r)


def _bad_cell_table():
    """For each of the 256 ways the corners of a cell can be solid or empty: is the solid part, or the empty part, in more
    than one piece (corners joined along cube edges)? Such a cell would give a surface that touches itself."""
    corners = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    nb = [[j for j, q in enumerate(corners) if sum(abs(p[i] - q[i]) for i in range(3)) == 1] for p in corners]

    def pieces(sel):
        sel = set(sel); n = 0
        while sel:
            n += 1; st = [sel.pop()]
            while st:
                a = st.pop()
                for b in nb[a]:
                    if b in sel:
                        sel.remove(b); st.append(b)
        return n
    t = np.zeros(256, dtype=bool)
    for m in range(256):
        solid = [i for i in range(8) if m >> i & 1]; empty = [i for i in range(8) if not m >> i & 1]
        t[m] = pieces(solid) > 1 or pieces(empty) > 1
    return t, corners


_BAD, _CORNERS = _bad_cell_table()


def fix_ambiguous(S):
    """Fill every cell whose solid or empty corners fall in two pieces (a checkerboard, or two corners touching only
    at a point): no surface can follow that without pinching onto itself. Adds voxels, never removes."""
    for _ in range(10):
        cx, cy, cz = (n - 1 for n in S.shape)
        idx = np.zeros((cx, cy, cz), dtype=np.uint8)
        for bit, (dx, dy, dz) in enumerate(_CORNERS):
            idx |= (S[dx:dx + cx, dy:dy + cy, dz:dz + cz].astype(np.uint8) << bit)
        bad = _BAD[idx]
        if not bad.any():
            break
        add = np.zeros_like(S)
        for dx, dy, dz in _CORNERS:
            add[dx:dx + cx, dy:dy + cy, dz:dz + cz] |= bad
        S = S | add
    return S


def grow_within(seed, allowed, limit=100000):
    """Flood: grow `seed` through `allowed` (6-connected) until nothing more is reached."""
    reach = seed & allowed
    for _ in range(limit):
        nxt = dil6(reach) & allowed
        if nxt.sum() == reach.sum():
            return nxt
        reach = nxt
    return reach


# ------------------------------------------------------------------ the numbers from the repository
def node_spec(bid, tmp):
    r = subprocess.run(["node", "tools/build-models.mjs", "--print-base", bid, tmp], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("build-models --print-base failed:\n" + r.stdout + r.stderr)
    return json.load(open(os.path.join(tmp, bid + ".spec.json"))), os.path.join(tmp, bid + ".base.stl")


def read_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = {"solver": "MANIFOLD", "cache": None, "save_cache": None, "id": None, "out": None, "voxel": 0.10, "keep": False, "target_tris": 40000, "report": None, "scenery": None, "cache_kept": False}
    i = 0
    while i < len(argv):
        t = argv[i]
        if t == "--out": a["out"] = argv[i + 1]; i += 1
        elif t == "--voxel": a["voxel"] = float(argv[i + 1]); i += 1
        elif t == "--tris": a["target_tris"] = int(argv[i + 1]); i += 1
        elif t == "--report": a["report"] = argv[i + 1]; i += 1
        elif t == "--solver": a["solver"] = argv[i + 1]; i += 1
        elif t == "--cache": a["cache"] = argv[i + 1]; a["cache_kept"] = True; i += 1
        elif t == "--save-cache": a["save_cache"] = argv[i + 1]; i += 1
        elif t == "--scenery": a["scenery"] = argv[i + 1]; i += 1
        elif t == "--keep-temp": a["keep"] = True
        else: a["id"] = t
        i += 1
    if not a["id"]:
        raise SystemExit("usage: blender -b -P tools/blender/print_solid.py -- <building id> [--out PATH] [--voxel MM] [--tris N]")
    return a


# ------------------------------------------------------------------ the model, on the tile
def load_model(spec):
    """The hero glb as (triangles in stage-metre-free millimetres, STL frame), fitted the way world.js sculptOf fits it."""
    hero = spec["hero"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=spec.get("modelPath") or os.path.join(ROOT, "docs/world/models/buildings", hero + ".glb"))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    verts, tris = [], []
    n0 = 0
    for o in meshes:
        m = o.data
        m.calc_loop_triangles()
        co = np.empty(len(m.vertices) * 3, dtype=np.float64)
        m.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        # the object's own transform (glTF import puts y-up into z-up on the object or the data: apply what is there)
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        lt = np.empty(len(m.loop_triangles) * 3, dtype=np.int64)
        m.loop_triangles.foreach_get("vertices", lt)
        verts.append(co); tris.append(lt.reshape(-1, 3) + n0); n0 += len(co)
    V = np.vstack(verts); T = np.vstack(tris)
    # Blender (x, y, z) -> the game's glTF frame (x, y up, z towards the door): gx = x, gy = z, gz = -y
    G = np.stack([V[:, 0], V[:, 2], -V[:, 1]], axis=1)
    return G, T


def fit_to_tile(G, spec):
    """Model (glTF metres) -> the STL frame (millimetres, z up) exactly as the game stands it on the built model's hall."""
    k = spec["mmPerM"]; B = spec["baseMm"]
    room = spec["room"]; hs = spec["heroSpec"]
    if not hs.get("walls"):
        # no hall to fit by (a well, an open pavilion): `fit` is the part of the model that stands for the building (model metres)
        # and `onto` the part of the built footprint it goes on (stage metres), as in world.js sculptOf
        fx0, fx1, fz0, fz1 = hs["fit"]; ox0, ox1, oz0, oz1 = hs["onto"]
        th = math.radians(hs.get("turn", 0))                 # `turn`: the model turned on the tile, as a hall is (-90: its front to -x)
        aw, ad = (fz1 - fz0, fx1 - fx0) if hs.get("turn", 0) % 180 else (fx1 - fx0, fz1 - fz0)
        s = min((ox1 - ox0) / aw, (oz1 - oz0) / ad)
        px, pz, at = -(fx0 + fx1) / 2 * s, -(fz0 + fz1) / 2 * s, [(ox0 + ox1) / 2, (oz0 + oz1) / 2]
        rx, rz = G[:, 0] * s + px, G[:, 2] * s + pz
        sx, sz = rx * math.cos(th) + rz * math.sin(th) + at[0], -rx * math.sin(th) + rz * math.cos(th) + at[1]
        return np.stack([sx * k, -sz * k, G[:, 1] * s * k + B], axis=1), s, dict(ww=fx1 - fx0, wd=fz1 - fz0, s=s, px=px, pz=pz, th=th, at=at)
    ww, wd = hs["walls"]; dx = hs.get("doorAt", 0)
    s = min(room["d"] / wd, room["w"] / ww)
    door = room["doors"][0]["x"] if room["doors"] else 0
    x = max(-room["w"] / 2 + (ww / 2 + dx) * s, min(room["w"] / 2 - (ww / 2 - dx) * s, door))
    px, pz = x - dx * s, room["d"] / 2 - (wd / 2) * s
    th = math.radians(room["turn"])
    rx = G[:, 0] * s + px
    rz = G[:, 2] * s + pz
    sx = rx * math.cos(th) + rz * math.sin(th) + room["at"][0]
    sz = -rx * math.sin(th) + rz * math.cos(th) + room["at"][1]
    sy = G[:, 1] * s
    P = np.stack([sx * k, -sz * k, sy * k + B], axis=1)
    return P, s, dict(ww=ww, wd=wd, s=s, px=px, pz=pz, th=th, at=room["at"])


# ------------------------------------------------------------------ rasterise
def rasterise(P, T, lo, shape, v, drop_mask_tri):
    """Mark every voxel a triangle passes through (points sampled finer than a voxel)."""
    occ = np.zeros(shape, dtype=bool)
    A = P[T[:, 0]]; Bv = P[T[:, 1]]; C = P[T[:, 2]]
    el = np.maximum.reduce([np.linalg.norm(Bv - A, axis=1), np.linalg.norm(C - Bv, axis=1), np.linalg.norm(A - C, axis=1)])
    nn = np.clip(np.ceil(el / (0.45 * v)).astype(int), 1, 4000)
    for n in np.unique(nn):
        idx = np.where((nn == n) & ~drop_mask_tri)[0]
        if not len(idx):
            continue
        u, w = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        keep = (u + w) <= n
        u = u[keep] / n; w = w[keep] / n
        for chunk in np.array_split(idx, max(1, len(idx) * len(u) // 4_000_000 + 1)):
            pts = A[chunk][:, None, :] * (1 - u - w)[None, :, None] + Bv[chunk][:, None, :] * u[None, :, None] + C[chunk][:, None, :] * w[None, :, None]
            ij = np.floor((pts.reshape(-1, 3) - lo) / v).astype(int)
            ok = (ij >= 0).all(1) & (ij < np.array(shape)).all(1)
            ij = ij[ok]
            occ[ij[:, 0], ij[:, 1], ij[:, 2]] = True
    return occ


# ------------------------------------------------------------------ iso-surface (surface nets)
def surface_nets(f):
    """f: float field, inside < 0. Returns (verts in voxel coordinates, quads). Standard naive surface nets, numpy only."""
    nx, ny, nz = f.shape
    neg = f < 0
    cx, cy, cz = nx - 1, ny - 1, nz - 1
    # corner sign sum per cell
    cs = np.zeros((cx, cy, cz), dtype=np.int8)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                cs += neg[dx:dx + cx, dy:dy + cy, dz:dz + cz]
    mixed = (cs > 0) & (cs < 8)
    ci = np.argwhere(mixed)
    vid = -np.ones((cx, cy, cz), dtype=np.int64)
    vid[mixed] = np.arange(len(ci))
    acc = np.zeros((len(ci), 3)); cnt = np.zeros(len(ci))
    corners = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    edges = [(p, q) for p in corners for q in corners if p < q and sum(abs(p[i] - q[i]) for i in range(3)) == 1]
    for p, q in edges:
        f0 = f[ci[:, 0] + p[0], ci[:, 1] + p[1], ci[:, 2] + p[2]]
        f1 = f[ci[:, 0] + q[0], ci[:, 1] + q[1], ci[:, 2] + q[2]]
        cross = (f0 < 0) != (f1 < 0)
        t = np.where(cross, f0 / np.where(f0 == f1, 1, f0 - f1), 0)
        pt = np.array(p)[None, :] + t[:, None] * (np.array(q) - np.array(p))[None, :]
        acc += np.where(cross[:, None], pt, 0); cnt += cross
    verts = ci + acc / np.maximum(cnt, 1)[:, None]
    quads = []
    for ax in range(3):
        a1, a2 = (ax + 1) % 3, (ax + 2) % 3
        sl0 = [slice(None)] * 3; sl1 = [slice(None)] * 3
        sl0[ax] = slice(0, -1); sl1[ax] = slice(1, None)
        s0 = neg[tuple(sl0)]; s1 = neg[tuple(sl1)]
        edge = s0 != s1                              # shape: edges along ax, lattice points (i, j, k)
        e = np.argwhere(edge)
        # keep edges whose four surrounding cells exist (interior of the lattice in the other two axes)
        lim = [cx, cy, cz]
        ok = (e[:, a1] >= 1) & (e[:, a1] < lim[a1] + 0) & (e[:, a2] >= 1) & (e[:, a2] < lim[a2] + 0) & (e[:, ax] < lim[ax])
        e = e[ok]
        inside0 = s0[tuple(e.T)]
        cells = []
        for d1, d2 in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            c = e.copy(); c[:, a1] += d1; c[:, a2] += d2
            cells.append(vid[c[:, 0], c[:, 1], c[:, 2]])
        q = np.stack(cells, axis=1)
        good = (q >= 0).all(1)
        q = q[good]; inside0 = inside0[good]
        q = np.where(inside0[:, None], q, q[:, ::-1])
        quads.append(q)
    return verts, np.vstack(quads)


# ------------------------------------------------------------------ main
def main(a=None):
    a = a or read_args()
    t0 = time.time()
    tmp = tempfile.mkdtemp(prefix="print-")
    if a["scenery"]:
        # SCENERY (a thing with no tile or hall): the model's path, the scale, the base and the area it may stand on come from a JSON file
        # instead of `build-models.mjs --print-base`: {hero, modelPath, mmPerM, baseMm, tops, baseHulls, baseStl, heroSpec: {fit, onto}, room: null}
        spec = json.load(open(a["scenery"], encoding="utf8"))
        base_stl = spec["baseStl"]
    else:
        spec, base_stl = node_spec(a["id"], tmp)
    if not spec["hero"] or not (spec.get("room") or (spec["heroSpec"] or {}).get("fit")):
        raise SystemExit("%s has no Blender model with a hall to fit (hero %r)" % (a["id"], spec["hero"]))
    k = spec["mmPerM"]; B = spec["baseMm"]; v = a["voxel"]
    ov = OVERRIDES.get(spec["hero"], {})
    if a["cache"]:
        z = np.load(a["cache"]); verts, quads = z["verts"], z["quads"]; vox_metrics = json.loads(str(z["metrics"]))
    else:
        G, T = load_model(spec)
        if ov.get("squeeze"):                               # narrowed so its eaves stay on the tile where the hexes meet: [across, deep], about the model's middle
            G[:, 0] *= ov["squeeze"][0]; G[:, 2] *= ov["squeeze"][1]
        P, s, fit = fit_to_tile(G, spec)
        if ov.get("shift"):                                 # moved on the tile, for the same reason: [across, to the front], metres of the model
            dx, dz = ov["shift"]; c_, s_ = math.cos(fit["th"]), math.sin(fit["th"])
            P = P + np.array([dx * c_ + dz * s_, dx * s_ - dz * c_, 0.0]) * s * k
            fit["px"] += dx * s; fit["pz"] += dz * s
        log("model", spec["hero"], "tris", len(T), "fit scale", round(s, 4), "voxel", v, "mm")

        # the tile: the top of the base, as half-planes (stage metres) -> mask in the STL frame
        tops = spec["tops"]
        allx = []
        for lines in tops:
            # corners of this hexagon's top = pairwise intersections of consecutive lines
            for i in range(len(lines)):
                l, m = lines[i], lines[(i + 1) % len(lines)]
                det = l["n"][0] * m["n"][1] - l["n"][1] * m["n"][0]
                allx.append(((l["d"] * m["n"][1] - m["d"] * l["n"][1]) / det, (l["n"][0] * m["d"] - m["n"][0] * l["d"]) / det))
        allx = np.array(allx)
        X0, X1 = allx[:, 0].min() * k - 1, allx[:, 0].max() * k + 1
        Y0, Y1 = -allx[:, 1].max() * k - 1, -allx[:, 1].min() * k + 1
        first = spec["hero"] in FIRST_RULES or bool(a["scenery"])
        if not first:                                       # only as much grid as the building needs, and a margin for what is redrawn round it
            up = P[P[:, 2] > B + 0.3]
            X0, X1 = max(X0, up[:, 0].min() - 1.5), min(X1, up[:, 0].max() + 1.5)
            Y0, Y1 = max(Y0, up[:, 1].min() - 1.5), min(Y1, up[:, 1].max() + 1.5)
        Zlo = B - BODY_EMBED_MM
        Zhi = float(P[:, 2].max()) + 1.0
        lo = np.array([X0, Y0, Zlo])
        shape = (int(math.ceil((X1 - X0) / v)), int(math.ceil((Y1 - Y0) / v)), int(math.ceil((Zhi - Zlo) / v)))
        log("grid", shape, round(float(np.prod(shape)) / 1e6, 1), "M voxels")
        xc = lo[0] + (np.arange(shape[0]) + 0.5) * v
        yc = lo[1] + (np.arange(shape[1]) + 0.5) * v
        zc = lo[2] + (np.arange(shape[2]) + 0.5) * v

        inset = 0.02 / k                                   # stay 0.02 mm inside the top of the base (more would cut a groove where a hall fills the waist between two hexes)
        XX, YY = np.meshgrid(xc, yc, indexing="ij")
        sx, sz = XX / k, -YY / k
        tile2d = np.zeros(XX.shape, dtype=bool)
        for lines in tops:
            ok = np.ones(XX.shape, dtype=bool)
            for l in lines:
                # the edge two hexes share is not an edge of the tile: pulling it in cut a 0.2 mm slot down the middle of the building
                ok &= l["n"][0] * sx + l["n"][1] * sz <= l["d"] - (0.0 if l.get("inner") else inset)
            tile2d |= ok
        # which voxel column holds which spot of the model (for per-building rules): the hall's own frame, metres
        th = fit["th"]
        xr = (sx - fit["at"][0]) * math.cos(th) - (sz - fit["at"][1]) * math.sin(th)
        zr = (sx - fit["at"][0]) * math.sin(th) + (sz - fit["at"][1]) * math.cos(th)
        gx2 = (xr - fit["px"]) / fit["s"]; gz2 = (zr - fit["pz"]) / fit["s"]

        # 3. surface -> solid
        ground_tri = (G[T][:, :, 1].max(1) < GROUND_Z_M)    # the model's own flat ground: not part of the building
        ground_tri |= (P[T][:, :, 2].max(1) < B + 0.0)      # and anything under the base
        for bx in ov.get("leave", []):                      # `leave`: what stands wholly in this box (a barrow, a ladder) is left out; blocks and solids may redraw it
            q = G[T]
            hit = np.logical_and.reduce([(q[:, :, i].min(1) >= bx[n][0]) & (q[:, :, i].max(1) <= bx[n][1]) for i, n in ((0, "x"), (1, "h"), (2, "z"))])
            ground_tri |= hit
            log("left out:", bx.get("name", ""), int(hit.sum()), "triangles")
        if not first:
            cards = loose_cards(G, T, ov.get("small", 0)); ground_tri |= cards
            log("loose cards left out:", int(cards.sum()), "triangles")
        surf = rasterise(P, T, lo, shape, v, ground_tri)
        surf = dil6(surf)                                   # make the shell two voxels thick so the flood cannot leak
        outside = np.zeros(shape, dtype=bool)
        seed = np.zeros(shape, dtype=bool)
        seed[0] = seed[-1] = True; seed[:, 0] = seed[:, -1] = True; seed[:, :, -1] = True
        outside = grow_within(seed & ~surf, ~surf)
        S = ~outside
        S[:, :, 0] |= False
        log("solid", int(S.sum()), "voxels", round(time.time() - t0, 1), "s")
        # everything stands on the base: the ground layer is solid where the body meets it
        gl = int(round(BODY_EMBED_MM / v))                  # voxel layer index of the base's top
        S &= tile2d[:, :, None]
        ta = ov.get("trim_across")
        if ta is not None:
            # eaves, copings and quoins that stand out past the walls are cut flush: they would overhang, and where the tile
            # narrows (the waist between two hexes) they would be sliced off in a step instead
            zm = (zc - B) / k / fit["s"]
            S &= ((np.abs(gx2) <= fit["ww"] / 2 + ta["m"])[:, :, None]) | (zm <= ta["above"])[None, None, :]

        # 4. drop what is thinner than DROP_MM; sheets and wires
        r1 = max(1, int(round(DROP_MM / v / 2)))
        S1 = opening(S, r1)
        # loose bits: keep only what stands on the base (connected to the ground layer)
        floor = np.zeros(shape, dtype=bool)
        floor[:, :, gl:gl + 2] = True
        stand = grow_within(S1 & floor, S1)
        dropped_loose = int((S1 & ~stand).sum())
        S1 = stand
        # thicken what is real but thin
        rmin = int(math.ceil((MIN_MM / v - 1) / 2))         # radius of the ball that must fit: 2r+1 voxels across >= MIN_MM
        thick = opening(S1, rmin)
        thin = S1 & ~thick
        if first:
            S2 = S1 | dil(thin, rmin)                       # grow the thin parts until they are MIN_MM across
        else:
            # each thin part grows only by what it lacks: grown all by the same amount, a 0.4 mm eave came out fatter than a 0.7 mm one beside it, in lumps
            S2 = S1.copy(); rest = thin
            for r in range(rmin - 1, -1, -1):
                has = opening(S1, r) if r else S1
                S2 |= dil(rest & has, rmin - r); rest = rest & ~has
        S2 = ero(dil(S2, CLOSE_R), CLOSE_R) | S2             # close hairline gaps (a row of coping stones becomes one rail)
        if not first:
            S2 = opening(S2, rmin)                          # and what still sticks out narrower than MIN_MM (a nub, a splinter) goes
        S2 &= tile2d[:, :, None]
        log("thin parts thickened:", int(thin.sum()), "voxels; loose bits dropped:", dropped_loose, "voxels", round(time.time() - t0, 1), "s")

        # 4b. a stair that runs off the tile is folded up to fit: its steps are redrawn, fewer and bigger, in the room the tile has
        sr = ov.get("stair")
        if sr:
            x0, x1 = sr["x"]; gz0 = sr["gz0"]; zt = sr["z_top"]
            cols = (gx2 >= x0) & (gx2 <= x1)
            mid = (gx2 >= (x0 + x1) / 2 - 0.25) & (gx2 <= (x0 + x1) / 2 + 0.25)      # how far the tile reaches along the stair's middle
            run = 0.0
            for g in np.arange(gz0, gz0 + 12, 0.05):
                band = mid & (gz2 >= g) & (gz2 < g + 0.05)
                if band.any() and tile2d[band].all():
                    run = g + 0.05 - gz0
                else:
                    break
            n = max(2, int(run * k / sr["tread_mm"]))
            rise = zt / n
            t = np.clip(np.floor((gz2 - gz0) / run * n), 0, n - 1)
            step_h = zt - t * rise                                  # top of the tread under each spot
            pw, ph = sr["parapet"]["w"], sr["parapet"]["h"]
            slope_h = (zt + ph) - np.clip((gz2 - gz0) / run, 0, 1) * (zt - rise)
            edge = ((gx2 - x0) < pw) | ((x1 - gx2) < pw)
            top2d = np.where(edge, np.maximum(step_h, slope_h), step_h)
            zone = cols & (gz2 > gz0) & tile2d
            wide = (gx2 >= x0 - 0.15) & (gx2 <= x1 + 0.15) & (gz2 > gz0)
            zr_m = (zc - B) / k / fit["s"]
            S2 &= ~wide[:, :, None]                                       # what the model had out there (the part of its stair that fits the tile) goes
            S2 |= zone[:, :, None] & (zr_m[None, None, :] <= top2d[:, :, None])
            S2 &= tile2d[:, :, None]
            log("stair: %.2f m of run on the tile, %d steps of %.2f m" % (run, n, rise))

        # 5a. `blocks`: boxes the model's own thin parts are rebuilt as (a chimney with its cap, a post), in the hall's own frame,
        #     metres: x and z are the model's glTF x and z (z is towards the door), h the height above the base's top
        for bk in ov.get("blocks", []):
            zr_b = (zc - B) / k / fit["s"]
            colm = (gx2 >= bk["x"][0]) & (gx2 <= bk["x"][1]) & (gz2 >= bk["z"][0]) & (gz2 <= bk["z"][1]) & tile2d
            reg = colm[:, :, None] & ((zr_b >= bk["h"][0]) & (zr_b <= bk["h"][1]))[None, None, :]
            if bk.get("cut"):
                S2 &= ~reg                                   # `cut`: take away what the model has here (a cap that hangs out)
            else:
                S2 |= reg
            log("block", bk["x"], bk["z"], bk["h"], "columns", int(colm.sum()), "voxels now", int(S2.sum()))
        # 5a'. `rounds`: upright drums, cones and rings: {c: [gx, gz], r: [foot, top], inner: r, h: [foot, top], sides: n, cut: True}, in order
        def round_region(rd):
            zr_b = (zc - B) / k / fit["s"]
            dx_, dz_ = gx2 - rd["c"][0], gz2 - rd["c"][1]
            if rd.get("sides"):                              # flat sides, one of them facing the front
                dist = np.max([dx_ * math.sin(2 * math.pi * i / rd["sides"]) + dz_ * math.cos(2 * math.pi * i / rd["sides"]) for i in range(rd["sides"])], axis=0)
            else:
                dist = np.hypot(dx_, dz_)
            (r0_, r1_), (h0_, h1_) = rd["r"], rd["h"]
            rad = r0_ + (r1_ - r0_) * np.clip((zr_b - h0_) / (h1_ - h0_), 0, 1)
            return (dist[:, :, None] <= rad[None, None, :]) & (dist >= rd.get("inner", 0))[:, :, None] & tile2d[:, :, None] & ((zr_b >= h0_) & (zr_b <= h1_))[None, None, :]

        for rd in ov.get("rounds", []):
            reg = round_region(rd)
            S2 = (S2 & ~reg) if rd.get("cut") else (S2 | reg)
            log("round", rd.get("name", ""), "voxels", int(reg.sum()))
        # 5b. `solids` and `cuts` (scenery that no rule can read off a mesh): a convex polygon [(a, h), ...] in metres extruded along the other
        #     horizontal axis. "along": "z" takes (gx, h) over the range "z"; "x" takes (gz, h) over the range "x". h is above the base's top.
        #     (`cut`: True in `solids` empties in its turn; `discs` go on after the cuts.) A solid fills (a platform, the space under a canopy); a cut empties (a shallow pointed-arch recess); "cyl" is a disc {c: [a, h], r}.
        for sd in ov.get("solids", []) + ov.get("cuts", []) + ov.get("discs", []):
            hh_b = ((zc - B) / k / fit["s"])[None, None, :]
            if sd.get("round"):                              # an upright drum in its turn among the solids (print_plain.drum)
                reg = round_region(sd)
                S2 = (S2 & ~reg) if sd.get("cut") else (S2 | reg)
                continue
            across, rng_ax = (gx2, gz2) if sd.get("along", "z") == "z" else (gz2, gx2)
            lo_r, hi_r = sd["z"] if sd.get("along", "z") == "z" else sd["x"]
            if "facing" in sd:                               # a wall at a slant: "z" runs out along its normal (gx, gz), the polygon along the wall
                nx_, nz_ = sd["facing"]
                across, rng_ax = gx2 * nz_ - gz2 * nx_, gx2 * nx_ + gz2 * nz_
            colm = (rng_ax >= lo_r) & (rng_ax <= hi_r) & tile2d
            top_h = sd["cyl"]["c"][1] + sd["cyl"]["r"] if "cyl" in sd else max(p[1] for p in sd["poly"])
            low_h = sd["cyl"]["c"][1] - sd["cyl"]["r"] if "cyl" in sd else min(p[1] for p in sd["poly"])
            ix, iy = np.where(colm.any(1))[0], np.where(colm.any(0))[0]
            iz = np.where((hh_b[0, 0] >= low_h) & (hh_b[0, 0] <= top_h))[0]
            if not (len(ix) and len(iy) and len(iz)):
                continue
            part = (slice(ix[0], ix[-1] + 1), slice(iy[0], iy[-1] + 1), slice(iz[0], iz[-1] + 1))      # only the part of the grid it can touch
            a3, hp = across[part[0], part[1], None], hh_b[:, :, part[2]]
            if "cyl" in sd:
                cc, rr = sd["cyl"]["c"], sd["cyl"]["r"]
                inside = (a3 - cc[0]) ** 2 + (hp - cc[1]) ** 2 <= rr * rr
            else:
                pts = sd["poly"]
                if sum(p0[0] * p1[1] - p1[0] * p0[1] for p0, p1 in zip(pts, pts[1:] + pts[:1])) < 0:
                    pts = pts[::-1]
                inside = True
                for p0, p1 in zip(pts, pts[1:] + pts[:1]):
                    inside = inside & ((p1[0] - p0[0]) * (hp - p0[1]) - (p1[1] - p0[1]) * (a3 - p0[0]) >= 0)
            reg = colm[part[0], part[1], None] & inside
            if sd.get("cut") or sd in ov.get("cuts", []):
                S2[part] &= ~reg
            else:
                S2[part] |= reg
            log("solid/cut", sd.get("name", ""), "voxels", int(reg.sum()))
        S2 &= tile2d[:, :, None]

        # 5. per-building merges
        pod = ov.get("podium")
        if pod:
            hw, hd = fit["ww"] / 2 - pod["inset"], fit["wd"] / 2 - pod["inset"]
            foot = (np.abs(gx2) <= hw) & (np.abs(gz2) <= hd) & tile2d
            zr_m = (zc - B) / k / fit["s"]                  # model metres
            low = zr_m <= pod["h"]
            block = foot[:, :, None] & low[None, None, :]
            S3 = S2 | block
            nz = pod.get("niches")
            if nz:
                # the band: within `depth` of the walls of the footprint, never in the corners' end faces more than once
                dep = nz["depth"]
                dside = hw - np.abs(gx2); dend = hd - np.abs(gz2)       # distance to the long sides / the gable ends
                band = foot & (np.minimum(dside, dend) <= dep)
                side = band & (dside <= dend)                           # a long-side bay: its tangent is along gz
                vert = (zr_m >= nz["z0"]) & (zr_m <= nz["z1"])
                N0 = (block & ~S2) & band[:, :, None] & vert[None, None, :]
                # which voxel axis does the hall's gz (long side tangent) run along? its gradient tells
                def axis_of(arr):
                    return 0 if abs(arr[-1, 0] - arr[0, 0]) > abs(arr[0, -1] - arr[0, 0]) else 1
                ax_gz, ax_gx = axis_of(gz2), axis_of(gx2)
                spring = np.argmax(zr_m >= nz["spring"])
                carve = np.zeros(shape, dtype=bool)
                for region, ax in ((side, ax_gz), (band & ~side, ax_gx)):
                    N = N0 & region[:, :, None]
                    for z in range(spring + 1, shape[2]):
                        prev = N[:, :, z - 1]
                        e = prev.copy()
                        if z % SLOPE_EVERY == 0:
                            pass
                        elif ax == 0:
                            e[1:] &= prev[:-1]; e[0] = False; e[:-1] &= prev[1:]; e[-1] = False
                        else:
                            e[:, 1:] &= prev[:, :-1]; e[:, 0] = False; e[:, :-1] &= prev[:, 1:]; e[:, -1] = False
                        N[:, :, z] &= e
                    carve |= N
                S3 &= True
                S3 = S3 & ~carve
            S2 = S3
        # whatever the merge did, only what stands on the base and on the tile
        S2 &= tile2d[:, :, None]

        # 6. no face may lean out past 45 degrees over nothing: under every overhang, fill a 45-degree wedge (top down).
        #    A layer must lie within one voxel of the layer below, so the layer below gets the layer above shrunk by one
        #    voxel - but only where that is near something already holding it up (within WEDGE_MM): a span wider than
        #    that is not an overhang, it is a bridge, and is reported rather than filled (a niche's 45-degree ceiling stays).
        dmax = int(math.ceil(WEDGE_MM / v))
        for z in range(shape[2] - 1, gl, -1):
            below = S2[:, :, z - 1]
            near = below
            for _ in range(dmax - 1):
                near = dil4_2d(near)
            S2[:, :, z - 1] = below | ((S2[:, :, z] if z % SLOPE_EVERY == 0 else ero6_2d(S2[:, :, z])) & near)
        S2 &= tile2d[:, :, None]
        # a room the walls enclose (its door gap closed up above) is a sealed void: the print is solid, interiors never go in
        seed = np.zeros(shape, dtype=bool)
        seed[0] = seed[-1] = True; seed[:, 0] = seed[:, -1] = True; seed[:, :, -1] = True
        S2 |= ~grow_within(seed & ~S2, ~S2)
        # the ground layer: the body stands on the base and is sunk into it
        foot_layer = S2[:, :, gl:gl + 1].copy()
        S2[:, :, :gl] = foot_layer
        stand = grow_within(S2 & floor, S2)
        S2 = stand
        log("final solid", int(S2.sum()), "voxels", round(time.time() - t0, 1), "s")

        pruned = prune_islands(S2, gl)
        S2 = fix_ambiguous(S2)
        S2 &= tile2d[:, :, None]
        # what the printer will see, read off the solid itself
        body = S2[:, :, gl:]
        thin_res = body & ~opening(S2, rmin)[:, :, gl:]
        # the layers, bottom to top: every layer's pieces must stand on the layer below (nothing in mid-air)
        reach = S2[:, :, gl].copy(); islands = 0; island_vox = 0; island_at = []
        for z in range(gl + 1, shape[2]):
            lay = S2[:, :, z]
            r_ = lay & reach
            while True:
                n_ = dil4_2d(r_) & lay
                if (n_ == r_).all():
                    break
                r_ = n_
            miss = lay & ~r_
            if miss.any():
                island_vox += int(miss.sum()); islands += 1
                if len(island_at) < 4:
                    ii = np.argwhere(miss)[0]; island_at.append([round(float(xc[ii[0]]), 1), round(float(yc[ii[1]]), 1), round(float(zc[z]), 1)])
            reach = lay                                   # an island that did not stand is still in the solid and holds up what is on it
        vox_metrics = {
            "thinResidueMm3": round(float(thin_res.sum()) * v ** 3, 3), "thinResidueShare": round(float(thin_res.sum()) / max(1, body.sum()), 5),
            "midAirLayers": islands, "midAirMm3": round(island_vox * v ** 3, 3), "midAirAt": island_at,
            "bodyMm3": round(float(body.sum()) * v ** 3, 1), "prunedMm3": round(pruned * v ** 3, 4),
        }
        log("metrics", vox_metrics)
        # 7. mesh it
        fld = S2.astype(np.float32)
        # a blur puts the surface between voxels: 45-degree wedges come out as clean planes and edges lose their stair-steps
        ker = np.exp(-0.5 * (np.arange(-3, 4) / (BLUR_SIGMA if first else CRISP_SIGMA)) ** 2); ker /= ker.sum()
        for ax in range(3):
            c = np.pad(fld, [(3, 3) if i == ax else (0, 0) for i in range(3)], mode="edge")
            acc = np.zeros_like(fld)
            for j, wgt in enumerate(ker):
                acc += wgt * c[tuple(slice(j, j + fld.shape[ax]) if i == ax else slice(None) for i in range(3))]
            fld = acc
        f = 0.5 - fld
        # the blur moves the surface by a fraction of a voxel, which can make new pinch points: fix them on the signs themselves
        neg0 = f < 0
        neg1 = fix_ambiguous(neg0)
        f[neg1 & ~neg0] = -1e-3
        # (the bottom layer needs no help: the blur repeats it downwards, so the body's foot ends in a clean cut inside the base. Calling the WHOLE layer
        #  solid here, as this did until batch 15, left a sheet of no thickness across the model's bounding box, out past the tile.)
        f = np.pad(f, 1, constant_values=1.0)
        verts, quads = surface_nets(f)
        verts = (verts - 1 + 0.5) * v + lo                  # voxel coords -> mm (pad of 1, cell centres)
        log("surface", len(verts), "verts", len(quads), "quads", round(time.time() - t0, 1), "s")
        if a["save_cache"]:
            np.savez(a["save_cache"], verts=verts, quads=quads, metrics=json.dumps(vox_metrics))
    me = bpy.data.meshes.new("body")
    tri = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    me.from_pydata(verts.tolist(), [], tri.tolist())
    me.update()
    ob = bpy.data.objects.new("body", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bm = bmesh.new(); bm.from_mesh(me)
    # (no welding: the nets mesh is already closed and manifold, and welding two touching points would pinch it)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    # thin the triangles: collapse to the target (flat areas go first: they cost the least)
    n1 = len(ob.data.polygons)
    if n1 > a["target_tris"]:
        md = ob.modifiers.new("collapse", "DECIMATE"); md.decimate_type = "COLLAPSE"; md.ratio = a["target_tris"] / n1; md.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=md.name)
    log("body triangles", len(ob.data.polygons), round(time.time() - t0, 1), "s")
    if spec.get("keepWithin"):   # thinning pulls a long straight edge out by a hair: a piece of scenery on a square base is held to it
        x0, x1, y0, y1 = spec["keepWithin"]
        for w in ob.data.vertices:
            w.co.x, w.co.y = min(max(w.co.x, x0), x1), min(max(w.co.y, y0), y1)

    bmc = bmesh.new(); bmc.from_mesh(ob.data)
    bad_edges = sum(1 for e in bmc.edges if not e.is_manifold); bmc.free()
    if bad_edges:
        raise SystemExit("PRINT_FAILED: the body is not a closed manifold (%d bad edges); try --voxel 0.12 or change OVERRIDES" % bad_edges)

    # union with the base. The base STL is several closed solids that overlap or touch (the hexes, the foot, the cut name's
    # standing bits); each is a clean solid, so they are joined one at a time with the exact boolean.
    # the STL is read by hand: its hulls are listed in the spec (triangles per hull), each welded within itself only,
    # so two hulls that touch stay two clean closed solids
    raw = np.fromfile(base_stl, dtype=np.uint8)[84:].reshape(-1, 50)
    tv = raw[:, 12:48].copy().view("<f4").reshape(-1, 3, 3).astype(np.float64)
    parts, at = [], 0
    for n in spec["baseHulls"]:
        t = tv[at:at + n]; at += n
        pts = t.reshape(-1, 3)
        uniq, inv = np.unique(np.round(pts, 5), axis=0, return_inverse=True)
        me2 = bpy.data.meshes.new("hull")
        me2.from_pydata(uniq.tolist(), [], inv.reshape(-1, 3).tolist()); me2.update()
        o2 = bpy.data.objects.new("hull", me2); bpy.context.scene.collection.objects.link(o2)
        parts.append(o2)
    log("base is", len(parts), "closed solids")
    # the base's own solids are joined first (small, so quick), then the body once
    def union(acc, part):
        bpy.ops.object.select_all(action="DESELECT"); acc.select_set(True); bpy.context.view_layer.objects.active = acc
        bo = acc.modifiers.new("u", "BOOLEAN"); bo.operation = "UNION"; bo.object = part; bo.solver = a["solver"]
        bpy.ops.object.modifier_apply(modifier=bo.name)
        bpy.data.objects.remove(part, do_unlink=True)
    for part in parts[1:]:
        union(parts[0], part)
    acc = ob
    union(acc, parts[0])
    out = acc
    out.name = a["id"]
    bpy.context.view_layer.update()
    log("unioned", round(time.time() - t0, 1), "s")

    if spec["hero"] not in FIRST_RULES and not a["scenery"]:
        # slivers the boolean left where the body's foot meets the base: closed up here, properly, not by rounding in the file
        # (where that itself pinches an edge, as under the manor's cut name, a finer reach is tried)
        for reach in (5e-4, 1e-4, 1e-5, 0):
            bm = bmesh.new(); bm.from_mesh(out.data)
            if reach:
                bmesh.ops.dissolve_degenerate(bm, dist=reach, edges=bm.edges)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            if not reach or all(e.is_manifold for e in bm.edges):
                break
            bm.free()
        bm.to_mesh(out.data); bm.free(); out.data.update()
    # 8. checks
    report = check_solid(out, spec, v)
    report["voxelMm"] = v
    report.update(vox_metrics)
    report["seconds"] = round(time.time() - t0, 1)
    path = a["out"] or os.path.join(ROOT, "docs/models/buildings/blender", a["id"] + ".stl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT"); out.select_set(True); bpy.context.view_layer.objects.active = out
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, ascii_format=False, apply_modifiers=True, global_scale=1.0, forward_axis="Y", up_axis="Z")
    tidy_stl(path)
    stamp_header(path)
    report.update(check_file(path, tv, spec["baseHulls"]))
    report["file"] = os.path.relpath(path, ROOT).replace("\\", "/")
    report["bytes"] = os.path.getsize(path)
    report["triangles"] = (report["bytes"] - 84) // 50
    report["ok"] = bool(report["watertight"] and report["pieces"] == 1 and report["offTilePoints"] == 0 and report["pastBaseTriangles"] == 0 and report["fileBadEdges"] == 0
                        and report["sheetMm2"] == 0 and report["midAirLayers"] == 0 and report["minZ"] <= 0.001)
    print("PRINT_REPORT " + json.dumps(report))
    if not report["ok"] and (report["fileBadEdges"] or not report["watertight"]) and a.get("tries", 0) < 5 and not a["cache_kept"]:
        # a sliver left where the triangles were thinned: thin them a little differently, from the same surface
        log("bad edges: once more, with fewer triangles")
        keep = os.path.join(tempfile.mkdtemp(prefix="print-"), "surface.npz")
        np.savez(keep, verts=verts, quads=quads, metrics=json.dumps(vox_metrics))
        return main({**a, "cache": keep, "tries": a.get("tries", 0) + 1, "target_tris": a["target_tris"] - 1700})
    if a["report"]:
        json.dump(report, open(a["report"], "w"), indent=1)
    if not report["ok"]:
        raise SystemExit("PRINT_FAILED: see PRINT_REPORT")


STL_MARK = b"game1 building - tools/blender/print_solid.py"   # build-models.mjs reads this to KEEP an STL made from a Blender model


def stamp_header(path):
    """Put the mark in the 80-byte binary-STL header (the exporter leaves it blank). tools/build-models.mjs keeps any STL that carries it."""
    with open(path, "r+b") as f:
        f.seek(0)
        f.write(STL_MARK.ljust(80, b"\x00"))


def read_stl(path):
    """The triangles of a binary STL, (n, 3, 3), in mm."""
    raw = np.fromfile(path, dtype=np.uint8)[84:].reshape(-1, 50)
    return raw[:, 12:48].copy().view("<f4").reshape(-1, 3, 3).astype(np.float64)


def tidy_stl(path):
    """Corners on a ten-thousandth of a millimetre, and the triangles that closes up left out: a slicer that welds corners finds nothing to mend."""
    T = np.round(read_stl(path), 4).astype("<f4")
    same = lambda i, j: (T[:, i] == T[:, j]).all(1)
    T = T[~(same(0, 1) | same(1, 2) | same(0, 2))]
    n = np.cross((T[:, 1] - T[:, 0]).astype(np.float64), (T[:, 2] - T[:, 0]).astype(np.float64))
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]
    rec = np.zeros(len(T), dtype=np.dtype([("n", "<f4", 3), ("t", "<f4", (3, 3)), ("a", "<u2")]))
    rec["n"], rec["t"] = n, T
    with open(path, "wb") as f:
        f.write(b"\x00" * 80 + np.uint32(len(T)).tobytes() + rec.tobytes())


def check_file(path, base_tris, hulls):
    """The written file itself, against the base it stands on, at every height: `check_solid` only looks above the base's top, so a sheet lying
    just under it went out past the tile unseen (batch 15).
      pastBaseTriangles  triangles that reach more than OVER_TOL_MM outside the base (its sloped sides below its top, its top's outline above)
      sheetMm2           area of faces, away from the base's own, that have a face looking the other way at the same height: a sheet of no thickness
      fileBadEdges       edges not shared by exactly two triangles, once the corners are welded as a slicer welds them"""
    T = read_stl(path)
    P = T.reshape(-1, 3)
    over = np.full(len(P), 1e9); at = 0
    for n in hulls:
        t = base_tris[at:at + n]; at += n
        if n > 500:                                          # a base with letters cut under it (scenery): the solid round it, not each letter's walls
            bm = bmesh.new()
            for p in np.unique(np.round(t.reshape(-1, 3), 3), axis=0):
                bm.verts.new(p)
            for f in [f for f in bmesh.ops.convex_hull(bm, input=bm.verts)["geom_interior"] if isinstance(f, bmesh.types.BMVert)]:
                bm.verts.remove(f)
            bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            t = np.array([[list(v.co) for v in f.verts] for f in bm.faces]); bm.free()
        q = t.reshape(-1, 3)
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ln = np.linalg.norm(nrm, axis=1)
        nrm = nrm[ln > 1e-9] / ln[ln > 1e-9, None]; d = (nrm * t[ln > 1e-9][:, 0]).sum(1)
        if n > 500:
            d = (q @ nrm.T).max(0)                               # slivers point anywhere: push every plane out till the base is behind it
        Q = P.copy(); Q[:, 2] = np.clip(Q[:, 2], q[:, 2].min(), q[:, 2].max())     # above the base: straight up from its top
        over = np.minimum(over, np.max(Q @ nrm.T - d, axis=1))
    past = over.reshape(-1, 3).max(1)
    # a flat face up and a flat face down within SHEET_MM of each other, over the same spot (a 0.25 mm grid of columns)
    nz = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(nz, axis=1) / 2
    flat = np.abs(nz[:, 2]) > 1.98 * np.maximum(area, 1e-12) * 0.98
    zc = T[:, :, 2].mean(1); flat &= (zc > 0.05) & (np.ptp(T[:, :, 2], axis=1) < 0.05)
    lo = P[:, :2].min(0); cells = {}
    for i in np.where(flat)[0]:
        a_, b_, c_ = T[i, 0, :2], T[i, 1, :2], T[i, 2, :2]
        g0 = np.floor((T[i, :, :2].min(0) - lo) / SHEET_GRID).astype(int); g1 = np.ceil((T[i, :, :2].max(0) - lo) / SHEET_GRID).astype(int)
        gx, gy = np.meshgrid((np.arange(g0[0], g1[0] + 1) + 0.5) * SHEET_GRID + lo[0], (np.arange(g0[1], g1[1] + 1) + 0.5) * SHEET_GRID + lo[1], indexing="ij")
        w = [(q1[0] - q0[0]) * (gy - q0[1]) - (q1[1] - q0[1]) * (gx - q0[0]) for q0, q1 in ((a_, b_), (b_, c_), (c_, a_))]
        s = 1 if nz[i, 2] > 0 else -1
        for u, v_ in zip(*np.where((w[0] * s >= 0) & (w[1] * s >= 0) & (w[2] * s >= 0))):
            cells.setdefault((g0[0] + u, g0[1] + v_), []).append((zc[i], s))
    sheet = 0
    for col in cells.values():
        col.sort()
        ups = [z for z, s in col if s > 0]; dns = [z for z, s in col if s < 0]
        if any(abs(z - y) < SHEET_MM for z in ups for y in dns):
            sheet += 1
    # welded to a ten-thousandth of a millimetre, triangles that close up dropped
    _, ix = np.unique(np.round(P, 4), axis=0, return_inverse=True); ix = ix.reshape(-1, 3)
    ix = ix[(ix[:, 0] != ix[:, 1]) & (ix[:, 1] != ix[:, 2]) & (ix[:, 0] != ix[:, 2])]
    _, cnt = np.unique(np.sort(np.concatenate([ix[:, [0, 1]], ix[:, [1, 2]], ix[:, [2, 0]]]), axis=1), axis=0, return_counts=True)
    return {"pastBaseTriangles": int((past > OVER_TOL_MM).sum()), "pastBaseMaxMm": round(float(max(0.0, past.max())), 3),
            "sheetMm2": round(sheet * SHEET_GRID ** 2, 2), "fileBadEdges": int((cnt != 2).sum())}


def prune_islands(S, gl):
    """Layer by layer, bottom to top: delete any piece of a layer that does not stand on the layer below (nothing in mid-air).
    What stood on a deleted piece goes with it. Returns the voxels removed."""
    reach = S[:, :, gl].copy(); gone = 0
    for z in range(gl + 1, S.shape[2]):
        lay = S[:, :, z]
        r_ = lay & reach
        while True:
            n_ = dil4_2d(r_) & lay
            if (n_ == r_).all():
                break
            r_ = n_
        miss = lay & ~r_
        if miss.any():
            gone += int(miss.sum()); lay &= r_
        reach = lay
    return gone


def dil4_2d(a):
    o = a.copy()
    o[1:] |= a[:-1]; o[:-1] |= a[1:]
    o[:, 1:] |= a[:, :-1]; o[:, :-1] |= a[:, 1:]
    return o


def ero6_2d(a):
    o = a.copy()
    o[1:] &= a[:-1]; o[0] = False
    o[:-1] &= a[1:]; o[-1] = False
    o[:, 1:] &= a[:, :-1]; o[:, 0] = False
    o[:, :-1] &= a[:, 1:]; o[:, -1] = False
    return o


def check_solid(ob, spec, v):
    """Is it one watertight solid, with nothing in mid-air, nothing leaning past 45 degrees, nothing thinner than the printer makes?"""
    k = spec["mmPerM"]; B = spec["baseMm"]
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    if nonman:
        log("bad edges at", [[round(x, 2) for x in (e.verts[0].co + e.verts[1].co) / 2] for e in bm.edges if not e.is_manifold][:8])
    vol = bm.calc_volume(signed=True)
    # loose pieces
    bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for vt in bm.verts:
        if vt.index in seen:
            continue
        st = [vt]; seen.add(vt.index); n = 0
        while st:
            q = st.pop(); n += 1
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen:
                    seen.add(w.index); st.append(w)
        comps.append(n)
    # overhang: faces that face down more than 45 degrees from upright, above the bed, outside the base's own chamfer
    area_all = 0.0; area_bad = 0.0; worst = 0.0; spots = {}
    lim = -math.cos(math.radians(SLICE_ANGLE)) - 0.04   # a little noise allowed (about 2.5 degrees)
    for f in bm.faces:
        n = f.normal; ar = f.calc_area()
        zmin = min(vt.co.z for vt in f.verts)
        if zmin < 0.01:
            continue                                     # on the bed
        area_all += ar
        if n.z < lim:
            ctr = f.calc_center_median()
            if ctr.z <= B + 0.001:                       # the base's underside is the bed
                continue
            area_bad += ar
            worst = min(worst, n.z)
            key = tuple(int(c // 2) * 2 for c in ctr)
            spots[key] = spots.get(key, 0.0) + ar
    co = np.array([vt.co[:] for vt in bm.verts])
    ext = co.max(0) - co.min(0)
    # on the tile: every point above the base stands inside the top of one of its hexagons (stage metres, half-planes)
    up = co[co[:, 2] > B + 0.01]
    sx, sz = up[:, 0] / k, -up[:, 1] / k
    inside_any = np.zeros(len(up), dtype=bool)
    for lines in spec["tops"]:
        ok = np.ones(len(up), dtype=bool)
        for l in lines:
            ok &= l["n"][0] * sx + l["n"][1] * sz <= l["d"] + 0.02 / k
        inside_any |= ok
    # how far past the top of the base does anything stand? (the surface is smoothed, so a hair - far less than the chamfer under it)
    over = np.full(len(up), 1e9)
    for lines in spec["tops"]:
        ex = np.max([l["n"][0] * sx + l["n"][1] * sz - l["d"] for l in lines], axis=0) * k
        over = np.minimum(over, ex)
    max_over = float(max(0.0, over.max())) if len(up) else 0.0
    off_tile = int((over > OVER_TOL_MM).sum())
    rep = {
        "watertight": nonman == 0 and boundary == 0,
        "nonManifoldEdges": nonman, "openEdges": boundary,
        "pieces": len(comps), "volumeMm3": round(vol, 1),
        "overhangAreaMm2": round(area_bad, 2), "overhangShare": round(area_bad / max(area_all, 1e-9), 5),
        "worstLeanDeg": round(90 - math.degrees(math.acos(min(1, -worst))) if worst < 0 else 0, 1),
        "overhangSpots": [[list(k), round(v, 2)] for k, v in sorted(spots.items(), key=lambda kv: -kv[1])[:8]],
        "sizeMm": [round(float(x), 2) for x in ext], "heightMm": round(float(co[:, 2].max()), 2),
        "minZ": round(float(co[:, 2].min()), 3), "offTilePoints": off_tile, "maxOverTopMm": round(max_over, 3),
        "triangles": len(bm.faces), "ownMmPerM": k,
    }
    bm.free()
    return rep


if __name__ == "__main__":
    main()
