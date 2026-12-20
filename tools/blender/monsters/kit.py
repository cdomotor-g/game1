"""Shared bmesh primitives for the monsters built on a bare skeleton (the Barrow Troll, the Ash Drake): elliptical tubes along a bone
chain, ellipsoids, surfaces of revolution. Every one writes faces into a bmesh `bm` with the int face layer `cl` set to `cat`, and
returns what it made so the caller can skin it.  Facing Blender -Y, Z up.
"""
import math

from mathutils import Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def lerp(a, b, t):
    return a + (b - a) * t


def _face(bm, cl, cat, vs, centre=None, outward=True, smooth=True):
    vs = list(dict.fromkeys(vs))
    if len(vs) < 3:
        return None
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    f[cl] = cat
    f.smooth = smooth
    if centre is not None:
        f.normal_update()
        c = f.calc_center_median()
        ref = centre(c) if callable(centre) else centre
        if (f.normal.dot(c - ref) < 0) == outward:
            f.normal_flip()
    return f


def nearest_on_path(path, q):
    best, bd = path[0], 1e18
    for a, b in zip(path, path[1:]):
        ab = b - a
        t = clamp((q - a).dot(ab) / max(ab.length_squared, 1e-12))
        p = a + ab * t
        d = (q - p).length_squared
        if d < bd:
            best, bd = p, d
    return best


def smooth_path(pts, per=2):
    """Catmull-Rom through the points, `per` new points between each pair."""
    pts = [Vector(p) for p in pts]
    if len(pts) < 3 or per < 1:
        return pts
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


class Tube:
    """An elliptical tube along a path: rx across (along u), ry through (along v); radii are per point."""

    def __init__(self, bm, cl, cat, pts, rx, ry=None, sides=8, caps=(False, False), up=X, smooth=True, per=0):
        pts = [Vector(p) for p in pts]
        rx = list(rx)
        ry = list(ry) if ry is not None else list(rx)
        if per:
            n = len(pts)
            sp = smooth_path(pts, per)
            idx = [i / (n - 1) * (len(sp) - 1) for i in range(n)]

            def interp(arr):
                out = []
                for j in range(len(sp)):
                    f = j / (len(sp) - 1) * (n - 1)
                    i0 = min(n - 2, int(f))
                    out.append(lerp(arr[i0], arr[i0 + 1], f - i0))
                return out
            rx, ry, pts = interp(rx), interp(ry), sp
        self.pts, self.rx, self.ry, self.sides = pts, rx, ry, sides
        self.axes, rings = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = up if abs(d.dot(up)) < 0.9 else (Y if abs(d.y) < 0.9 else X)
            u = (a - d * a.dot(d)).normalized()
            v = d.cross(u).normalized()
            self.axes.append((u, v))
            rings.append([bm.verts.new(p + u * math.cos(2 * math.pi * k / sides) * rx[i] + v * math.sin(2 * math.pi * k / sides) * ry[i]) for k in range(sides)])
        self.rings = rings
        self.faces = []
        cen = lambda c: nearest_on_path(pts, c)
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(sides):
                f = _face(bm, cl, cat, [r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]], cen, smooth=smooth)
                if f:
                    self.faces.append(f)
        for cap, ring, p, sg in ((caps[0], rings[0], pts[0], -1), (caps[1], rings[-1], pts[-1], 1)):
            if cap:
                c = bm.verts.new(p)
                d = (pts[-1] - pts[0]).normalized() * sg
                self.rings.append([c])
                for k in range(sides):
                    f = _face(bm, cl, cat, [ring[k], ring[(k + 1) % sides], c], smooth=smooth)
                    if f:
                        f.normal_update()
                        if f.normal.dot(d) < 0:
                            f.normal_flip()
                        self.faces.append(f)
        self.verts = list(dict.fromkeys(v for r in self.rings for v in r))

    def at(self, t, ang, grow=0.0):
        """A point on the surface at fraction t along the path and angle ang round it, and its outward normal."""
        f = clamp(t) * (len(self.pts) - 1)
        i = min(len(self.pts) - 2, int(f))
        s = f - i
        p = self.pts[i].lerp(self.pts[i + 1], s)
        u = self.axes[i][0].lerp(self.axes[i + 1][0], s).normalized()
        v = self.axes[i][1].lerp(self.axes[i + 1][1], s).normalized()
        rx, ry = lerp(self.rx[i], self.rx[i + 1], s), lerp(self.ry[i], self.ry[i + 1], s)
        c, sn = math.cos(ang), math.sin(ang)
        n = (u * c / max(rx, 1e-4) + v * sn / max(ry, 1e-4)).normalized()
        return p + u * c * rx + v * sn * ry + n * grow, n


def ellipsoid(bm, cl, cat, c, radii, frame=None, seg=8, rings=4, smooth=True):
    """An ellipsoid: radii along the frame's (x, y, z) axes (default the world's), `rings` bands of latitude, `seg` round."""
    c = Vector(c)
    ex, ey, ez = frame if frame else (X, Y, Z)
    rx, ry, rz = radii
    rows = [[bm.verts.new(c - ez * rz)] * seg]
    for r in range(1, rings):
        lat = -math.pi / 2 + math.pi * r / rings
        ring = [bm.verts.new(c + ex * rx * math.cos(lat) * math.cos(2 * math.pi * k / seg) + ey * ry * math.cos(lat) * math.sin(2 * math.pi * k / seg) + ez * rz * math.sin(lat))
                for k in range(seg)]
        rows.append(ring)
    rows.append([bm.verts.new(c + ez * rz)] * seg)
    faces = []
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            f = _face(bm, cl, cat, [r0[k], r0[j], r1[j], r1[k]], c, smooth=smooth)
            if f:
                faces.append(f)
    verts = list(dict.fromkeys(v for r in rows for v in r))
    return verts, faces


def lathe(bm, cl, cat, org, w, u, rows, sides=8, caps=(False, False), smooth=True, rot=0.0):
    """A surface of revolution about org + w*t; each row (t, rx, ry); a row of zero radius is a point."""
    org, w, u = Vector(org), Vector(w).normalized(), Vector(u)
    u = (u - w * u.dot(w)).normalized()
    v = w.cross(u)
    ring = []
    for t, rx, ry in rows:
        if rx < 1e-6 and ry < 1e-6:
            ring.append([bm.verts.new(org + w * t)] * sides)
        else:
            ring.append([bm.verts.new(org + w * t + u * rx * math.cos(rot + 2 * math.pi * k / sides) + v * ry * math.sin(rot + 2 * math.pi * k / sides)) for k in range(sides)])
    faces = []
    cen = lambda c: org + w * (c - org).dot(w)
    for r0, r1 in zip(ring, ring[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            f = _face(bm, cl, cat, [r0[k], r0[j], r1[j], r1[k]], cen, smooth=smooth)
            if f:
                faces.append(f)
    for cap, r, sg, row in ((caps[0], ring[0], -1, rows[0]), (caps[1], ring[-1], 1, rows[-1])):
        if cap and r[0] is not r[1]:
            c = bm.verts.new(org + w * row[0])
            for k in range(sides):
                f = _face(bm, cl, cat, [r[k], r[(k + 1) % sides], c], smooth=smooth)
                if f:
                    f.normal_update()
                    if f.normal.dot(w * sg) < 0:
                        f.normal_flip()
                    faces.append(f)
    verts = list(dict.fromkeys(v for r in ring for v in r))
    return verts, faces


def dome(bm, cl, cat, p, n, R, h, seg=6, sink=0.3, smooth=True, elong=1.0, rot=0.0):
    """A low rounded bump of radius R and height h standing on a surface at p along the normal n, its rim sunk a little."""
    p = Vector(p)
    n = Vector(n).normalized()
    t = n.cross(Z if abs(n.z) < 0.9 else X).normalized()
    b = n.cross(t).normalized()
    c, s = math.cos(rot), math.sin(rot)
    t, b = t * c + b * s, b * c - t * s
    ring0 = [bm.verts.new(p + n * (-h * sink) + t * math.cos(2 * math.pi * k / seg) * R * elong + b * math.sin(2 * math.pi * k / seg) * R) for k in range(seg)]
    ring1 = [bm.verts.new(p + n * (h * 0.62) + t * math.cos(2 * math.pi * k / seg) * R * 0.66 * elong + b * math.sin(2 * math.pi * k / seg) * R * 0.66) for k in range(seg)]
    crown = bm.verts.new(p + n * h)
    faces = []
    for k in range(seg):
        j = (k + 1) % seg
        for vs in ([ring0[k], ring0[j], ring1[j], ring1[k]], [ring1[k], ring1[j], crown]):
            f = _face(bm, cl, cat, vs, p - n * R, smooth=smooth)
            if f:
                faces.append(f)
    return ring0 + ring1 + [crown], faces
