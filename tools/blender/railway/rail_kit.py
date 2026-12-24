"""Shared pieces for the three railway scenery models (buffer stop, railway signal, station): swatch cells tinted to a palette, the
weathering, and an export that writes several named pieces and empties into one GLB. Built on ../common.py and ../build_house.py.

Everything is metres, standing on Z = 0, the front towards Blender -Y (glTF +Z). The viewer's left, looking at the front, is Blender -X.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build_house as bh  # noqa: E402
import common as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STAGED = os.path.join(HERE, "staged")
PRINT = os.path.join(HERE, "print")
PREVIEWS = os.path.join(HERE, "previews")
SHEETS = os.path.join(ROOT, "docs", "art", "sheets")


def srgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def cell(swatch, base, k=1.0, rot=0):
    """An atlas-cell maker: the painted swatch tinted so its average is `base` (a 0..1 sRGB triple) times `k`."""
    b = np.array(base) * k
    return lambda h, w: C.swatch_cell(swatch, h, w, b, rot=rot)


def darker(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def new_piece():
    return C.Builder()


def export_pieces(pieces, out, atlas_arr, extra, markers=(), props=None):
    """pieces: [(name, Builder, origin)]. Each becomes its own mesh object, its origin on `origin`, one shared atlas material.
    markers: [(name, (x, y, z))] empties. Returns {name: triangles}."""
    img = bh.make_image(atlas_arr)
    mat = C._atlas_material("house", img)[0]
    tris = {}
    for name, B, org in pieces:
        C.weather(B, extra, ground=0.3)
        bmesh.ops.triangulate(B.bm, faces=B.bm.faces[:])
        org = Vector(org)
        for v in B.bm.verts:
            v.co -= org
        mesh = bpy.data.meshes.new(name)
        B.bm.to_mesh(mesh)
        tris[name] = len(mesh.polygons)
        B.bm.free()
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = org
        bpy.context.scene.collection.objects.link(obj)
        for k, v in ((props or {}).get(name) or {}).items():
            obj[k] = v
    for name, loc in markers:
        m = bpy.data.objects.new(name, None)
        m.empty_display_type = "PLAIN_AXES"
        m.empty_display_size = 0.15
        m.location = loc
        bpy.context.scene.collection.objects.link(m)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_extras=True,
        export_texcoords=True, export_normals=True, export_vertex_color="MATERIAL",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    return tris


def report(name, out, tris, pieces, markers):
    """Print each piece's name, origin, size, triangles, and the file size."""
    bpy.context.view_layer.update()
    for n, B, org in pieces:
        o = bpy.data.objects[n]
        co = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])
        lo, hi = co.min(0), co.max(0)
        print("PIECE %-12s origin (%.2f, %.2f, %.2f)  size %.2f x %.2f x %.2f  box x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  tris %d" % (
            n, *org, *(hi - lo), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], tris[n]))
    for n, loc in markers:
        print("EMPTY %-12s at (%.2f, %.2f, %.2f)" % (n, *loc))
    print("%s_TRIANGLES %d" % (name.upper(), sum(tris.values())))
    print("%s_BYTES %d" % (name.upper(), os.path.getsize(out)))
    print("%s_OUT %s" % (name.upper(), out))


def beam_box(B, tile, p0, p1, depth, width, extra_size=(0, 0, 0), bevel=0.008, **kw):
    """A box between two points whose local X runs along them and local Z is up as far as it can be (like Builder.beam), with room to grow."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rotm = d.to_track_quat("X", "Z").to_matrix()
    return B.box(tile, (p0 + p1) / 2, (d.length + extra_size[0], depth + extra_size[1], width + extra_size[2]), rotm=rotm,
                 bevel=bevel, orient="long", ref=kw.pop("ref", 1.0), **kw)
