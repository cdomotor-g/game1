"""Plain shapes for the printed buildings: what `print_solid.py` leaves out of a building's Blender model, and what it draws there instead.

At the print's size (1 m = about 2.1 mm) tufts of thatch, tools, barrows, straw and iron come out as lumps, and an open shell
as a hole. Each entry of PLAIN is keyed by the hero model's file id and has the fields of OVERRIDES in print_solid.py:
    shift    [across, to the front]: the building moved on its tile, so its eaves are not cut where two hexes meet
    squeeze  [across, deep]: the model narrowed, for the same reason
    small    islands of the mesh smaller than this (metres, longest side) are left out
    leave    boxes: a triangle wholly inside one is left out
    solids   drawn in order, `cut` empties. gx is across the model, gz towards the front door, h the height above the base's top; metres
The helpers below only build those lists.
"""
import math


def box(x0, x1, z0, z1, h0, h1, cut=False):
    return {"name": "box", "along": "z", "z": [z0, z1], "poly": [(x0, h0), (x1, h0), (x1, h1), (x0, h1)], "cut": cut}


def out(x0, x1, z0, z1, h0=0.0, h1=99.0):
    """For `leave`."""
    return {"x": [x0, x1], "z": [z0, z1], "h": [h0 - 0.5 if h0 == 0 else h0, h1]}


def prism(axis, rng, poly, cut=False):
    """A convex outline [(a, h), ...] drawn out along `axis` ("z": a is gx; "x": a is gz)."""
    return {"name": "prism", "along": axis, axis: list(rng), "poly": poly, "cut": cut}


def bar(axis, rng, a, h, r, cut=False):
    """A round bar lying along `axis`."""
    return {"name": "bar", "along": axis, axis: list(rng), "cyl": {"c": [a, h], "r": r}, "cut": cut}


def drum(x, z, r0, r1, h0, h1, cut=False, sides=None, inner=0):
    d = {"name": "drum", "round": True, "c": [x, z], "r": [r0, r1], "h": [h0, h1], "cut": cut, "inner": inner}
    if sides:
        d["sides"] = sides
    return d


def dome(x, z, r, h0, h1, n=4):
    """A round top, as n slices of cone."""
    at = [(r * math.cos(math.pi / 2 * i / (n + 0.35)), h0 + (h1 - h0) * math.sin(math.pi / 2 * i / (n + 0.35))) for i in range(n + 1)]
    return [drum(x, z, at[i][0], at[i + 1][0], at[i][1], at[i + 1][1]) for i in range(n)]


def roof(axis, top, half, eave, rng, n=4, thick=0.16, ridge=0.0, deep=0.4, clear=0.6, one=None):
    """A gable roof as n plain courses a side, its ridge along `axis` at top = (a, h), its eaves at height `eave`, `half` out from the ridge.
    First everything the model has above the roof's line is cleared, `clear` past its ends (None: nothing is). one = -1 or 1: that side only."""
    a, h = top
    pitch = (h - eave) / half
    o = []
    for s in ((-1, 1) if one is None else (one,)):
        at = lambda u, up=0.0: (a + s * u, h - u * pitch + up)
        if clear is not None:
            o.append(prism(axis, (rng[0] - clear, rng[1] + clear), [at(0), at(half + 0.8), (a + s * (half + 0.8), h + 2.5), (a, h + 2.5)], cut=True))
        for i in range(n):
            u0, u1 = half * i / n, half * (i + 1) / n
            o.append(prism(axis, rng, [at(u0, -deep), at(u0), at(u1, thick), at(u1, -deep)]))
    if ridge:
        o.append(bar(axis, rng, a, h, ridge))
    return o


def hip(x, z, r, eave, peak, n=5, thick=0.14):
    """A square pyramid roof as n plain courses."""
    o = []
    for i in range(n):
        q0, q1 = r * (1 - i / n), r * (1 - (i + 1) / n)
        h0, h1 = eave + (peak - eave) * i / n, eave + (peak - eave) * (i + 1) / n
        o.append(drum(x, z, q0 + thick * 0.8, q1 + thick * 0.35, h0, h1, sides=4))
    return o


def walls(axis, half, rng, eave, peak, at=0.0, foot=-0.3):
    """The inside of a gabled house as one solid block."""
    return prism(axis, rng, [(at - half, foot), (at + half, foot), (at + half, eave), (at, peak), (at - half, eave)])


ALL = [out(-30, 30, -30, 30)]                                 # leave the whole model out: every shape of the print is drawn


def gable(axis, half, rng, eave, peak, over=0.4, end=0.3, n=4, thick=0.17, ridge=0.2, at=0.0, foot=-0.3):
    """A plain gabled house: solid walls `half` either side of `at`, and the roof on them, `over` past the walls and `end` past the gables."""
    pitch = (peak - eave) / half
    return ([walls(axis, half, rng, eave - 0.05, peak - 0.05, at, foot)]
            + roof(axis, (at, peak), half + over, eave - over * pitch, (rng[0] - end, rng[1] + end), n=n, thick=thick, ridge=ridge, clear=None))


def plan(axis, a0, a1, r0, r1, h0, h1, cut=False):
    """A block given by its ends across and along `axis`."""
    return prism(axis, (r0, r1), [(a0, h0), (a1, h0), (a1, h1), (a0, h1)], cut)


def step(at, z, w=1.4, d=0.65):
    return box(at - w / 2, at + w / 2, z - 0.05, z + d, -0.3, 0.14)


def leg(axis, rng, a0, h0, a1, h1, w=0.36):
    """A leaning post, from (a0, h0) up to (a1, h1)."""
    return prism(axis, rng, [(a0 - w / 2, h0), (a0 + w / 2, h0), (a1 + w / 2, h1), (a1 - w / 2, h1)])


def opening(face, at, wall, w, h0, h1, frame=0.2, out_=0.16, deep=0.24, leaf=False, point=0.0):
    """A door or window: a raised frame with a shallow recess. face: "+z", "-z", "+x", "-x"; `at` is its middle along the wall, `wall` where
    the wall's face is. leaf: a line down the middle (two leaves). point: how far its head rises to a point."""
    ax, s = face[1], 1 if face[0] == "+" else -1
    rg = lambda p, q: sorted((s * p, s * q))
    W = wall                                               # rg turns it to the right side
    def shape(m, base):
        p = [(at - w / 2 - m, base), (at + w / 2 + m, base), (at + w / 2 + m, h1 + m * (0.5 if point else 1))]
        if point:
            p.append((at, h1 + m * 1.2 + point))
        return p + [(at - w / 2 - m, h1 + m * (0.5 if point else 1))]
    b = -0.3 if h0 <= 0.3 else h0 - frame
    o = [prism(ax, rg(W - 0.2, W + out_), shape(frame, b)), prism(ax, rg(W - deep, W + out_ + 0.6), shape(0, h0), cut=True)]
    if leaf:
        o.append(prism(ax, rg(W - deep - 0.05, W - deep + 0.14), [(at - 0.12, h0), (at + 0.12, h0), (at + 0.12, h1 - 0.1), (at - 0.12, h1 - 0.1)]))
    return o


def windows(face, wall, at, h0s, w=0.8, h=1.2, frame=0.18, **k):
    """The same window at every place of `at`, on every floor of `h0s`."""
    return [p for a in at for h0 in h0s for p in opening(face, a, wall, w, h0, h0 + h, frame=frame, **k)]


def pots(x, z, n, h, along="z", d=0.62):
    """Chimney pots, fat enough to print."""
    return [drum(x + (d * (i - (n - 1) / 2) if along == "x" else 0), z + (d * (i - (n - 1) / 2) if along == "z" else 0), 0.24, 0.2, h - 0.1, h + 0.45) for i in range(n)]


def posts(half, ends, at, h, w=0.17, out_=0.15):
    """The upright timbers of a framed house whose ridge runs along z: at each gz of `at` on both long walls, and at its four corners."""
    return ([box(sx * half - out_, sx * half + out_, z - w, z + w, 0, h) for sx in (-1, 1) for z in at]
            + [box(sx * (half - 0.03) - 0.18, sx * (half - 0.03) + 0.18, z - 0.18, z + 0.18, 0, h) for sx in (-1, 1) for z in ends])


def stack(x, z, w, d, h0, h1, cap=0.12):
    """A chimney: a square stack with a lip."""
    return [box(x - w / 2, x + w / 2, z - d / 2, z + d / 2, h0, h1),
            box(x - w / 2 - cap, x + w / 2 + cap, z - d / 2 - cap, z + d / 2 + cap, h1 - 0.3, h1)] if cap else [box(x - w / 2, x + w / 2, z - d / 2, z + d / 2, h0, h1)]


def wheel(rng, z, h, r, spokes=8, side=1, deep=0.4):
    """A water wheel against a wall on the +x (side 1) or -x side: a solid disc with the gaps between its spokes sunk into its outer face."""
    o, face = [bar("x", rng, z, h, r)], rng[1] if side > 0 else rng[0]
    cut = (face - deep, face + 0.6) if side > 0 else (face - 0.6, face + deep)
    for i in range(spokes):
        a0, a1 = (2 * math.pi * (i + k) / spokes for k in (0, 1))
        m, g = (a0 + a1) / 2, 0.17
        at = lambda q, a, s: (z + q * math.cos(a) - s * g * math.sin(a), h + q * math.sin(a) + s * g * math.cos(a))
        R = r * 0.8
        o.append(prism("x", cut, [at(r * 0.34, a0, 1), at(R, a0, 1), (z + R * math.cos(m), h + R * math.sin(m)), at(R, a1, -1), at(r * 0.34, a1, -1)], cut=True))
    return o + [bar("x", (rng[0], face + 0.15) if side > 0 else (face - 0.15, rng[1]), z, h, r * 0.2)]


def lattice(x, z, r0, r1, h0, h1, n, deep=0.4, w=0.3):
    """A braced timber tower: a solid tapering core with the gaps between its crossed braces sunk into all four faces."""
    o, at = [drum(x, z, r0, r1, h0, h1, sides=4)], lambda h: r0 + (r1 - r0) * (h - h0) / (h1 - h0)
    hs, q = [h0], (r1 / r0) ** (1 / n)
    for i in range(n):
        hs.append(hs[-1] + (h1 - h0) * q ** i * (1 - q) / (1 - q ** n))
    for a, b in zip(hs, hs[1:]):
        ra, rb, m, d = at(a), at(b), (a + b) / 2, min(deep, at(b) * 0.55)
        rm = at(m)
        g = w * 0.75
        for ax, c in (("z", x), ("x", z)):
            o_ = z if ax == "z" else x
            tri = [[(c - (ra - w * 1.3 - g), a + w / 2), (c + (ra - w * 1.3 - g), a + w / 2), (c, m - g)], [(c - (rb - w * 1.3 - g), b - w / 2), (c + (rb - w * 1.3 - g), b - w / 2), (c, m + g)]]
            tri += [[(c + s * (rm - w), m + (m - a) * 0.62 - g / 2), (c + s * (rm - w), m - (m - a) * 0.62 + g / 2), (c + s * g, m)] for s in (-1, 1)]
            for t in tri:
                if max(p[0] for p in t) - min(p[0] for p in t) < 0.3 or max(p[1] for p in t) - min(p[1] for p in t) < 0.25:
                    continue
                if t[0][0] > t[1][0] and t[0][1] == t[1][1]:
                    continue
                o += [prism(ax, (o_ + rm - d, o_ + ra + 1), t, cut=True), prism(ax, (o_ - ra - 1, o_ - rm + d), t, cut=True)]
    return o


def hip_long(xr, zr, ridge, eave, peak, n=5, thick=0.16):
    """A hipped roof over a long house, its ridge along x from -ridge to ridge, its eaves at xr and zr. It cuts as it goes: put it first."""
    o = roof("x", (0, peak), zr, eave, (-xr, xr), n=n, thick=thick, clear=None)
    o.append(prism("x", (-xr, xr), [(-zr + 0.35, eave), (zr - 0.35, eave), (zr - 0.35, eave + 0.1), (0, peak), (-zr + 0.35, eave + 0.1)]))
    p, w = (peak - eave) / (xr - ridge), (xr - ridge) / n
    for s in (-1, 1):
        for i in range(n):
            u0, u1 = w * i, w * (i + 1) + (0.5 if i == n - 1 else 0)
            o.append(prism("z", (-zr - 0.6, zr + 0.6), [(s * (ridge + u0), peak - u0 * p), (s * (ridge + u1), peak - w * (i + 1) * p + thick), (s * (ridge + u1), peak + 2), (s * (ridge + u0), peak + 2)], cut=True))
    return o


def slot(face, at, wall, w, h0, h1, point=0.0, deep=0.5):
    """A window as a plain pointed hollow, with no frame: for a building so big that a frame would be thinner than the printer makes."""
    return opening(face, at, wall, w, h0, h1, frame=0.0, out_=0.0, deep=deep, point=point)[1]


def spoke(c, deg, w, poly, cut=False):
    """A fin standing out from the middle `c` = (gx, gz) of a round end, `deg` round from straight back: poly is [(out from the middle, h), ...]."""
    t = math.radians(deg)
    n, d = (math.cos(t), math.sin(t)), (math.sin(t), -math.cos(t))
    a0, r0 = c[0] * d[0] + c[1] * d[1], c[0] * n[0] + c[1] * n[1]
    return {"name": "spoke", "facing": list(n), "z": [r0 - w / 2, r0 + w / 2], "poly": [(a0 + p, h) for p, h in poly], "cut": cut}


def spire(x, z, r, h0, h1, tip=0.3, sides=8):
    return drum(x, z, r, tip, h0, h1, sides=sides)


def pinnacle(x, z, r, h0, h1, h2):
    """A square shaft from h0 to h1 with a pointed cap to h2."""
    return [box(x - r, x + r, z - r, z + r, h0, h1), drum(x, z, r * 1.15, 0.2, h1, h2, sides=4)]


def logs(axis, rng, a, r, rows):
    """A pile of logs: rows of so many, the lowest first."""
    o = []
    for j, n in enumerate(rows):
        for i in range(n):
            o.append(bar(axis, rng, a + (i - (n - 1) / 2) * 1.85 * r, r * 0.9 + j * 1.6 * r, r))
    return o


# the University and the Library: 1 m of them is about 1 mm of print, so windows are hollows with no frame
BOTH = (-1, 1)


def clock(face, at, wall, h, r=1.15):
    """A raised ring round a sunk face, with a fat pin in the middle: hands would be thinner than the printer makes."""
    ax, s = face[1], 1 if face[0] == "+" else -1
    rg = lambda p, q: sorted((s * p, s * q))                                                 # noqa: E731
    return [bar(ax, rg(wall - 0.2, wall + 0.3), at, h, r), bar(ax, rg(wall - 0.3, wall + 1), at, h, r - 0.38, cut=True), bar(ax, rg(wall - 0.4, wall + 0.1), at, h, 0.3)]


def rose(face, at, wall, h, r=0.6):
    s = 1 if face[0] == "+" else -1
    return bar(face[1], sorted((s * (wall - 0.5), s * (wall + 1))), at, h, r, cut=True)


def university():
    o = gable("x", 3.0, (-7.5, 7.5), 6.2, 10.0, over=0.35, end=0.25, n=5, at=-5.5, thick=0.22, ridge=0.28)                  # the great hall
    for s in BOTH:
        o += gable("z", 2.25, (-3.0, 6.5), 4.1, 7.0, over=0.35, end=0.25, at=s * 5.25, thick=0.22, ridge=0.28)              # a wing each side
    o += [box(-3.1, 3.1, -2.6, 3.1, -0.3, 0.2)]                                                                            # the court's floor
    for s in BOTH:
        o += [box(*sorted((s * 1.9, s * 3.1)), 5.25, 6.05, -0.3, 3.45)]                                                     # the screens from the tower to the wings
        o += [box(*sorted((s * 7.3, s * 8.0)), z - 0.32, z + 0.32, -0.3, 3.2) for z in (-1.85, 0.72, 3.27, 5.85)]           # buttresses
        o += [slot("+z", s * 5.25, 6.5, 1.6, 1.3, 3.2, 0.9), rose("+z", s * 5.25, 6.5, 5.6, 0.45)]
        f, g = ("+x", "-x") if s > 0 else ("-x", "+x")
        o += [slot(f, z, 7.5, 1.05, 1.3, 2.7, 0.0 if s > 0 else 0.6, deep=0.45) for z in (-0.57, 2.0, 4.55)]
        if s > 0:                                                                                                          # the dark room's shutters: a leaf each side of the gap
            o += [box(7.0, 7.32, z - 0.18, z + 0.18, 1.2, 2.8) for z in (-0.57, 2.0, 4.55)]
        o += [slot(g, -1.0, -3.0, 1.0, 0.2, 1.9, 0.5), slot(g, 1.7, -3.0, 0.9, 1.4, 2.7, 0.5)]                               # onto the court
        o += [slot(f, -5.5, 7.5, 2.0, 1.7, 4.7, 1.2, deep=0.6), rose(f, -5.5, 7.5, 7.7, 0.62)]                               # the great hall's ends
        o += [slot("+z", s * 1.95, -2.5, 0.95, 1.9, 4.1, 0.6)]
        o += [box(s * 3.8 - 0.45, s * 3.8 + 0.45, -5.95, -5.05, 9.2, 10.9), drum(s * 3.8, -5.5, 0.72, 0.18, 10.85, 11.9, sides=4)]     # the vents on its ridge
        o += [box(s * 7.45 - 0.35, s * 7.45 + 0.35, z - 0.35, z + 0.35, -0.3, 5.9) for z in (-8.45, -2.75)]
    o += [slot("-z", x, 8.5, 1.25, 1.7, 4.3, 0.8, deep=0.55) for x in (-6, -3, 0, 3, 6)] + [box(x - 0.34, x + 0.34, -9.1, -8.3, -0.3, 5.2) for x in (-4.5, -1.5, 1.5, 4.5)]
    o += opening("+z", 0, -2.5, 1.6, 0.2, 2.3, frame=0.3, out_=0.2, point=0.7)
    # the clock tower
    o += [box(-2, 2, 3, 7, -0.3, 10.3), box(-2.16, 2.16, 2.84, 7.16, -0.3, 0.55)] + [box(-2.18, 2.18, 2.82, 7.18, h, h + 0.42) for h in (4.65, 7.55)] + [box(-2.3, 2.3, 2.7, 7.3, 9.9, 10.3)]
    o += [box(sx * 1.85 - 0.3, sx * 1.85 + 0.3, 5 + sz * 1.85 - 0.3, 5 + sz * 1.85 + 0.3, 0, 10.2) for sx in BOTH for sz in BOTH]
    for f, at, w in (("+z", 0, 7), ("-z", 0, -3), ("+x", 5, 2), ("-x", 5, 2)):
        o += clock(f, at, w, 6.3) + [slot(f, at + e * 0.72, w, 0.75, 8.35, 9.1, 0.45, deep=0.5) for e in BOTH]
    o += [spire(0, 5, 2.5, 10.25, 14.9, tip=0.4, sides=4), drum(0, 5, 0.36, 0.3, 14.6, 15.6), drum(0, 5, 0.3, 0.62, 15.3, 15.75), drum(0, 5, 0.62, 0.25, 15.75, 16.3)]
    o += opening("+z", 0, 7.0, 2.0, 0.15, 2.6, frame=0.36, out_=0.3, deep=0.5, leaf=True, point=0.8) + [box(-1.5, 1.5, 6.9, 7.75, -0.3, 0.2)]
    return o


def library():
    o = []
    for s in BOTH:
        o += gable("x", 2.6, sorted((s * 4.0, s * 9.4)), 3.0, 4.55, over=0.34, end=0.2, n=3, thick=0.2, ridge=0.26)           # the wings
        o += [box(s * 9.35 - 0.3, s * 9.35 + 0.3, e * 2.5 - 0.3, e * 2.5 + 0.3, -0.3, 2.9) for e in BOTH]
        o += [slot(f, s * x, 2.6, 0.95, 1.05, 2.0, 0.5) for f in ("+z", "-z") for x in (6.45, 8.2) if s < 0 or f == "+z"]
    o += gable("z", 2.5, (-8.6, -4.0), 3.0, 4.55, over=0.34, end=0.2, n=3, thick=0.2, ridge=0.26)                             # the story corner
    o += [slot(f, -6.85, 2.5, 1.2, 1.05, 2.1, 0.55) for f in ("+x", "-x")]
    o += [box(-0.95, 0.95, -9.12, -8.4, -0.3, 3.3), prism("z", (-9.12, -8.4), [(-0.95, 3.25), (0.95, 3.25), (0.58, 4.0), (-0.58, 4.0)]),
          box(-0.58, 0.58, -9.12, -8.4, 3.9, 6.6), box(-0.72, 0.72, -9.26, -8.26, 6.3, 6.68)] + pots(0, -8.76, 2, 6.68, "x", 0.68)
    o += gable("z", 1.9, (4.0, 7.0), 3.35, 4.75, over=0.32, end=0.2, n=3, thick=0.2, ridge=0.26)                              # the porch
    o += opening("+z", 0, 7.0, 1.8, 0.15, 2.05, frame=0.34, out_=0.24, deep=0.5, leaf=True, point=0.6) + [box(-1.5, 1.5, 6.9, 7.7, -0.3, 0.2)]
    for s in BOTH:                                                                                                         # a clipped bush in a tub each side
        o += [drum(s * 2.95, 6.9, 0.42, 0.48, -0.3, 0.62)] + dome(s * 2.95, 6.9, 0.6, 0.6, 1.5, n=3)
    # the eight-sided reading room
    o += [drum(0, 0, 5.0, 5.0, -0.3, 7.6, sides=8), drum(0, 0, 5.16, 5.16, -0.3, 0.55, sides=8), drum(0, 0, 5.18, 5.18, 4.35, 4.75, sides=8),
          drum(0, 0, 5.05, 5.36, 7.0, 7.35, sides=8), drum(0, 0, 5.36, 5.36, 7.3, 8.05, sides=8)]
    R = 5.18 / math.cos(math.pi / 8)
    for k in range(8):
        a = math.pi / 8 + math.pi / 4 * k
        x, z = R * math.cos(a), R * math.sin(a)
        o += [drum(x, z, 0.38, 0.38, 7.2, 8.45), drum(x, z, 0.38, 0.2, 8.4, 9.0)]                                               # a stone ball on every corner
        d = 45 * k
        cut = lambda w, h0, h1: spoke((0, 0), d, w, [(4.55, h0), (7, h0), (7, h1), (4.55, h1)], cut=True)                      # noqa: E731
        o += [cut(1.7, 5.05, 6.3), cut(1.05, 6.2, 6.65)]
        if k % 2:
            o += [cut(1.6, 1.35, 3.2), cut(1.0, 3.1, 3.6)]
    # the copper dome, its ribs, the lantern room and the brass book
    y0, H, r = 8.05, 4.2, 4.72
    arc = [(r * math.cos(t), y0 + H * math.sin(t)) for t in (math.radians(74 * i / 8) for i in range(9))]
    o += [drum(0, 0, a[0], b[0], a[1] - (0.3 if i == 0 else 0.0), b[1], sides=8) for i, (a, b) in enumerate(zip(arc, arc[1:]))]
    c = 1 / math.cos(math.pi / 8)
    o += [spoke((0, 0), 22.5 + 45 * k, 0.55, [(0, y0 - 0.3), (arc[0][0] * c + 0.18, y0 - 0.3)] + [(q * c + 0.18, y + 0.06) for q, y in arc] + [(0, arc[-1][1] + 0.06)]) for k in range(8)]
    y = arc[-1][1]
    o += [drum(0, 0, 1.55, 1.55, y - 0.2, y + 0.3, sides=8), drum(0, 0, 1.12, 1.12, y, y + 2.0, sides=8)]
    o += [spoke((0, 0), 45 * k, 0.5, [(0.85, y + 0.6), (2, y + 0.6), (2, y + 1.6), (0.85, y + 1.6)], cut=True) for k in range(8)]
    o += [drum(0, 0, 1.12, 1.45, y + 1.75, y + 2.1, sides=8), drum(0, 0, 1.45, 0.4, y + 2.1, y + 3.0, sides=8), drum(0, 0, 0.42, 0.34, y + 2.8, y + 3.6)]
    o += [prism("z", (-0.4, 0.4), [(0, y + 3.2), (s * 1.05, y + 3.75), (s * 1.05, y + 4.6), (0, y + 4.1)]) for s in BOTH]
    return o


PLAIN = {
    # ---------------------------------------------------------------- batch 1, shown again
    "bakery-brick": {
        "leave": ALL,
        "solids": gable("z", 1.6, (-2.0, 2.0), 2.15, 3.65, over=0.35, end=0.35, thick=0.14) + stack(0, -1.65, 0.8, 0.8, 2.5, 4.55)
                  + [prism("z", (-2.3, 0.05), [(1.2, 2.2), (1.2, 1.6), (3.2, 1.0), (3.2, 1.45)])]                                          # the lean-to over the wood store
                  + [box(1.4, 2.6, -2.0, -0.2, -0.3, 0.75), box(1.4, 2.6, -2.0, -0.2, 0.7, 1.2), box(2.6, 3.0, -2.2, -1.8, -0.3, 1.3), box(2.6, 3.0, -0.45, -0.05, -0.3, 1.3),
                     box(2.25, 2.7, -1.8, -0.45, 0.8, 1.02, cut=True)]
                  + [drum(0, -2.55, 0.92, 0.88, -0.3, 1.05)] + dome(0, -2.55, 0.88, 1.05, 1.75)                                                # the oven
                  + opening("+z", 0, 2.0, 0.95, 0.12, 1.75) + [step(0, 2.0)] + opening("-x", 0.6, 1.6, 0.8, 0.6, 1.2, frame=0.17) + opening("+x", 1.05, 1.6, 0.8, 0.6, 1.2, frame=0.17),
    },
    "well-stone": {
        "leave": [out(-4, 4, -4, 4)],
        "solids": [drum(0, 0, 1.2, 1.2, -0.3, 1.04), drum(0, 0, 1.3, 1.3, 0.78, 1.04), drum(0, 0, 0.76, 0.76, 0.12, 1.3, cut=True),
                   box(1.0, 3.0, -0.52, 0.52, -0.3, 0.72), box(1.3, 2.72, -0.24, 0.24, 0.3, 1.0, cut=True)]
                  + [box(s * 1.0 - 0.27, s * 1.0 + 0.27, -0.27, 0.27, 0.6, 3.2) for s in (-1, 1)]
                  + [bar("x", (-1.0, 1.0), 0, 1.86, 0.3)]                                     # the windlass
                  + [prism("x", (-1.0, 1.0), [(-0.3, 2.9), (0.3, 2.9), (0.3, 3.2), (-0.3, 3.2)])]
                  + roof("x", (0, 3.75), 1.0, 2.62, (-1.42, 1.42), n=3, thick=0.13, ridge=0.2, deep=0.5, clear=None),
    },
    "market-pavilion": {                                       # all drawn, a little smaller, so its eaves stay on the tile where the two hexes meet
        "leave": [out(-9, 9, -9, 9)],
        "solids": [drum(0, 0, 2.32, 2.32, -0.3, 0.2, sides=4)]
                  + [box(sx * 1.75 - 0.29, sx * 1.75 + 0.29, sy * 1.75 - 0.29, sy * 1.75 + 0.29, 0.1, 3.0) for sx in (-1, 1) for sy in (-1, 1)]
                  + [drum(0, 0, 2.02, 2.02, 2.6, 3.0, sides=4)] + hip(0, 0, 2.2, 2.95, 5.0, n=5) + [drum(0, 0, 0.28, 0.2, 4.8, 5.45)]
                  + [drum(0, 0, 1.5, 0.0, 2.5, 4.05, sides=4, cut=True)]                                                   # the roof's inside, at 45 degrees
                  + [prism("z", (sy * 1.75 - 0.22, sy * 1.75 + 0.22), [(sx * 1.5, 1.75), (sx * 1.5, 2.75), (sx * 0.5, 2.75)]) for sx in (-1, 1) for sy in (-1, 1)]
                  + [prism("x", (sx * 1.75 - 0.22, sx * 1.75 + 0.22), [(sy * 1.5, 1.75), (sy * 1.5, 2.75), (sy * 0.5, 2.75)]) for sx in (-1, 1) for sy in (-1, 1)]
                  + [box(-1.15, 1.15, -0.4, 0.4, 0.1, 0.95)]                                                              # a stall, with two baskets on it
                  + [drum(s * 0.6, 0, 0.26, 0.33, 0.9, 1.35) for s in (-1, 1)]
                  + [drum(-2.75, 1.5, 0.45, 0.3, -0.3, 0.75), drum(-2.75, 0.65, 0.42, 0.28, -0.3, 0.7)]                    # two sacks beside it
                  + [box(2.55, 2.98, -0.21, 0.21, -0.3, 5.4), prism("z", (-0.19, 0.19), [(2.8, 3.9), (3.75, 4.85), (2.8, 5.4)])],
    },

    # ---------------------------------------------------------------- batch 2
    "lumber-camp-log": {
        "leave": ALL,
        "solids": gable("z", 1.8, (-2.2, 2.2), 2.1, 4.35, over=0.45, end=0.42, n=5, thick=0.16)
                  + [bar("z", (-2.5, 2.5), s * 1.8, 0.3 + 0.6 * i, 0.32) for s in (-1, 1) for i in range(3)]              # the log walls, crossed at the corners
                  + [bar("x", (-2.1, 2.1), s * 2.2, 0.3 + 0.6 * i, 0.32) for s in (-1, 1) for i in range(3)]
                  + opening("+z", 0, 2.45, 0.95, 0.12, 1.7) + [step(0, 2.45)]
                  + logs("z", (-1.7, 2.0), 3.0, 0.33, [2, 1])
                  + [drum(-1.5, 3.5, 0.4, 0.35, -0.3, 0.6), drum(-1.0, -3.4, 0.4, 0.35, -0.3, 0.45)]
                  + opening("+x", 0, 2.05, 0.7, 0.9, 1.45),
    },
    "quarry-stone": {
        "leave": ALL,
        "solids": gable("z", 1.8, (-2.05, 2.05), 1.9, 3.6, over=0.35, end=0.28)
                  + [box(-2.25, 2.25, -3.9, -2.0, -0.3, 1.55), box(-1.95, 2.0, -3.0, -1.9, 1.4, 2.85)]                    # the rock face, in two steps
                  + opening("+z", 0.1, 2.05, 0.95, 0.12, 1.6) + [step(0.1, 2.05)]
                  + [box(-2.1, -0.85, 2.3, 2.95, -0.3, 0.95), box(-2.2, -0.95, 2.9, 3.5, -0.3, 0.62), box(-2.3, -1.2, 3.45, 4.0, -0.3, 0.3)]
                  + [leg("z", (-0.2, 0.2), 3.95, -0.3, 3.05, 3.9, 0.4), leg("x", (2.75, 3.2), 1.1, -0.3, 0.1, 3.9, 0.4), leg("x", (2.75, 3.2), -1.1, -0.3, -0.1, 3.9, 0.4),
                     drum(3.0, 0, 0.42, 0.42, 3.7, 4.15, sides=4), box(2.72, 3.28, -0.28, 0.28, -0.3, 0.6)],                # the tripod, and the block under it
    },
    "clay-pit-boards": {
        "shift": [-0.25, 0], "leave": [out(-9, 9, -9, 9)],
        "solids": [walls("z", 1.58, (-2.05, 2.05), 1.8, 3.2)] + roof("z", (0, 3.55), 2.1, 1.75, (-2.35, 2.35), n=4, thick=0.2, ridge=0.32)
                  + opening("+z", 0, 2.08, 0.95, 0.12, 1.7) + [box(-0.7, 0.7, 2.05, 2.7, -0.3, 0.14)]
                  + [drum(-1.35, 3.4, 0.82, 0.42, -0.3, 1.0, sides=4)]                                                    # the clay, heaped and cut square
                  + [box(1.75, 3.2, 0.5, 3.2, -0.3, 0.5), box(2.1, 2.85, 0.85, 2.85, 0.0, 1.0, cut=True)],                 # the pit in its curb
    },

    "sand-pit-planks": {
        "shift": [-0.35, 0], "leave": [out(-9, 9, -9, 9)],
        "solids": [walls("z", 1.58, (-2.05, 2.05), 1.8, 3.2)] + roof("z", (0, 3.55), 2.1, 1.75, (-2.35, 2.35), n=4, thick=0.2, ridge=0.32)
                  + opening("+z", 0, 2.08, 0.95, 0.12, 1.7) + [box(-0.7, 0.7, 2.05, 2.7, -0.3, 0.14)]
                  + [box(1.75, 3.2, 0.9, 3.6, -0.3, 0.45), box(2.08, 2.87, 1.23, 3.27, 0.2, 1.0, cut=True),
                     drum(2.47, 1.85, 0.55, 0.12, 0.1, 0.72), drum(2.47, 2.7, 0.55, 0.12, 0.1, 0.72)]                      # the sand in its box, in two heaps
                  + [drum(-1.45, 3.3, 0.85, 0.1, -0.3, 1.05)],
    },

    "mine-hill": {                                             # all drawn: the hill's thin skin of turf printed with holes in it
        "leave": [out(-9, 9, -9, 9)],
        "solids": [drum(0, -0.15, 2.15, 1.75, -0.3, 0.9), drum(0, -0.05, 1.75, 1.1, 0.9, 1.75), drum(0, 0.1, 1.1, 0.35, 1.75, 2.3),
                   drum(0, -1.35, 1.75, 0.5, -0.3, 1.1)]
                  + [prism("x", (-1.15, 1.15), [(0, -0.3), (2.0, -0.3), (2.0, 2.05), (0, 2.05)]), prism("z", (0.8, 2.0), [(-2.1, -0.3), (2.1, -0.3), (1.15, 1.6), (-1.15, 1.6)])]
                  + [p for x, z, r, h in ((0, 1.35, 0.62, 2.75), (-1.7, 1.45, 0.52, 1.35), (1.62, 1.5, 0.48, 1.2), (-1.1, -1.0, 0.5, 1.75), (0.9, -1.35, 0.55, 1.35)) for p in [drum(x, z, r, r, h - 1.0, h - 0.5, sides=6), drum(x, z, r, r * 0.55, h - 0.5, h, sides=6)]]
                  + opening("+z", 0, 2.02, 0.95, 0.12, 1.45, frame=0.3, out_=0.25, deep=0.5)
                  + [box(-0.55, 0.55, 2.2, 5.4, -0.3, 0.2), box(-0.18, 0.18, 2.3, 5.5, 0.08, 0.5, cut=True),
                     box(-0.55, 0.55, 3.0, 4.05, 0.1, 0.9), box(-0.26, 0.26, 3.3, 3.75, 0.5, 1.0, cut=True)]               # rails and the ore cart
                  + [box(-2.75, -2.05, 2.35, 3.7, -0.3, 0.75)]                                                             # the sorting bench
                  + [box(1.95, 2.4, 2.1, 2.6, -0.3, 3.3), box(3.2, 3.65, 2.1, 2.6, -0.3, 3.3), box(1.75, 3.85, 2.07, 2.63, 3.1, 3.6),
                     bar("x", (2.2, 3.4), 2.35, 1.5, 0.34)],                                                               # the hoist and its drum
    },

    "charcoal-kiln-timber": {
        "leave": ALL,
        "solids": gable("z", 1.55, (-1.7, 1.7), 2.05, 3.95, over=0.5, end=0.35, thick=0.2, ridge=0.32)
                  + opening("+z", 0, 1.7, 0.95, 0.12, 1.7) + [step(0, 1.7)]
                  + [p for s in (-1, 1) for p in [drum(s * 3.15, 0, 1.45, 1.45, -0.3, 0.5)] + dome(s * 3.15, 0, 1.3, 0.5, 1.5) + [drum(s * 3.15, 0, 0.36, 0.33, 1.2, 1.75)]]
                  + [box(-2.05, -0.95, 1.95, 2.75, -0.3, 0.75)],                                                            # cut wood, stacked
    },
    "farm-longhouse": {                                        # all drawn, a touch narrower, so its eaves stay on the tile where the two hexes meet
        "leave": [out(-9, 9, -9, 9)],
        "solids": [box(-2.05, 2.05, -6.0, 6.0, -0.3, 0.35), walls("z", 1.75, (-5.85, 5.85), 2.35, 5.0)]
                  + roof("z", (0, 5.55), 2.2, 2.1, (-6.2, 6.2), n=5, thick=0.2, ridge=0.36, clear=None)
                  + [walls("x", 1.5, (0.5, 1.92), 2.6, 4.1)] + roof("x", (0, 4.6), 2.0, 2.3, (0.6, 2.12), n=3, thick=0.16, ridge=0.25, clear=None)
                  + [box(1.6, 2.4, -1.0, 1.0, 0.12, 2.45, cut=True), box(1.3, 1.72, -1.1, 1.1, 0.0, 2.6), box(1.3, 2.05, -0.16, 0.16, 0.0, 2.6)]   # the big double door, set back
                  + opening("+z", 0, 5.87, 0.95, 0.12, 1.85) + [box(-0.7, 0.7, 5.8, 6.4, -0.3, 0.14)]
                  + [p for z in (-3.9, 3.9) for p in opening("+x", z, 1.77, 0.8, 0.95, 1.5)] + [p for z in (-3.6, 0, 3.6) for p in opening("-x", z, 1.77, 0.8, 0.95, 1.5)],
    },

    "house-timber-thatch": {                                   # narrower than the model, so its eaves stay on the tile where the two hexes meet
        "leave": ALL,
        "solids": gable("z", 1.8, (-4.7, 4.7), 5.5, 8.85, over=0.4, end=0.4, n=5, thick=0.2, ridge=0.36) + stack(0, -3.9, 1.0, 1.0, 7.5, 10.2)
                  + [box(-1.95, 1.95, -4.85, 4.85, -0.3, 0.3), box(-1.95, 1.95, -4.85, 4.85, 2.7, 3.0)] + posts(1.8, (-4.7, 4.7), (-1.55, 1.55), 4.9)      # the frame
                  + opening("+z", 0, 4.75, 1.0, 0.12, 2.0) + [step(0, 4.8)] + opening("+z", 0, 4.75, 0.8, 3.7, 4.6)
                  + [p for f in ("+x", "-x") for p in windows(f, 1.8, (-3.1, 3.1), (1.1,), 0.9, 0.85) + windows(f, 1.8, (0,), (3.4,), 0.9, 0.85)],
    },
    "brick-house-terrace": {
        "leave": ALL,
        "solids": gable("x", 1.75, (-4.8, 4.8), 5.75, 7.45, over=0.35, end=0.05, n=4, thick=0.14)
                  + [p for s in (-1, 1) for p in stack(s * 4.75, 0, 0.8, 1.3, -0.3, 8.6)] + [drum(s * 4.75, z, 0.24, 0.2, 8.5, 9.05) for s in (-1, 1) for z in (-0.35, 0.35)]
                  + [p for x in (-2.35, 2.35) for p in opening("+z", x, 1.75, 0.9, 0.12, 2.1) + [step(x, 1.75, 1.3, 0.6)]
                     + [prism("z", (1.6, 2.4), [(x - 0.85, 2.35), (x + 0.85, 2.35), (x + 0.85, 2.55), (x, 2.95), (x - 0.85, 2.55)])]]          # doors under their hoods
                  + [p for x in (-0.85, 0.85) for p in opening("+z", x, 1.75, 0.8, 1.0, 2.4)]
                  + [p for x in (-2.35, -0.85, 0.85, 2.35) for p in opening("+z", x, 1.75, 0.8, 3.7, 4.95)]
                  + [p for x in (-2.35, -0.85, 0.85, 2.35) for h in (1.0, 3.7) for p in opening("-z", x, 1.75, 0.8, h, h + 1.25)]
                  + [drum(3.4, -2.3, 0.5, 0.45, -0.3, 0.95)],
    },
    "bank-stone": {
        "leave": ALL,
        "solids": gable("z", 2.0, (-2.55, 2.6), 4.65, 6.7, over=0.4, end=0.25) + stack(0, -2.1, 0.85, 0.85, 5.8, 7.75) + pots(0, -2.1, 1, 7.75)
                  + gable("z", 1.55, (-5.9, -2.3), 2.5, 3.95, over=0.35, end=0.2, n=3)
                  + [box(-2.12, 2.12, -2.65, 2.72, -0.3, 0.3)]
                  + opening("+z", 0, 2.65, 1.0, 0.12, 2.4, leaf=False) + [step(0, 2.7, 1.8, 0.65)] + windows("+z", 2.6, (-1.42, 1.42), (1.0,), 0.62, 1.0, 0.16)
                  + windows("+z", 2.6, (0,), (3.4,), 0.8, 1.2)
                  + [p for f in ("+x", "-x") for p in windows(f, 2.0, (-1.1, 1.1), (0.9, 2.95), 0.8, 1.0)]
                  + [box(-1.95, -1.05, 2.95, 3.5, -0.3, 0.5)] + [bar("x", (-1.95, -1.05), 3.22, 0.5, 0.3)],                  # the strong box
    },
    "inn-timber": {
        "leave": ALL, "shift": [0, -0.3],
        "solids": gable("z", 1.95, (-3.2, 3.0), 5.05, 8.0, over=0.42, end=0.4, n=5, thick=0.2, ridge=0.34)
                  + stack(0, -3.6, 1.15, 0.95, -0.3, 9.7) + pots(0, -3.6, 1, 9.7) + [box(-0.85, 0.85, -4.0, -3.1, -0.3, 5.0)]
                  + [box(-2.1, 2.1, -3.35, 3.15, -0.3, 0.3), box(-2.1, 2.1, -3.35, 3.15, 2.55, 2.85)] + posts(1.95, (-3.2, 3.0), (-1.0, 1.0), 4.6)
                  + opening("+z", 0, 3.05, 0.95, 0.12, 1.95) + [step(0, 3.05)] + windows("+z", 3.05, (-1.3, 1.3), (1.0,), 0.6, 0.85, 0.16) + windows("+z", 3.05, (0,), (3.4,), 0.8, 1.0)
                  + windows("-x", 1.95, (-2.1, 0, 2.0), (1.0, 3.3), 0.75, 0.85) + windows("+x", 1.95, (0, 2.0), (1.0, 3.3), 0.75, 0.85) + windows("+x", 1.95, (-2.1,), (3.75,), 0.75, 0.5)
                  + [prism("z", (-3.35, -0.95), [(1.8, 3.4), (1.8, 2.6), (3.75, 2.05), (3.75, 2.5)])]                       # the lean-to where horses wait
                  + [box(3.2, 3.6, z - 0.2, z + 0.2, -0.3, 2.4) for z in (-3.1, -1.2)] + [box(2.55, 3.1, -2.8, -1.5, -0.3, 0.7), box(1.9, 3.5, -2.35, -1.95, -0.3, 0.3)],
    },
    "infirmary-stone": {
        "leave": ALL,
        "solids": gable("z", 1.8, (-3.65, 3.3), 2.75, 4.35, over=0.35, end=0.25, n=4) + stack(0, -3.3, 0.9, 0.9, 3.4, 5.35) + pots(0, -3.3, 1, 5.35)
                  + gable("z", 1.1, (3.1, 4.35), 2.05, 2.95, over=0.3, end=0.2, n=3, ridge=0.16) + opening("+z", 0, 4.35, 1.1, 0.12, 1.85, deep=0.7)
                  + [box(-1.92, 1.92, -3.77, 3.42, -0.3, 0.3)]
                  + [p for f in ("+x", "-x") for p in windows(f, 1.8, (-2.4, -0.2, 2.0), (1.05,), 0.75, 1.05)]
                  + [box(2.3, 3.15, -0.6, 0.6, -0.3, 0.35), box(2.3, 3.15, 1.0, 2.2, -0.3, 0.35), drum(2.7, -1.35, 0.45, 0.42, -0.3, 0.95)]
                  + [p for z in (-0.25, 0.25, 1.35, 1.85) for p in dome(2.72, z, 0.27, 0.3, 0.62, n=2)],                  # the herb beds and the rain barrel
    },
    "embassy-stone": {
        "leave": ALL,
        "solids": gable("z", 1.9, (-2.25, 2.1), 5.0, 6.55, over=0.3, end=0.2) + stack(0, -1.95, 1.4, 0.85, 5.5, 7.6) + pots(0, -1.95, 2, 7.6, "x")
                  + [box(-2.0, 2.0, -2.35, 2.2, -0.3, 0.25), box(-2.0, 2.0, -2.35, 2.2, 2.45, 2.72)]
                  + opening("+z", 0, 2.15, 0.85, 0.12, 1.95) + [step(0, 2.15, 1.7, 0.6), prism("z", (1.9, 2.75), [(-0.8, 2.2), (0.8, 2.2), (0.8, 2.45), (0, 2.95), (-0.8, 2.45)])]
                  + windows("+z", 2.1, (-1.3, 1.3), (0.85, 3.15), 0.62, 1.2, 0.16)
                  + [p for f in ("+x", "-x") for p in windows(f, 1.9, (-1.1, 1.0), (0.85, 3.15), 0.8, 1.2)] + windows("-z", 2.25, (-1.0, 1.0), (0.85, 3.15), 0.8, 1.2)
                  + [drum(-2.3, 2.75, 0.45, 0.4, -0.3, 0.6), drum(-2.3, 2.75, 0.2, 0.2, 0.5, 1.6), drum(-2.3, 2.75, 0.22, 0.62, 1.3, 1.85)] + dome(-2.3, 2.75, 0.62, 1.85, 2.6)
                  + [box(1.9, 2.8, 2.45, 2.95, -0.3, 0.7)],                                               # a tree in its tub, and a table
    },
    "alchemist-stone": {
        "leave": ALL,
        "solids": gable("z", 1.65, (-2.05, 2.05), 4.8, 6.2, over=0.4, end=0.3) + stack(0, -1.95, 0.95, 0.95, 5.2, 6.75) + [drum(0, -1.95, 0.32, 0.32, 6.6, 8.35)]
                  + [drum(0, -1.95, 0.42, 0.42, h, h + 0.3) for h in (7.05, 7.6, 8.1)]
                  + [prism("x", (-0.95, 0.95), [(1.9, 1.85), (2.65, 2.6), (2.65, 3.75), (1.9, 3.75)]), prism("x", (-1.15, 1.15), [(1.9, 4.5), (1.9, 3.65), (2.85, 3.65), (2.85, 3.85)])]    # the bay window, on a slope
                  + [box(x - 0.24, x + 0.24, 2.4, 3.4, 2.75, 3.5, cut=True) for x in (-0.42, 0.42)]
                  + opening("+z", 0, 2.05, 0.9, 0.12, 1.65) + [step(0, 2.05)]
                  + [p for f in ("+x", "-x") for p in windows(f, 1.65, (-1.0, 1.0), (1.1, 3.2), 0.75, 0.95)]
                  + [box(1.6, 2.6, -2.0, 1.85, -0.3, 0.32)] + [p for z in (-1.5, -0.5, 0.45, 1.4) for p in dome(2.12, z, 0.42, 0.3, 0.92, n=3)]
                  + [drum(1.0, 2.6, 0.34, 0.25, -0.3, 0.75), drum(-1.15, 2.6, 0.36, 0.32, -0.3, 0.5)],
    },
    "tailor-brick": {
        "leave": ALL,
        "solids": gable("z", 2.0, (-2.45, 2.45), 4.65, 6.35, over=0.35, end=0.25, foot=2.4) + [prism("z", (-2.45, 2.45), [(-1.65, 2.05), (1.65, 2.05), (2.0, 2.4), (-2.0, 2.4)])]
                  + [box(-1.65, 1.65, -2.45, 2.15, -0.3, 2.45), prism("x", (-2.0, 2.0), [(2.1, 2.1), (2.45, 2.42), (2.1, 2.42)])] + stack(0, -2.35, 0.85, 0.85, 5.6, 7.15)
                  + [box(-2.1, 2.1, -2.55, 2.55, 2.4, 2.7)]
                  + opening("+z", -0.55, 2.15, 0.85, 0.12, 1.7) + [step(-0.55, 2.15)] + windows("+z", 2.15, (0.85,), (0.85,), 0.65, 0.85, 0.16)
                  + opening("+z", 0, 2.45, 2.2, 3.1, 4.1) + [box(x - 0.15, x + 0.15, 2.1, 2.5, 3.1, 4.1) for x in (-0.38, 0.38)]
                  + [p for f in ("+x", "-x") for p in opening(f, -0.3, 1.65, 2.3, 0.85, 1.7) + windows(f, 2.0, (-1.2, 1.1), (3.15,), 0.75, 0.8)]
                  + [box(s * 1.53 - 0.13, s * 1.53 + 0.13, z - 0.15, z + 0.15, 0.85, 1.7) for s in (-1, 1) for z in (-0.7, 0.1)],
    },
    "smelter-stone": {
        "leave": ALL,
        "solids": gable("z", 1.95, (-2.75, 2.75), 2.75, 4.45, over=0.4, end=0.22)
                  + [drum(0, -4.05, 1.35, 1.0, -0.3, 6.3, sides=4), drum(0, -4.05, 1.0, 1.22, 6.1, 6.4, sides=4), drum(0, -4.05, 1.22, 1.22, 6.4, 7.15, sides=4),
                     drum(0, -4.05, 0.72, 0.72, 6.3, 7.5, sides=4, cut=True), box(-0.85, -0.3, -6, -2, 6.8, 7.5, cut=True), box(0.3, 0.85, -6, -2, 6.8, 7.5, cut=True),
                     box(-2, 2, -4.9, -4.35, 6.8, 7.5, cut=True), box(-2, 2, -3.75, -3.2, 6.8, 7.5, cut=True)]                    # the furnace stack and its battlements
                  + [prism("x", (-1.3, 1.3), [(-6.4, -0.3), (-4.9, -0.3), (-4.9, 2.6), (-6.4, 1.8)]), prism("x", (-1.42, 1.42), [(-6.6, 1.55), (-5.0, 2.4), (-5.0, 2.75), (-6.6, 1.9)])]
                  + opening("+z", 0, 2.75, 1.4, 0.12, 2.1, leaf=True) + [step(0, 2.75, 1.7, 0.5)] + windows("-x", 1.95, (-1.3, 1.2), (1.1,), 0.75, 0.8)
                  + [prism("z", (-0.3, 2.6), [(1.8, 2.25), (1.8, 1.55), (3.3, 1.15), (3.3, 1.55)])] + [box(2.9, 3.25, z - 0.18, z + 0.18, -0.3, 1.45) for z in (-0.1, 2.4)]
                  + [prism("z", (0.3, 2.0), [(1.9, -0.3), (2.75, -0.3), (2.6, 0.5), (1.9, 0.8)])]                         # the lean-to, with charcoal under it
                  + [p for x, z, r in ((-1.9, 3.5, 0.5), (-1.25, 3.75, 0.42), (-1.5, 3.2, 0.36)) for p in dome(x, z, r, -0.1, r * 1.25, n=2)]
                  + [box(1.2, 2.2, 3.15, 4.1, -0.3, 0.7), box(1.48, 1.92, 3.43, 3.82, 0.35, 1.0, cut=True)],
    },
    "brickworks-timber": {
        "leave": ALL,
        "solids": [drum(0, -4.65, 1.6, 1.6, -0.3, 1.15)] + dome(0, -4.65, 1.45, 1.1, 2.7) + [drum(0, -4.65, 0.52, 0.42, 2.0, 6.6, sides=4), drum(0, -4.65, 0.42, 0.6, 6.4, 6.65, sides=4), drum(0, -4.65, 0.6, 0.6, 6.65, 7.1, sides=4)]
                  + gable("z", 1.85, (-3.2, 3.2), 2.6, 4.2, over=0.4, end=0.25) + [box(-1.97, 1.97, -3.3, 3.32, -0.3, 0.35)]
                  + opening("+z", 0, 3.25, 1.9, 0.12, 2.0, leaf=True) + windows("-x", 1.85, (-1.6, 1.6), (1.05,), 0.85, 0.75)
                  + [prism("z", (-3.0, 3.3), [(1.7, 2.1), (1.7, 1.5), (3.2, 1.1), (3.2, 1.5)])] + [box(2.8, 3.15, z - 0.18, z + 0.18, -0.3, 1.4) for z in (-2.8, 0.15, 3.1)]
                  + [box(1.9, 2.55, z0, z0 + 1.8, -0.3, 0.75) for z0 in (-2.3, 0.75)]                                     # bricks drying under the lean-to
                  + [box(-2.0, -1.1, 3.45, 4.35, -0.3, 0.95), box(1.15, 2.05, 3.5, 4.35, -0.3, 1.0)],
    },
    "glassworks-stone": {
        "leave": ALL,
        "solids": [drum(0, -4.1, 1.95, 1.05, -0.3, 7.8), drum(0, -4.1, 1.05, 1.25, 7.6, 7.85), drum(0, -4.1, 1.25, 1.25, 7.85, 8.3), drum(0, -4.1, 0.75, 0.75, 7.6, 9.0, cut=True)]
                  + gable("z", 1.95, (-2.7, 2.75), 2.75, 4.35, over=0.4, end=0.22)
                  + opening("+z", 0, 2.75, 0.95, 0.12, 1.8) + [step(0, 2.75)] + windows("+z", 2.75, (0,), (2.65,), 0.65, 0.7, 0.16)
                  + windows("-x", 1.95, (-1.4, 1.4), (1.05,), 0.8, 0.85) + windows("+x", 1.95, (2.1,), (1.05,), 0.55, 0.8, 0.16)
                  + [prism("z", (-1.5, 1.4), [(1.8, 2.35), (1.8, 1.75), (3.3, 1.35), (3.3, 1.75)])] + [box(2.9, 3.25, z - 0.18, z + 0.18, -0.3, 1.65) for z in (-1.3, 1.2)]
                  + logs("z", (-0.9, 0.8), 2.35, 0.27, [2, 1]) + [box(1.85, 2.8, -0.9, 0.8, -0.3, 0.3)]
                  + [box(-2.1, -1.0, 3.1, 4.1, -0.3, 0.5)] + dome(-1.55, 3.6, 0.42, 0.45, 0.8, n=2) + [box(1.15, 1.75, 3.15, 3.75, -0.3, 0.95), box(1.75, 2.35, 3.15, 3.75, -0.3, 0.5)],
    },
    "smithy-stone": {
        "leave": ALL, "shift": [0, -0.15],
        "solids": gable("z", 1.85, (-3.0, 2.95), 2.8, 4.45, over=0.42, end=0.25) + stack(0, -3.3, 1.15, 0.95, -0.3, 5.55) + pots(0, -3.3, 1, 5.55)
                  + opening("+z", 0, 2.95, 1.9, 0.12, 2.05, deep=1.0) + [box(-0.2, 0.2, 2.35, 2.8, 0.1, 0.55), box(-0.42, 0.42, 2.35, 2.85, 0.5, 0.9)]     # the anvil in the doorway
                  + windows("-x", 1.85, (0.6,), (1.05,), 0.85, 0.85) + windows("+x", 1.85, (-1.1, 1.3), (1.05,), 0.85, 0.85)
                  + [box(1.8, 3.2, z - 0.17, z + 0.17, -0.3, 0.7) for z in (-1.9, 0.6)] + [box(2.95, 3.29, -2.05, 0.75, -0.3, 0.7)]                        # the yard and its fence
                  + [box(x - 0.2, x + 0.2, z - 0.2, z + 0.2, -0.3, 1.0) for x, z in ((3.12, -1.9), (3.12, 0.6), (3.12, -0.65), (2.3, -1.9), (2.3, 0.6))]
                  + [box(2.15, 2.75, -1.35, 0.05, -0.3, 0.55), box(2.33, 2.57, -1.15, -0.15, 0.25, 1.0, cut=True)],
    },
    "weaver-stone": {
        "leave": ALL,
        "solids": gable("z", 2.0, (-2.6, 2.65), 5.0, 6.6, over=0.38, end=0.25, foot=2.5) + [box(-1.85, 1.85, -2.5, 2.5, -0.3, 2.6), box(-2.12, 2.12, -2.72, 2.77, 2.55, 2.85)]
                  + stack(0, -2.15, 0.85, 0.85, 5.8, 7.45) + pots(0, -2.15, 1, 7.45)
                  + posts(2.0, (-2.6, 2.65), (), 4.7)
                  + opening("+z", -0.1, 2.5, 0.85, 0.12, 1.75) + [step(-0.1, 2.5)] + windows("+z", 2.5, (-1.35, 1.2), (0.95,), 0.6, 0.75, 0.16)
                  + opening("+z", 0, 2.65, 1.5, 3.35, 4.25) + [box(-0.15, 0.15, 2.3, 2.7, 3.35, 4.25)]
                  + [p for f, s in (("+x", 1), ("-x", -1)) for p in opening(f, 0, 2.0, 3.6, 3.2, 4.2) + [box(s * 1.85 - 0.12, s * 1.85 + 0.12, z - 0.15, z + 0.15, 3.2, 4.2) for z in (-1.05, -0.35, 0.35, 1.05)]]
                  + [p for f in ("+x", "-x") for p in windows(f, 1.85, (-1.3, 1.3), (0.95,), 0.75, 0.75)]
                  + [box(2.75, 3.15, z - 0.2, z + 0.2, -0.3, 1.55) for z in (-1.35, 0.0, 1.35)] + [box(2.78, 3.12, -1.55, 1.55, 1.15, 1.65)],                 # cloth on its drying frame
    },
    "brewery-brick": {
        "leave": ALL,
        "solids": gable("z", 1.95, (-2.95, 3.0), 5.05, 6.6, over=0.38, end=0.25)
                  + gable("z", 0.62, (-1.75, 2.2), 7.4, 7.95, over=0.25, end=0.15, n=2, thick=0.12, ridge=0.16, foot=5.6)
                  + [box(s * 0.62 - 0.15, s * 0.62 + 0.15, z - 0.28, z + 0.28, 6.72, 7.2, cut=True) for s in (-1, 1) for z in (-1.15, -0.25, 0.65, 1.55)]     # the louvres over the drying floor
                  + stack(0, -2.35, 0.95, 0.9, 5.8, 8.2) + [box(-2.07, 2.07, -3.05, 3.1, -0.3, 0.3)]
                  + opening("+z", 0, 3.05, 1.8, 0.12, 2.1, deep=0.6) + windows("+z", 3.0, (0,), (3.5,), 0.8, 1.1)
                  + [p for f in ("+x", "-x") for p in windows(f, 1.95, (-1.4, 1.4), (1.15, 3.35), 0.8, 1.05)]
                  + logs("z", (2.35, 3.15), 2.8, 0.36, [2, 1]) + [box(1.9, 2.95, -1.9, 1.0, -0.3, 0.4)] + [drum(2.5, z, 0.36, 0.34, 0.3, 1.15) for z in (-0.95, 0.1)],
    },
    "winery-stone": {
        "leave": ALL,
        "solids": gable("z", 1.8, (-2.75, 2.8), 3.45, 4.7, over=0.36, end=0.25) + stack(0, -2.35, 0.8, 0.8, 3.8, 5.45, 0.14) + [drum(0, -2.35, 0.5, 0.12, 5.4, 5.9, sides=4)]
                  + [box(-1.92, 1.92, -2.85, 2.9, -0.3, 0.28)]
                  + opening("+z", 0, 2.85, 1.35, 0.12, 1.75, frame=0.26, leaf=True, point=0.45) + [bar("z", (2.7, 3.0), 0, 3.4, 0.52), bar("z", (2.55, 3.5), 0, 3.4, 0.29, cut=True)]
                  + windows("-x", 1.8, (-1.5, 1.4), (1.7,), 0.65, 0.65, point=0.3) + windows("+x", 1.8, (-1.6, 1.5), (1.85,), 0.65, 0.55, point=0.3)
                  + [box(1.7, 2.0, z - 0.16, z + 0.16, -0.3, 1.5) for z in (-2.4, -0.9, 0.6, 2.1)] + [bar("z", (-2.6, 2.4), 1.85, 1.38, 0.26)]
                  + [drum(1.95, z, 0.2, 0.34, 0.75, 1.15) for z in (-2.0, -0.4, 1.2)] + [drum(1.95, z, 0.34, 0.15, 1.15, 1.6) for z in (-2.0, -0.4, 1.2)]                     # the vine on its trellis
                  + [prism("x", (1.75, 2.75), [(-0.75, -0.3), (0.35, -0.3), (0.35, 0.45), (-0.2, 0.95), (-0.75, 0.45)])]
                  + [box(-2.75, -1.15, 3.3, 4.1, -0.3, 0.2)] + [bar("z", (3.2, 4.2), x, 0.58, 0.44) for x in (-2.38, -1.48)]                                                # two barrels
                  + [drum(1.75, 3.7, 0.5, 0.62, -0.3, 0.8), drum(1.75, 3.7, 0.4, 0.4, 0.55, 1.0, cut=True)] + dome(1.75, 3.7, 0.38, 0.5, 0.85, n=2),
    },
    "granary-staddle": {
        "leave": ALL,
        "solids": gable("z", 1.75, (-4.05, 4.05), 2.85, 5.75, over=0.4, end=0.36, n=5, thick=0.2, ridge=0.3, foot=0.85)
                  + [box(-1.1, 1.1, -3.4, 3.4, -0.3, 0.9), prism("z", (-3.9, 3.9), [(-1.1, 0.2), (1.1, 0.2), (1.75, 0.86), (-1.75, 0.86)]), prism("x", (-1.7, 1.7), [(-3.4, 0.2), (3.4, 0.2), (4.05, 0.86), (-4.05, 0.86)])]
                  + [box(-1.87, 1.87, -4.17, 4.17, 0.82, 1.12)]
                  + [drum(s * 1.48, z, 0.36, 0.26, -0.3, 0.5) for s in (-1, 1) for z in (-3.7, -2.22, -0.74, 0.74, 2.22, 3.7)] + [drum(s * 1.48, z, 0.26, 0.44, 0.45, 0.68) for s in (-1, 1) for z in (-3.7, -2.22, -0.74, 0.74, 2.22, 3.7)]
                  + posts(1.75, (-4.05, 4.05), (-1.35, 1.35), 2.4, out_=0.14)
                  + opening("+z", 0, 4.05, 0.95, 1.12, 2.55) + [box(-0.5, 0.5, 4.0, 4.45, -0.3, 0.95), box(-0.5, 0.5, 4.4, 4.8, -0.3, 0.6), box(-0.5, 0.5, 4.75, 5.15, -0.3, 0.27)]
                  + [p for f in ("+x", "-x") for p in windows(f, 1.75, (0,), (1.4,), 0.75, 0.5)],
    },
    "warehouse-timber": {                                      # narrower than the model: the tile is only 4.3 m wide where the two hexes meet
        "leave": ALL, "shift": [-0.38, 0],
        "solids": gable("z", 1.82, (-4.3, 4.3), 5.75, 7.7, over=0.33, end=0.25, n=4) + [box(-1.95, 1.95, -4.42, 4.42, -0.3, 0.35), box(-1.95, 1.95, -4.42, 4.42, 2.7, 3.0)]
                  + posts(1.82, (-4.3, 4.3), (), 5.4)
                  + opening("+z", 0, 4.35, 1.7, 0.12, 2.15, leaf=True) + opening("+z", 0, 4.3, 1.0, 3.45, 4.7) + [prism("x", (-0.2, 0.2), [(4.2, 5.75), (5.55, 7.05), (5.55, 7.45), (4.2, 7.45)])]     # the hoist's beam on its brace
                  + [p for f in ("+x", "-x") for p in windows(f, 1.82, (-3.0, -1.0, 1.0, 3.0), (3.7,), 0.8, 0.8) + windows(f, 1.82, (-2.0, 2.0), (1.2,), 0.8, 0.8)]
                  + [box(-2.1, -1.25, 4.7, 5.55, -0.3, 0.85), box(-1.95, -1.4, 4.85, 5.4, 0.8, 1.4), box(-1.2, -0.6, 5.2, 5.8, -0.3, 0.55), drum(1.6, 5.0, 0.42, 0.38, -0.3, 0.95), drum(2.1, 5.7, 0.42, 0.38, -0.3, 0.95)],
    },
    "mill-stone": {
        "leave": ALL,
        "solids": gable("z", 1.9, (-2.3, 2.35), 4.45, 6.2, over=0.4, end=0.28)
                  + opening("+z", -0.05, 2.35, 1.2, 0.12, 2.2, leaf=True) + [step(-0.05, 2.35, 1.6, 0.6)] + opening("+z", 0, 2.35, 0.85, 3.0, 4.1)
                  + [prism("x", (-0.18, 0.18), [(2.2, 4.4), (3.4, 5.3), (3.4, 5.65), (2.2, 5.65)])]                                              # the sack hoist
                  + wheel((1.8, 2.95), -0.1, 2.45, 2.05) + [box(1.8, 3.2, -2.1, 1.95, -0.3, 0.7), box(2.95, 3.35, -0.4, 0.2, -0.3, 2.35)]
                  + windows("+x", 1.9, (1.95,), (3.3,), 0.5, 0.7, 0.15) + windows("-x", 1.9, (-1.1, 1.1), (1.1, 3.0), 0.7, 0.8)
                  + [bar("z", (2.3, 2.75), -1.35, 0.6, 0.62), bar("z", (2.6, 3.0), -1.35, 0.6, 0.17, cut=True)]
                  + [drum(1.2, 2.85, 0.36, 0.26, -0.3, 0.95), drum(1.85, 2.8, 0.36, 0.26, -0.3, 0.8)],
    },
    "sawmill-timber": {                                        # narrower than the model: it stands against the edge of its tile
        "leave": ALL,
        "solids": gable("z", 2.1, (-3.3, 3.25), 5.1, 7.05, over=0.38, end=0.25) + stack(0, -2.6, 0.9, 0.9, 5.8, 7.95) + [box(-2.22, 2.22, -3.42, 3.37, -0.3, 0.32)]
                  + [box(s * 2.1 - 0.12, s * 2.1 + 0.12, z - 0.17, z + 0.17, 0, 4.7) for s in (-1, 1) for z in (-3.15, 0.0, 3.1)]
                  + opening("+z", 0, 3.3, 1.9, 0.12, 2.45, leaf=True) + opening("+z", 0, 3.25, 0.9, 4.45, 5.5)
                  + [bar("z", (3.1, 3.6), 0, 3.55, 0.48), bar("z", (3.45, 3.9), 0, 3.55, 0.15, cut=True)]                                          # the saw blade over the door
                  + wheel((2.0, 3.1), 0, 2.45, 2.2, 10) + [box(2.0, 3.4, -2.9, 2.9, -0.3, 0.6)] + [leg("x", (3.05, 3.4), s * 0.75, -0.3, 0, 2.5, 0.36) for s in (-1, 1)]
                  + windows("+x", 2.1, (-2.6, 2.55), (3.3,), 0.6, 0.8, 0.15) + windows("-x", 2.1, (-1.75, 1.75), (1.1, 3.2), 0.75, 0.85) + windows("-z", 3.3, (0,), (1.2, 3.4), 0.8, 0.9)
                  + logs("z", (3.55, 4.8), -1.75, 0.29, [3, 2, 1]) + [box(1.3, 2.35, 3.6, 4.8, -0.3, 0.35), box(1.45, 2.2, 3.7, 4.7, 0.3, 0.75)],
    },
    "oil-derrick-timber": {
        "leave": ALL, "shift": [-1.85, 0],
        "solids": lattice(3.4, -0.9, 1.4, 0.55, -0.3, 10.1, 4, 0.5, 0.26) + [box(1.85, 4.95, -2.45, 0.65, -0.3, 0.2), drum(3.4, -0.9, 0.55, 0.8, 9.9, 10.15, sides=4), drum(3.4, -0.9, 0.8, 0.8, 10.15, 10.5, sides=4), drum(3.4, -0.9, 0.42, 0.42, 10.4, 11.15, sides=4)]
                  + gable("z", 1.5, (-2.2, 2.2), 2.05, 3.15, over=0.35, end=0.22, n=3) + opening("+z", 0, 2.2, 0.9, 0.12, 1.7, frame=0.17) + [drum(0, -1.5, 0.24, 0.24, 2.5, 4.2), drum(0, -1.5, 0.36, 0.3, 4.1, 4.5)]
                  + windows("-x", 1.5, (0,), (0.95,), 0.7, 0.6, 0.15)
                  + [p for z in (-1.35, 1.4) for p in (drum(-3.95, z, 1.15, 1.15, -0.3, 2.45), drum(-3.95, z, 1.25, 1.25, 1.0, 1.25), drum(-3.95, z, 1.25, 1.25, 2.2, 2.5), drum(-3.95, z, 1.2, 0.2, 2.45, 2.95), drum(-3.95, z, 0.22, 0.2, 2.8, 3.15))]
                  + [box(-5.45, -2.45, -2.85, 2.95, -0.3, 0.25), box(-5.45, -5.1, -2.85, 2.95, -0.3, 0.6), box(-5.45, -2.45, -2.85, -2.5, -0.3, 0.6), box(-5.45, -2.45, 2.6, 2.95, -0.3, 0.6)]
                  + [leg("x", (-2.55, -2.1), z0, -0.3, 3.7, 2.4, 0.34) for z0 in (3.05, 4.35)] + [prism("x", (-2.5, -2.15), [(2.95, 2.25), (6.05, 2.45), (6.05, 2.85), (2.95, 2.65)]), prism("x", (-2.55, -2.1), [(5.35, 1.95), (5.95, 1.95), (6.2, 2.4), (6.2, 2.95), (5.35, 2.9)])]
                  + [drum(-2.32, 5.6, 0.2, 0.2, -0.3, 2.3), drum(-2.32, 5.6, 0.45, 0.3, -0.3, 0.5), drum(-2.32, 5.6, 1.2, 1.1, -0.3, 0.28), drum(-2.32, 5.6, 0.85, 0.85, 0.1, 0.6, cut=True), drum(-2.32, 5.6, 0.42, 0.28, -0.3, 0.55), drum(-2.32, 5.6, 0.22, 0.2, 0.0, 2.3)]
                  + [drum(-3.6, -3.55, 0.38, 0.34, -0.3, 0.8)],
    },
    "steelworks-brick": {
        "leave": ALL,
        "solids": [drum(0, -4.55, 0.78, 0.55, -0.3, 13.1, sides=4), drum(0, -4.55, 0.55, 0.74, 12.9, 13.15, sides=4), drum(0, -4.55, 0.74, 0.74, 13.15, 13.75, sides=4), drum(0, -4.55, 0.4, 0.4, 13.3, 14, sides=4, cut=True), drum(0, -4.55, 0.8, 0.78, 8.2, 8.55, sides=4)]
                  + gable("z", 2.45, (-4.1, 4.15), 5.3, 7.0, over=0.36, end=0.25) + [box(-2.57, 2.57, -4.22, 4.27, -0.3, 0.3), box(-2.55, 2.55, -4.2, 4.25, 2.5, 2.72)]
                  + [box(s * 2.45 - 0.15, s * 2.45 + 0.15, z - 0.17, z + 0.17, -0.3, 5.0) for s in (-1, 1) for z in (-3.95, -2.0, 0.0, 2.0, 4.0)]
                  + [p for f in ("+x", "-x") for z in (-2.98, -1.0, 1.0, 3.0) for p in opening(f, z, 2.45, 0.8, 0.65, 1.7, frame=0.14, point=0.35) + opening(f, z, 2.45, 0.8, 3.15, 4.3, frame=0.14)]
                  + opening("+z", 0, 4.2, 2.1, 0.12, 2.0, frame=0.26, leaf=True, point=0.7) + [bar("z", (4.0, 4.32), 0, 5.35, 0.68), bar("z", (3.95, 4.9), 0, 5.35, 0.42, cut=True), box(-0.1, 0.1, 3.9, 4.22, 4.85, 5.85), box(-0.5, 0.5, 3.9, 4.22, 5.25, 5.45)]
                  + [drum(3.3, -2.2, 0.72, 0.72, -0.3, 1.5), drum(3.3, -2.2, 0.8, 0.8, -0.3, 0.2)] + dome(3.3, -2.2, 0.72, 1.45, 2.15, n=3) + [drum(3.3, -2.2, 0.2, 0.2, 2.0, 2.75), box(2.3, 3.5, -2.4, -2.0, 2.45, 2.85)]
                  + dome(-1.55, 5.05, 0.7, -0.1, 0.75, n=3) + dome(-0.8, 5.2, 0.42, -0.1, 0.4, n=2) + logs("x", (0.95, 2.35), 5.05, 0.25, [2, 1]),
    },
    "watchtower-stone": {
        "leave": ALL,
        "solids": [drum(0, 0, 2.0, 1.72, -0.3, 11.9, sides=4), drum(0, 0, 1.72, 1.98, 11.7, 12.0, sides=4), drum(0, 0, 1.98, 1.98, 12.0, 13.45, sides=4), drum(0, 0, 1.58, 1.58, 12.75, 14, sides=4, cut=True)]
                  + [box(*(c if ax else (-3, 3)), *((-3, 3) if ax else c), 13.0, 14, cut=True) for ax in (0, 1) for c in ((-1.28, -0.86), (-0.21, 0.21), (0.86, 1.28))]
                  + [box(sx * w - 0.36, sx * w + 0.36, sz * w - 0.36, sz * w + 0.36, h, h + 0.6) for i in range(9) for h in (0.0 + i * 1.3,) for w in (1.76 - 0.28 * (h + 0.6) / 12.2,) for sx in (-1, 1) for sz in (-1, 1)]
                  + [box(sx * 0.68 - 0.17, sx * 0.68 + 0.17, sz * 0.68 - 0.17, sz * 0.68 + 0.17, 12.4, 14.7) for sx in (-1, 1) for sz in (-1, 1)] + [drum(0, 0, 0.42, 0.18, 12.6, 14.1), drum(0, 0, 0.18, 0.4, 14.0, 14.7)]
                  + hip(0, 0, 1.3, 14.55, 15.75, n=3) + [drum(0, 0, 0.17, 0.15, 15.4, 16.1)]
                  + opening("+z", 0, 1.96, 1.0, 0.12, 1.75, frame=0.24, point=0.4) + [step(0, 1.96, 1.7, 0.6)]
                  + [p for f in ("+z", "-z", "+x", "-x") for p in opening(f, 0, 1.78, 0.85, 9.6, 10.8, leaf=True)]
                  + [p for f, a in (("+x", 0.35), ("-x", -0.35), ("+z", 0.35), ("-z", 0.0)) for i, h in enumerate((2.0, 4.6, 7.1)) if not (f == "+z" and i == 0) for p in opening(f, a * (-1) ** i, 1.99 - 0.0233 * (h + 0.5), 0.3, h, h + 1.0, frame=0.14, out_=0.1, deep=0.35)],
    },
    "barracks-stone": {
        "leave": ALL,
        "solids": gable("x", 1.9, (-3.3, 3.3), 5.55, 7.25, over=0.36, end=0.22) + [p for x in (-2.95, 2.95) for p in stack(x, 0, 0.85, 0.9, 6.2, 8.3)]
                  + windows("+z", 1.9, (-2.6, -1.3, 0, 1.3, 2.6), (3.85,), 0.62, 0.65, 0.15) + windows("-z", 1.9, (-2.4, -0.8, 0.8, 2.4), (1.2, 3.75), 0.65, 0.75, 0.15)
                  + windows("-x", 3.3, (0,), (1.3, 3.75), 0.7, 0.75, 0.15) + windows("+x", 3.3, (0,), (1.3, 3.75), 0.7, 0.75, 0.15)
                  + opening("+z", 0, 1.9, 1.0, 0.12, 2.0) + [step(0, 1.9)] + [prism("x", (-1.0, 1.0), [(1.8, 2.45), (2.75, 2.2), (2.75, 2.5), (1.8, 2.95)])]
                  + [p for x in (-2.5, -1.45, 1.45, 2.5) for p in opening("+z", x, 1.9, 0.62, 0.95, 2.05, frame=0.14, leaf=False)]
                  + [box(s * 3.35 - 0.2, s * 3.35 + 0.2, 1.7, 5.4, -0.3, 0.75) for s in (-1, 1)] + [box(*sorted((s * 0.85, s * 3.55)), 5.1, 5.5, -0.3, 0.75) for s in (-1, 1)]
                  + [p for s in (-1, 1) for p in (box(s * 0.95 - 0.28, s * 0.95 + 0.28, 5.02, 5.58, -0.3, 1.1), drum(s * 0.95, 5.3, 0.36, 0.1, 1.05, 1.45, sides=4))]
                  + [prism("x", (-2.6, -1.3), [(2.85, -0.3), (3.45, -0.3), (3.3, 0.7), (3.0, 0.7)])] + [drum(x, 3.15, 0.17, 0.17, 0.5, 1.6) for x in (-2.4, -1.95, -1.5)]        # spears in their rack
                  + [drum(1.95, 4.2, 0.2, 0.2, -0.3, 1.7), drum(1.95, 4.2, 0.36, 0.3, 0.7, 1.35)],
    },
    "manor-stone": {
        "leave": ALL,
        "solids": hip_long(5.05, 2.95, 2.0, 5.85, 8.0) + [box(-4.65, 4.65, -2.55, 2.55, -0.3, 5.95), box(-4.78, 4.78, -2.68, 2.68, -0.3, 0.35), box(-4.76, 4.76, -2.66, 2.66, 2.9, 3.15)]
                  + [box(sx * 4.5 - 0.28, sx * 4.5 + 0.28, sz * 2.4 - 0.28, sz * 2.4 + 0.28, h, h + 0.5) for sx in (-1, 1) for sz in (-1, 1) for h in (0.75, 1.75, 3.55, 4.6)]
                  + [p for x in (-1.85, 1.85) for p in stack(x, 0, 0.9, 1.1, 7.0, 9.95) + pots(x, 0, 2, 9.95, "x", 0.5)]
                  + windows("+z", 2.55, (-3.7, -2.2, 2.2, 3.7), (0.95, 3.6), 0.75, 1.3) + windows("-z", 2.55, (-3.7, -2.2), (0.95, 3.6), 0.75, 1.3) + windows("-z", 2.55, (-0.4,), (3.6,), 0.75, 1.3)
                  + [p for f in ("+x", "-x") for p in windows(f, 4.65, (-1.1, 1.1), (0.95, 3.6), 0.75, 1.3)] + [box(-0.75, 0.75, 2.4, 2.72, 4.35, 5.1)]
                  + opening("+z", 0, 2.55, 1.0, 0.3, 2.5) + [box(-1.45, 1.45, 2.4, 4.45, -0.3, 0.3), box(-1.0, 1.0, 4.4, 4.8, -0.3, 0.16)]
                  + [p for x in (-1.0, 1.0) for p in (drum(x, 4.0, 0.25, 0.21, 0.1, 3.1), drum(x, 4.0, 0.36, 0.34, 0.1, 0.55), drum(x, 4.0, 0.21, 0.36, 2.8, 3.1))]
                  + [prism("z", (2.4, 4.4), [(-1.4, 3.05), (1.4, 3.05), (1.4, 3.3), (0, 4.15), (-1.4, 3.3)])]
                  + gable("z", 1.6, (-5.5, -2.4), 3.15, 4.5, over=0.32, end=0.2, n=3, at=2.75) + stack(2.75, -5.0, 0.75, 0.7, 3.9, 5.35, 0.1) + pots(2.75, -5.0, 1, 5.35) + windows("+x", 4.35, (-4.1,), (1.1,), 0.7, 0.8)
                  + [box(-0.95, 0.85, -5.0, -2.9, -0.3, 0.15)] + [bar("x", (-0.85, 0.7), z, 0.18, 0.2) for z in (-4.7, -4.1, -3.5)],
    },
    "guildhall-timber": {                                      # the jetty is drawn in: the tile is 4.3 m wide where its two hexes meet
        "leave": ALL,
        "solids": gable("z", 1.86, (-3.8, 3.8), 5.65, 7.45, over=0.28, end=0.25, foot=2.7) + [box(-1.68, 1.68, -3.8, 3.62, -0.3, 2.8), box(-1.8, 1.8, -3.8, 3.72, -0.3, 0.35), prism("z", (-3.8, 3.9), [(-1.68, 2.45), (1.68, 2.45), (1.98, 2.78), (1.98, 3.02), (-1.98, 3.02), (-1.98, 2.78)])]
                  + [box(sx * 1.86 - 0.13, sx * 1.86 + 0.13, z - 0.16, z + 0.16, 2.9, 5.3) for sx in (-1, 1) for z in (-1.2, 1.3, 3.66)] + [box(sx * 1.68 - 0.12, sx * 1.68 + 0.12, z - 0.16, z + 0.16, 0, 2.6) for sx in (-1, 1) for z in (-1.2, 1.3, 3.48)]
                  + [p for f in ("+x", "-x") for p in windows(f, 1.86, (-2.35, 0.05, 2.5), (3.45,), 0.75, 1.3, 0.16) + windows(f, 1.68, (-2.35, 0.05, 2.45), (0.85,), 0.75, 1.15, 0.16)]
                  + windows("+z", 3.8, (-0.85, 0.85), (3.6,), 0.75, 1.3, 0.16)
                  + [box(-1.3, 1.3, -6.15, -3.5, -0.3, 8.6), box(-1.42, 1.42, -6.27, -3.4, -0.3, 0.35)] + [box(sx * 1.24 - 0.15, sx * 1.24 + 0.15, z - 0.15, z + 0.15, 0, 8.2) for sx in (-1, 1) for z in (-6.09, -3.6)] + [box(-1.4, 1.4, -6.25, -3.42, h, h + 0.26) for h in (2.75, 5.45)]
                  + hip(0, -4.83, 1.78, 8.2, 10.55, n=5) + [drum(0, -4.83, 0.19, 0.17, 10.2, 11.45), drum(0, -4.83, 0.17, 0.33, 10.7, 10.9), drum(0, -4.83, 0.33, 0.17, 10.9, 11.1)]
                  + [p for f in ("+x", "-x") for p in windows(f, 1.3, (-4.83,), (1.2, 3.75, 6.4), 0.7, 1.1, 0.16)] + [p for h in (1.2, 3.75, 6.4) for p in opening("-z", 0, 6.15, 0.7, h, h + 1.1, frame=0.16)]
                  + stack(0, -1.4, 0.85, 0.85, 6.6, 8.65) + pots(0, -1.4, 2, 8.65, "z", 0.46)
                  + opening("+z", 0, 3.62, 1.05, 0.12, 2.0, leaf=True) + [box(-0.95, 0.95, 3.5, 4.3, -0.3, 0.14)]
                  + [box(sx * 1.0 - 0.17, sx * 1.0 + 0.17, 4.75, 5.09, -0.3, 2.45) for sx in (-1, 1)] + [prism("z", (3.6, 5.2), [(-1.3, 2.3), (1.3, 2.3), (1.3, 2.5), (0, 3.25), (-1.3, 2.5)])],
    },
    "trading-house-brick": {
        "leave": ALL,
        "solids": gable("x", 1.84, (-4.7, 4.7), 6.2, 7.95, over=0.3, end=0.2) + [box(-4.8, 4.8, -1.94, 1.94, -0.3, 0.3), box(-4.8, 4.8, -1.95, 1.95, 3.35, 3.6)]
                  + [p for x in (-4.3, 4.3) for p in stack(x, 0, 0.75, 1.15, 7.0, 8.95, 0.1) + pots(x, 0, 2, 8.95, "z", 0.5)]
                  + [box(sx * 4.55 - 0.28, sx * 4.55 + 0.28, sz * 1.7 - 0.27, sz * 1.7 + 0.27, h, h + 0.5) for sx in (-1, 1) for sz in (-1, 1) for h in (0.75, 1.75, 2.7, 4.05, 5.0)]
                  + [prism("z", (-2.05, 2.05), [(-1.35, -0.3), (1.35, -0.3), (1.35, 2.15), (0.65, 3.15), (-0.65, 3.15), (-1.35, 2.15)]), prism("z", (-3, 3), [(-1.05, 0), (1.05, 0), (1.05, 2.0), (0.45, 2.8), (-0.45, 2.8), (-1.05, 2.0)], cut=True)]      # the way through to the yard
                  + windows("+z", 1.84, (-3.1, 0, 3.1), (4.1,), 0.8, 1.35) + windows("-z", 1.84, (-3.1, 0, 3.1), (4.1,), 0.8, 1.35) + windows("-z", 1.84, (-3.1, 3.1), (1.1,), 0.8, 1.35)
                  + [p for f in ("+x", "-x") for p in windows(f, 4.7, (0,), (1.15, 4.1), 0.8, 1.35)]
                  + opening("+z", -3.1, 1.84, 0.9, 0.35, 2.4) + [box(-3.75, -2.45, 1.7, 2.25, -0.3, 0.42), box(-3.75, -2.45, 2.2, 2.6, -0.3, 0.22)]
                  + [box(2.0, 4.1, 1.6, 2.4, 0.95, 2.75), prism("x", (2.0, 4.1), [(1.7, 0.2), (1.9, 0.2), (2.4, 0.97), (1.7, 0.97)]), prism("x", (1.88, 4.22), [(1.7, 2.65), (2.52, 2.65), (2.52, 2.85), (1.7, 3.3)])]
                  + [box(x - 0.23, x + 0.23, 2.15, 3, h, h + 0.6, cut=True) for x in (2.45, 3.05, 3.65) for h in (1.15, 1.95)]                                          # the shop's bay window
                  + [box(0.95, 1.6, 2.75, 3.4, -0.3, 0.55)] + [p for x, z in ((2.05, 3.05), (2.65, 2.95), (2.35, 3.4)) for p in dome(x, z, 0.36, -0.1, 0.62, n=2)]
                  + [drum(4.75, 2.9, 0.19, 0.17, -0.3, 1.75), drum(4.75, 2.9, 0.42, 0.2, -0.3, 0.3), prism("z", (2.72, 3.08), [(4.65, 1.05), (4.85, 1.05), (5.4, 1.6), (5.4, 1.9), (4.1, 1.9), (4.1, 1.6)])],
    },
    "rail-depot-brick": {
        "leave": ALL, "shift": [0.3, 0],
        "solids": gable("z", 2.1, (-3.85, 3.85), 5.05, 6.8, over=0.34, end=0.22) + [box(-2.2, 2.2, -3.95, 3.95, -0.3, 0.32), box(-2.18, 2.18, -3.93, 3.93, 2.95, 3.15)] + [drum(0, -3.9 + 0.6 * i, 0.2, 0.17, 6.5, 7.15) for i in range(14)]
                  + [box(s * 2.1 - 0.13, s * 2.1 + 0.13, z - 0.18, z + 0.18, 0, 4.7) for s in (-1, 1) for z in (-3.65, 3.65)]
                  + opening("+z", 0, 3.85, 2.0, 0.0, 2.35, frame=0.26, deep=1.3, point=0.75) + [bar("z", (3.7, 4.02), 0, 5.3, 0.55), bar("z", (3.65, 4.6), 0, 5.3, 0.33, cut=True)]
                  + [box(-1.5, -1.15, 3.8, 4.85, -0.3, 2.35), box(1.3, 2.15, 3.8, 4.2, -0.3, 2.35)]
                  + [p for z in (-2.35, 0, 2.35) for p in opening("-x", z, 2.1, 0.75, 0.75, 1.75, frame=0.16, point=0.35)] + windows("-x", 2.1, (-2.8, -1.4, 0, 1.4, 2.8), (3.45,), 0.62, 0.7, 0.14)
                  + windows("-z", 3.85, (-0.9,), (1.2, 3.5), 0.8, 1.0)
                  + [drum(2.95, -4.45, 1.32, 1.28, -0.3, 5.2), drum(2.95, -4.45, 1.42, 1.42, -0.3, 0.3), drum(2.95, -4.45, 1.38, 1.38, 3.3, 3.55), drum(2.95, -4.45, 1.28, 1.55, 4.95, 5.25)]
                  + [drum(2.95, -4.45, 1.6 - 0.4 * i, 1.6 - 0.4 * (i + 1) - (0.0 if i < 3 else -0.12), 5.2 + 0.52 * i, 5.2 + 0.52 * (i + 1)) for i in range(4)] + [drum(2.95, -4.45, 0.18, 0.16, 7.0, 7.9)]
                  + windows("+x", 4.24, (-4.45,), (3.85,), 0.6, 0.8, 0.14, deep=0.35)
                  + [box(2.0, 4.0, -3.2, 3.7, -0.3, 0.48), prism("z", (-3.3, 3.8), [(2.0, 3.65), (2.0, 3.2), (4.15, 2.7), (4.15, 3.05)])] + [box(3.6, 3.94, z - 0.17, z + 0.17, 0.3, 3.0) for z in (-2.95, -0.75, 1.4, 3.5)]
                  + [prism("x", (3.6, 3.94), [(z - 0.1, 1.9), (z + 0.1, 1.9), (z + 0.75, 2.75), (z + 0.75, 2.95), (z - 0.75, 2.95), (z - 0.75, 2.75)]) for z in (-0.75, 1.4)]
                  + windows("+x", 2.1, (-1.8, 0.35, 2.4), (0.95,), 0.75, 1.1)
                  + [box(2.95, 3.35, 4.25, 4.65, -0.3, 3.45), prism("x", (2.97, 3.33), [(4.4, 2.35), (4.6, 2.35), (5.3, 3.05), (5.3, 3.4), (4.4, 3.4)])],          # the yard crane
    },
    "shrine-canopy": {
        "leave": ALL,
        "solids": [box(-r, r, -r, r, -0.3, h) for r, h in ((2.7, 0.28), (2.25, 0.56), (1.85, 0.84))]
                  + [p for sx in (-1, 1) for sz in (-1, 1) for p in (drum(sx * 1.35, sz * 1.35, 0.32, 0.26, 0.7, 3.3), drum(sx * 1.35, sz * 1.35, 0.42, 0.36, 0.7, 1.05), drum(sx * 1.35, sz * 1.35, 0.26, 0.42, 3.05, 3.3))]
                  + [drum(0, 0, 1.72, 1.76, 3.25, 3.6, sides=4), drum(0, 0, 1.76, 2.15, 3.55, 3.92, sides=4), drum(0, 0, 2.15, 2.15, 3.9, 4.15, sides=4), drum(0, 0, 1.7, 1.7, 4.1, 4.45, sides=4), drum(0, 0, 1.22, 1.22, 4.4, 4.75, sides=4), drum(0, 0, 0.74, 0.74, 4.7, 5.0, sides=4), drum(0, 0, 0.3, 0.27, 4.9, 5.35, sides=4)]
                  + [drum(0, 0, 1.2, 0.1, 3.2, 4.3, sides=4, cut=True)]                        # its ceiling rises to a point, so it prints with nothing under it
                  + [prism(ax, (sd * 1.35 - 0.2, sd * 1.35 + 0.2), [(e * 1.3, 2.45), (e * 0.45, 3.3), (e * 0.45, 3.5), (e * 1.3, 3.5)]) for ax in "xz" for sd in (-1, 1) for e in (-1, 1)]       # braces: less to bridge from column to column
                  + [drum(0, 0, 0.62, 0.58, 0.7, 1.6, sides=7), drum(0, 0, 0.58, 0.26, 1.6, 2.75, sides=7)]                                       # the standing stone
                  + [drum(0.1, 1.15, 0.34, 0.42, 0.7, 1.05), drum(0.1, 1.15, 0.2, 0.26, 0.9, 1.3, cut=True)],
    },
    "cathedral-stone": {                                       # four hexes; 1 m of the model is under 1 mm here, so windows are hollows and the flying buttresses are solid fins
        "leave": ALL,
        "solids": gable("z", 3.6, (-10.0, 13.9), 10.3, 15.5, over=0.45, end=0.0, n=5)                                                                       # nave and choir
                  + [drum(0, -10, 3.6, 3.6, -0.3, 10.2), drum(0, -10, 4.1, 0.5, 9.95, 15.4), drum(0, -10, 0.42, 0.2, 15.0, 17.0)]                                                                              # its round end
                  + [p for s in (-1, 1) for p in (box(*sorted((s * 3, s * 7.4)), -10, 10, -0.3, 4.5), prism("z", (-10, 10), [(s * 3, 4.2), (s * 7.75, 4.2), (s * 7.75, 4.65), (s * 3.4, 7.0), (s * 3, 7.0)]))]                      # aisles
                  + [drum(0, -10, 7.4, 7.4, -0.3, 4.4), drum(0, -10, 7.75, 7.75, 4.2, 4.65), drum(0, -10, 7.75, 3.4, 4.65, 7.0)]                                        # the walk round the back
                  + [p for x, z in ((0, -17.0), (-6.1, -14.2), (6.1, -14.2)) for p in (drum(x, z, 1.75, 1.75, -0.3, 3.2, sides=8), drum(x, z, 2.0, 0.25, 3.0, 5.3, sides=8))]      # chapels
                  + gable("x", 3.35, (-12.1, 12.1), 10.4, 15.4, over=0.4, end=0.25, n=5, at=-3.5)                                                                                              # transepts
                  + [p for s in (-1, 1) for z in (-6.85, -0.15) for p in pinnacle(s * 12.0, z, 0.55, -0.3, 11.0, 13.0)]
                  + [slot(f, -3.5 + e * 0.95, 12.1, 0.95, 1.8, 6.0, 0.8) for f in ("+x", "-x") for e in (-1, 1)] + [bar("x", sorted((s * 11.5, s * 13)), -3.5, 9.3, 1.25, cut=True) for s in (-1, 1)]
                  + [p for s in (-1, 1) for p in (box(*sorted((s * 11.4, s * 12.0)), -3.68, -3.32, 8, 10.6), box(*sorted((s * 11.4, s * 12.0)), -4.8, -2.2, 9.12, 9.48))]
                  + [slot(f, s * 9.7, w, 0.95, 1.8, 6.0, 0.8) for s in (-1, 1) for f, w in (("+z", -0.15), ("-z", 6.85))]
                  + [box(-2.05, 2.05, -5.55, -1.45, 8, 19.0), box(-2.3, 2.3, -5.8, -1.2, 18.6, 19.1), spire(0, -3.5, 1.9, 19.1, 27.6)] + [p for x in (-1.85, 1.85) for z in (-5.35, -1.65) for p in pinnacle(x, z, 0.42, 18.8, 19.7, 21.4)]
                  + [slot(f, a + e * 0.75, w, 0.8, 16.2, 17.6, 0.6) for f, a, w in (("+z", 0, -1.45), ("-z", 0, 5.55), ("+x", -3.5, 2.05), ("-x", -3.5, 2.05)) for e in (-1, 1)]                                                       # the crossing tower
                  + [p for s in (-1, 1) for z in (3.2, 6.4) for p in [prism("z", (z - 0.4, z + 0.4), [(s * 3, -0.3), (s * 7.9, -0.3), (s * 7.9, 8.3), (s * 3.4, 9.5), (s * 3, 9.5)])] + pinnacle(s * 7.4, z, 0.5, 8, 9.2, 11.2)]
                  + [p for d in (-90, -57, -20, 20, 57, 90) for p in [spoke((0, -10), d, 0.8, [(3, -0.3), (7.9, -0.3), (7.9, 7.4), (3.4, 9.5), (3, 9.5)])]
                     + pinnacle(7.4 * math.sin(math.radians(d)), -10 - 7.4 * math.cos(math.radians(d)), 0.5, 6.8, 8.4, 10.4)]                                                                          # buttresses
                  + [slot(f, z, 7.4, 0.95, 1.3, 3.0, 0.7) for f in ("+x", "-x") for z in (1.5, 4.8, 7.9, -8.5)] + [slot(f, z, 3.6, 0.95, 7.5, 8.9, 0.6) for f in ("+x", "-x") for z in (1.5, 4.8, 7.9, -8.5)]
                  + [spoke((0, -10), d, 0.95, [(r, h0), (r + 2, h0), (r + 2, h1), (r, h1)], cut=True) for d in (-38, 0, 38) for r, h0, h1 in ((3.1, 7.6, 9.3),)] + [spoke((0, -10), d, 0.95, [(6.9, 1.3), (8.5, 1.3), (8.5, 3.5), (6.9, 3.5)], cut=True) for d in (-74, 74)]
                  + [slot("-z", 0, 18.75, 0.85, 1.0, 2.0, 0.5)]
                  + [p for s in (-1, 1) for p in [box(s * 4.85 - 2.5, s * 4.85 + 2.5, 9.35, 14.4, -0.3, 19.6), box(s * 4.85 - 2.7, s * 4.85 + 2.7, 9.15, 14.6, 19.3, 20.0), spire(s * 4.85, 11.88, 2.1, 20.0, 31.0)]
                     + [box(s * 4.85 + e * 2.3 - 0.45, s * 4.85 + e * 2.3 + 0.45, 11.88 + g * 2.35 - 0.45, 11.88 + g * 2.35 + 0.45, -0.3, 19.6) for e in (-1, 1) for g in (-1, 1)]
                     + [box(s * 4.85 - 2.62, s * 4.85 + 2.62, 9.23, 14.52, h, h + 0.45) for h in (6.1, 13.0)]
                     + [q for e in (-1, 1) for g in (-1, 1) for q in pinnacle(s * 4.85 + e * 2.15, 11.88 + g * 2.15, 0.5, 19.8, 20.9, 22.9)]]                                                                                     # the two west towers
                  + [slot(f, a + e * 0.85, w, 0.9, h0, h1, 0.8, deep=0.6) for s in (-1, 1) for f, a, w in (("+z", s * 4.85, 14.4), ("-z", s * 4.85, -9.35), ("+x" if s > 0 else "-x", 11.88, 7.35), ("-x" if s > 0 else "+x", 11.88, -2.35))
                     for h0, h1 in ((7.4, 9.0), (10.2, 11.8), (14.2, 17.6)) for e in (-1, 1) if not (h0 < 14 and (f == "-z" or w < 0))] + [slot(f, a, w, 1.0, 1.6, 4.6, 0.8, deep=0.6) for s in (-1, 1) for f, a, w in (("+z", s * 4.85, 14.4), ("+x" if s > 0 else "-x", 11.88, 7.35))]
                  + [prism("z", (13.0, 14.35), [(-2.4, -0.3), (2.4, -0.3), (2.4, 13.0), (0, 15.9), (-2.4, 13.0)]), prism("z", (13.9, 14.95), [(-2.3, -0.3), (2.3, -0.3), (2.3, 4.0), (0, 7.0), (-2.3, 4.0)])]
                  + [slot("+z", 0, 14.95, 3.2, 0.0, 3.3, 1.9, deep=0.5), slot("+z", 0, 14.95, 2.1, 0.0, 3.0, 1.3, deep=1.1), box(-0.3, 0.3, 13.7, 14.5, -0.3, 4.4)]                                                               # the west door
                  + [bar("z", (13.8, 15.2), 0, 9.6, 1.75, cut=True), bar("z", (13.4, 14.3), 0, 9.6, 0.5)] + [p for p in (box(-0.2, 0.2, 13.4, 14.25, 7.8, 11.4), box(-1.8, 1.8, 13.4, 14.25, 9.4, 9.8))] + [box(-3.2, 3.2, 14.5, 15.5, -0.3, 0.25)],
    },
    # ---------------------------------------------------------------- the University and the Library
    "university-stone": {"leave": ALL, "solids": university()},
    "library-stone": {"leave": ALL, "solids": library()},
}
