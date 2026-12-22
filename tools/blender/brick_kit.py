"""Shared pieces for the brick buildings of batch 12 (the steelworks and the rail depot): a wall-plane `put`, arched and round windows
with a ring of brick, and a brick arch for a door or an opening. Everything is built from boxes so each model stays one mesh.

A wall is named by its axis: `ax` "y" is a long wall (the plane y = s * HD, `u` runs along x), `ax` "x" is a gable wall (the plane
x = s * HW, `u` runs along y). `n` is how far a piece stands out from the plane.
"""
import math

from mathutils import Matrix

import common as C  # noqa: F401


class Walls:
    def __init__(self, HW, HD):
        self.HW, self.HD = HW, HD

    def put(self, B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
        if ax == "y":
            return B.box(tile, (u + du, s * (self.HD + n), zz), (a, th, hh), **kw)
        return B.box(tile, (s * (self.HW + n), u + du, zz), (th, a, hh), **kw)

    def _rot(self, ax, a):
        """Turn a box standing at angle `a` round an arch so its local z points away from the centre."""
        return Matrix.Rotation(math.pi / 2 - a, 3, "Y") if ax == "y" else Matrix.Rotation(a - math.pi / 2, 3, "X")

    def arch_ring(self, B, ax, s, u, zs, R, thick, tile, n=9, depth=0.14, out=0.05, ref=0.5, a0=0.0, a1=math.pi, ends=False):
        """Voussoirs round a (half) circle of inner radius R centred at (u, zs): a brick arch ring."""
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            rc = R + thick / 2
            chord = rc * (a1 - a0) / n * 0.96
            self.put(B, ax, s, u, tile, out, chord, depth, thick, zs + rc * math.sin(a), du=rc * math.cos(a), rotm=self._rot(ax, a), ref=ref)

    def arched_window(self, B, ax, s, u, zc, w, h, brick="brick", glass="sw0", sill="stone", frame="wood", bars=True, ring=0.14):
        """A tall round-headed window: dark glass in a frame with a bar or two, a ring of brick over it and a stone sill. `zc` is the middle
        of the opening, `h` its whole height."""
        R = w / 2
        z_bot, z_spring = zc - h / 2, zc + h / 2 - R
        rect_h = z_spring - z_bot
        self.put(B, ax, s, u, glass, 0.012, w, 0.02, rect_h, z_bot + rect_h / 2)
        slats = 5
        for k in range(slats):
            x = -R + (k + 0.5) * w / slats
            top = math.sqrt(max(0.0, R * R - x * x))
            self.put(B, ax, s, u, glass, 0.012, w / slats + 0.004, 0.02, top, z_spring + top / 2, du=x)
        if bars:
            self.put(B, ax, s, u, frame, 0.03, 0.035, 0.03, h - 0.02, zc)
            self.put(B, ax, s, u, frame, 0.03, w, 0.03, 0.035, z_bot + rect_h * 0.55)
        self.arch_ring(B, ax, s, u, z_spring, R, ring, brick, n=7, depth=0.12, out=0.04)
        for sd in (-1, 1):
            self.put(B, ax, s, u, brick, 0.04, ring, 0.12, rect_h + 0.02, z_bot + rect_h / 2, du=sd * (R + ring / 2), ref=0.5)
        self.put(B, ax, s, u, sill, 0.06, w + 0.3, 0.14, 0.09, z_bot - 0.045, bevel=0.01, ref=0.5)

    def round_window(self, B, ax, s, u, zc, r, brick="brick", glass="sw0", frame="wood", ring=0.15):
        """A round window high in a gable: a ring of brick, dark glass and a cross of bars."""
        if ax == "y":
            C.frustum(B, glass, (u, s * (self.HD + 0.005), zc), (u, s * (self.HD + 0.02), zc), r, r, n=18)
        else:
            C.frustum(B, glass, (s * (self.HW + 0.005), u, zc), (s * (self.HW + 0.02), u, zc), r, r, n=18)
        self.arch_ring(B, ax, s, u, zc, r, ring, brick, n=14, depth=0.12, out=0.04, a0=0.0, a1=2 * math.pi)
        self.put(B, ax, s, u, frame, 0.03, 0.035, 0.03, 2 * r, zc)
        self.put(B, ax, s, u, frame, 0.03, 2 * r, 0.03, 0.035, zc)

    def plank_door(self, B, ax, s, u, zb, w, rect_h, tile="wood", strap="sw1", planks=None, straps=3, leaves=True):
        """A round-headed door of upright planks (a pair of leaves with a centre gap) with iron straps and ring handles. The door's
        width is `w`, its square part `rect_h` tall, topped by a half circle of the same width."""
        R = w / 2
        planks = planks or max(4, round(w / 0.2))
        pw = w / planks
        for k in range(planks):
            x = -R + (k + 0.5) * pw
            top = rect_h + math.sqrt(max(0.0, R * R - x * x)) * 0.98
            self.put(B, ax, s, u, tile, 0.03, pw - 0.012, 0.06, top, zb + top / 2, du=x, bevel=0.004, ref=0.7)
        for k in range(straps):
            z = zb + rect_h * (0.18 + 0.64 * k / max(1, straps - 1))
            for sd in (-1, 1) if leaves else (0,):
                self.put(B, ax, s, u, strap, 0.075, R - 0.14, 0.025, 0.07, z, du=sd * R / 2 if leaves else 0.0)
        if leaves:
            self.put(B, ax, s, u, "sw0", 0.062, 0.018, 0.06, rect_h + R * 0.95, zb + (rect_h + R * 0.95) / 2)
            for sd in (-1, 1):
                self.put(B, ax, s, u, strap, 0.09, 0.07, 0.03, 0.07, zb + rect_h * 0.45, du=sd * 0.14)
