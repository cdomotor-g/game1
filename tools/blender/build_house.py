"""Medieval timber-frame house with a thatched roof, built from code.

Run headless (see README.md):

    blender --background --python tools/blender/build_house.py -- [--out PATH] [--check]

Everything is plain geometry and flat-colour materials. No textures and no UVs,
on purpose: the game paints its own surfaces onto sculpted models (CLAUDE.md,
"Never give a model texture files"). Units are metres, the model stands on
Z=0 (Blender) centred on its footprint, and its door faces Blender -Y, which is
+Z in the glTF the exporter writes (the front of a glTF model).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- parameters
W = 5.0          # length along X (the ridge runs this way)
D = 4.0          # depth along Y
WALL_H = 2.4     # eave height
ROOF_RISE = 1.9  # eave to ridge
EAVE = 0.55      # roof overhang past the walls, front and back
GABLE = 0.35     # roof overhang past the gable ends
BEAM = 0.14      # timber section
BEAM_OUT = 0.05  # how far timber stands proud of the plaster
STUD_GAP = 1.25  # target spacing of studs

PALETTE = {  # name -> (r, g, b) in sRGB; flat colours only
    "plaster": (0.80, 0.74, 0.60),
    "timber": (0.27, 0.17, 0.09),
    "thatch": (0.66, 0.52, 0.24),
    "dark": (0.07, 0.05, 0.04),
    "stone": (0.46, 0.45, 0.42),
}

DEFAULT_OUT = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "docs", "world", "models", "buildings", "house-timber-thatch.glb"))


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


class Builder:
    """Collects boxes and prisms per material into bmeshes."""

    def __init__(self):
        self.meshes = {name: bmesh.new() for name in PALETTE}

    def box(self, mat, centre, size, rot_z=0.0, rot_y=0.0):
        bm = self.meshes[mat]
        m = Matrix.Translation(Vector(centre))
        if rot_z:
            m = m @ Matrix.Rotation(rot_z, 4, "Z")
        if rot_y:
            m = m @ Matrix.Rotation(rot_y, 4, "Y")
        m = m @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    def gable_prism(self, mat, half_w, z0, rise, length, x_mid=0.0):
        """Triangular prism: base width 2*half_w at height z0, apex `rise` above."""
        bm = self.meshes[mat]
        x0, x1 = x_mid - length / 2, x_mid + length / 2
        prof = [(-half_w, z0), (half_w, z0), (0.0, z0 + rise)]
        a = [bm.verts.new((x0, y, z)) for y, z in prof]
        b = [bm.verts.new((x1, y, z)) for y, z in prof]
        bm.faces.new(a[::-1])          # -X cap
        bm.faces.new(b)                # +X cap
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((a[i], a[j], b[j], b[i]))


def build():
    b = Builder()
    hw, hd = W / 2, D / 2
    t = BEAM
    po = BEAM_OUT

    # plaster core, a little smaller than the frame so timber stands proud
    b.box("plaster", (0, 0, WALL_H / 2), (W - t, D - t, WALL_H))
    # gable-end triangles of plaster (under the roof, seen through the eaves)
    b.gable_prism("plaster", hd - t / 2, WALL_H, ROOF_RISE * (hd / (hd + EAVE)), W - t)

    # stone footing
    b.box("stone", (0, 0, 0.15), (W + 0.12, D + 0.12, 0.30))

    # ---- timber frame on all four walls
    z_sill, z_top = 0.30 + t / 2, WALL_H - t / 2
    z_mid = WALL_H * 0.55
    for sy in (-1, 1):  # long walls, front and back
        size_y = t / 2 + po
        yy = sy * (hd - t / 2 + po / 2 + 0.0)
        b.box("timber", (0, yy, z_sill), (W + t, size_y, t))          # sill
        b.box("timber", (0, yy, z_top), (W + t, size_y, t))           # top plate
        b.box("timber", (0, yy, z_mid), (W, size_y, t * 0.8))         # mid rail
        n = max(2, round(W / STUD_GAP))
        for i in range(n + 1):
            x = -hw + W * i / n
            b.box("timber", (x, yy, WALL_H / 2 + 0.15), (t, size_y, WALL_H - 0.3))
        # diagonal braces in the two end bays, leaning toward the corners
        bay = W / n
        h = z_top - z_sill - t
        ang = math.atan2(h, bay)
        ln = math.hypot(bay, h) - t
        for sx in (-1, 1):
            b.box("timber", (sx * (hw - bay / 2), yy, (z_top + z_sill) / 2),
                  (ln, size_y * 0.9, t * 0.7), rot_y=sx * ang)
    for sx in (-1, 1):  # gable walls: sill, plate, three posts
        xx = sx * (hw - t / 2 + po / 2)
        size_x = t / 2 + po
        b.box("timber", (xx, 0, z_sill), (size_x, D + t, t))
        b.box("timber", (xx, 0, z_top), (size_x, D + t, t))
        for y in (-hd, 0.0, hd):
            b.box("timber", (xx, y, WALL_H / 2 + 0.15), (size_x, t, WALL_H - 0.3))

    # ---- door and windows on the front (-Y) wall, set into the frame
    yf = -hd - po / 2
    b.box("dark", (0.0, -hd - 0.02, 0.30 + 0.9), (0.85, 0.06, 1.8))                # door
    b.box("timber", (0.0, yf, 0.30 + 1.84), (1.05, 0.12, 0.12))                   # lintel
    for sx in (-1, 1):
        b.box("timber", (sx * 0.5, yf, 0.30 + 0.9), (0.10, 0.12, 1.8))            # jambs
        b.box("dark", (sx * 1.55, -hd - 0.02, 1.35), (0.5, 0.06, 0.55))           # window
        b.box("timber", (sx * 1.55, yf, 1.35 + 0.33), (0.62, 0.12, 0.08))         # sill/head
        b.box("timber", (sx * 1.55, yf, 1.35 - 0.33), (0.62, 0.12, 0.08))
    # a window on the back wall too
    b.box("dark", (0.0, hd + 0.02, 1.35), (0.5, 0.06, 0.55))

    # ---- chimney on the +X gable end, stone, through the thatch
    b.box("stone", (hw + 0.05, 0.0, (WALL_H + ROOF_RISE + 0.5) / 2), (0.6, 0.7, WALL_H + ROOF_RISE + 0.5))

    # ---- thatch: a thick gabled prism with overhang, plus a ridge roll
    roof_hw = hd + EAVE
    slope = ROOF_RISE / hd                  # same pitch as the plaster gable
    roof_rise = roof_hw * slope
    z0 = WALL_H - 0.08
    b.gable_prism("thatch", roof_hw, z0, roof_rise, W + 2 * GABLE)
    b.box("thatch", (0.0, 0.0, z0 + roof_rise + 0.02), (W + 2 * GABLE + 0.1, 0.34, 0.2))

    return b


def to_objects(b):
    objs = []
    for name, bm in b.meshes.items():
        if not bm.faces:
            bm.free()
            continue
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        r, g, bl = (srgb_to_linear(c) for c in PALETTE[name])
        bsdf.inputs["Base Color"].default_value = (r, g, bl, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Metallic"].default_value = 0.0
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        for p in mesh.polygons:
            p.use_smooth = False
        objs.append(obj)
    return objs


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = DEFAULT_OUT
    if "--out" in argv:
        out = os.path.abspath(argv[argv.index("--out") + 1])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = to_objects(build())
    tris = sum(len(o.data.polygons) for o in objs)  # all faces are triangles now

    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=False,   # no UVs: the game paints its own surfaces
        export_normals=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    print("HOUSE_TRIANGLES", tris)
    print("HOUSE_BYTES", os.path.getsize(out))
    print("HOUSE_OUT", out)


main()
