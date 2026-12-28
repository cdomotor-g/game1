"""The University and the Library as prints (docs/models/college/), each one solid piece on its own tile's three hexes.

    blender --background --python tools/blender/college_print.py -- university|library [--voxel 0.1] [--out PATH] [--report PATH]

Their records wait in data/college.json (they are switched off), and `build-models.mjs --print-base` reads them from there. Everything else is
print_solid.py: this file only holds their plain shapes (print_plain.py says what the helpers draw; 1 m of the model is about 1 mm here, so
windows are hollows with no frame). When the two go live, the shapes belong in print_plain.py's PLAIN and the files in docs/models/buildings/.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import print_solid as PS                                                                    # noqa: E402
from print_plain import ALL, bar, box, dome, drum, gable, opening, pinnacle, pots, prism, slot, spire, spoke     # noqa: E402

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


SHAPES = {"university": university, "library": library}
for bid, make in SHAPES.items():
    PS.OVERRIDES[bid + "-stone"] = {"leave": ALL, "solids": make()}

if __name__ == "__main__":
    PS.main()
