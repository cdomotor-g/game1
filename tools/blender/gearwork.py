"""Gears, and the small brass bird, in real shapes: shared by the abandoned castle (build_clockwork.py) and the bird that comes home (build_clockbird.py).

Every gear has one `m` (its module): a gear of T teeth has a pitch circle of radius m x T / 2, so two of them mesh when their middles are
m x (T1 + T2) / 2 apart. docs/js/clockwork.js works to the same rule, so what turns on the screen is what would turn in brass.
Frames are castle_kit.at's: x along the wall, z up, -y out into the room.
"""
import math

from mathutils import Matrix, Vector

import common as C
import round_kit as K
import build_observatory_interior as oi


def outline(T, m, phase=0.0):
    """The teeth, corner by corner: [(x, z)], a tooth's middle at angle `phase`."""
    r, tip, root = m * T / 2, m * T / 2 + m * .92, m * T / 2 - m * 1.12
    step, out = 2 * math.pi / T, []
    for i in range(T):
        a = phase + i * step
        for d, q in ((-.36, root), (-.25, r), (-.13, tip), (.13, tip), (.25, r), (.36, root)):
            out.append((q * math.cos(a + d * step), q * math.sin(a + d * step)))
    return out


def gear(B, tile, at, T, m, thick=.05, phase=0.0, spokes=5, hub=None, back=True, pin=True):
    """One gear, its front face `thick` out from the frame `at`. Big ones have spokes."""
    pts, r = outline(T, m, phase), m * T / 2
    rim = r - m * 2.6
    hub = hub or max(m * 1.6, r * .20)
    open_ = spokes and rim > hub * 1.9
    with K.placed(B, at):
        put = lambda ps, want: B.assign([B.quad([B.bm.verts.new(p) for p in ps], want)], tile, ref=.9)                     # noqa: E731
        n = len(pts)
        ins = [((rim if open_ else hub * .5) * math.cos(math.atan2(z, x)), (rim if open_ else hub * .5) * math.sin(math.atan2(z, x))) for x, z in pts]
        for i in range(n):
            a, b, c, d = pts[i], pts[(i + 1) % n], ins[(i + 1) % n], ins[i]
            put([(a[0], -thick, a[1]), (b[0], -thick, b[1]), (c[0], -thick, c[1]), (d[0], -thick, d[1])], (0, -1, 0))
            if back:
                put([(a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0, c[1]), (d[0], 0, d[1])], (0, 1, 0))
            out = Vector((b[1] - a[1], 0, a[0] - b[0]))
            out = out if out.dot(Vector((a[0], 0, a[1]))) > 0 or abs(out.dot(Vector((a[0], 0, a[1])))) < 1e-6 else -out
            put([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], -thick, b[1]), (a[0], -thick, a[1])], tuple(out))
            if open_:
                put([(c[0], 0, c[1]), (d[0], 0, d[1]), (d[0], -thick, d[1]), (c[0], -thick, c[1])], (-c[0], 0, -c[1]))
        if open_:
            for i in range(spokes):
                a = phase + 2 * math.pi * i / spokes
                B.beam((hub * .6 * math.cos(a), -thick * .5, hub * .6 * math.sin(a)), (rim * 1.01 * math.cos(a), -thick * .5, rim * 1.01 * math.sin(a)), thick * .8, max(m * 1.1, r * .10), tile=tile, bevel=0)
        C.frustum(B, tile, (0, 0, 0), (0, -thick * 1.5, 0), hub, hub * .92, n=16, ref=.6)
        if pin:
            C.frustum(B, "sw1", (0, -thick * 1.5, 0), (0, -thick * 2.1, 0), hub * .42, hub * .36, n=8)


def bird(B, M, body="gold", wing="steel", s=1.0, wings=True, key=True):
    """A little clockwork bird, about 30 cm from beak to tail at s = 1, standing on the frame's floor and looking -y."""
    R = Matrix.Rotation
    with K.placed(B, M @ Matrix.Scale(s, 4)):
        C.sphere(B, body, (0, .01, .150), (.062, .092, .066), seg=16, rings=10, ref=.5)
        C.sphere(B, body, (0, -.075, .226), (.046, .050, .046), seg=14, rings=9, ref=.5)
        oi.torus(B, wing, (0, -.050, .192), (0, -.5, 1), .038, .007, n=18, m=6)                        # its collar
        C.frustum(B, wing, (0, -.118, .224), (0, -.165, .214), .016, .002, n=8, ref=.3)               # the beak
        for q in (-1, 1):
            oi.torus(B, wing, (q * .034, -.104, .238), (q * .7, -.6, .1), .013, .0035, n=12, m=5)
            oi.ball(B, "sw0", (q * .034, -.104, .238), .0115, seg=8, rings=6)
            B.beam((q * .024, .0, .095), (q * .026, -.012, .045), .009, .009, tile=wing, bevel=0)     # legs, with a knee
            B.beam((q * .026, -.012, .045), (q * .026, .002, .006), .008, .008, tile=wing, bevel=0)
            for a in (-.5, 0, .5):
                B.beam((q * .026, .002, .005), (q * .026 + .034 * math.sin(a), .002 - .034 * math.cos(a), .004), .007, .007, tile=wing, bevel=0)
            B.beam((q * .026, .002, .005), (q * .026, .026, .004), .007, .007, tile=wing, bevel=0)
        for i in range(5):                                                                            # tail: five plates, fanned
            a = (i - 2) * .17
            B.box(wing if i % 2 else body, (.055 * math.sin(a) * 1.9, .135, .150 + .012 * abs(i - 2)), (.024, .125, .005), rotm=R(-a, 3, "Z") @ R(.20, 3, "X"), ref=.4)
        for i in range(3):                                                                            # a crest of wire
            B.beam((0, -.070 + .012 * i, .266), (0, -.050 + .024 * i, .300 - .005 * i), .004, .004, tile=wing, bevel=0)
        gear(B, wing, Matrix.Translation((0, -.083, .150)) @ R(-.25, 4, "X"), 12, .0052, thick=.006, spokes=0)        # the works show at its breast
        gear(B, body, Matrix.Translation((.030, -.070, .172)) @ R(.5, 4, "Z") @ R(-.15, 4, "X"), 8, .0052, thick=.006, spokes=0)
        if wings:
            for q in (-1, 1):
                plume(B, q, wing, body)
        if key:
            winder(B, wing)


def plume(B, q, a="steel", b="gold", at=(0, 0, 0)):
    """One wing, folded against its side: three rows of plates. Its shoulder is at (q x .060, -.030, .185)."""
    for i, (y, z, L, w) in enumerate(((-.020, .186, .060, .034), (.010, .176, .090, .030), (.040, .164, .110, .026), (.065, .152, .110, .020))):
        B.box(a if i % 2 else b, (q * (.064 - .004 * i) + at[0], y + L * .28 + at[1], z - .010 + at[2]), (.007, L, w), rotm=Matrix.Rotation(-.22, 3, "X") @ Matrix.Rotation(q * .10, 3, "Z"), ref=.4)
    oi.ball(B, a, (q * .066 + at[0], -.030 + at[1], .186 + at[2]), .012, seg=8, rings=6)


def winder(B, tile="steel", at=(0, 0, 0)):
    """The key in its back. It turns about the line from (0, .020, .205) straight up."""
    x, y, z = at
    oi.rod(B, tile, (x, y + .020, z + .205), (x, y + .020, z + .250), .006, n=8)
    for q in (-1, 1):
        oi.torus(B, tile, (x + q * .020, y + .020, z + .262), (0, 1, 0), .017, .0045, n=14, m=5)
