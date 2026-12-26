"""Contact sheet for a printable solid: the game model, today's STL and the new STL from the same angle, and a close-up of the new one.

    blender --background --python tools/blender/print_sheet.py -- <building id> --new NEW.stl [--old OLD.stl] [--scenery SPEC.json] --out SHEET.png [--close x,y,z,size]

Every panel is the same camera, the same size, the same flat light (Blender's Workbench), so the three shapes compare
directly. The game model is the hero glb fitted onto the tile the way the game stands it. Panels are written beside the
sheet and joined with Pillow if the Python Blender runs has it; otherwise they are left as separate PNGs.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import print_solid as PS  # noqa: E402  (its main() runs only when it is the script itself)


def args():
    argv = sys.argv[sys.argv.index("--") + 1:]
    a = {"id": None, "new": None, "old": None, "out": None, "close": [], "view": "-0.85,-1.0,0.62", "back": True, "scenery": None, "engine": "workbench"}
    i = 0
    while i < len(argv):
        t = argv[i]
        if t == "--close":
            a["close"].append(argv[i + 1]); i += 1          # name:x,y,z,size  (millimetres, the STL frame)
        elif t in ("--new", "--old", "--out", "--view", "--scenery", "--engine"):
            a[t[2:]] = argv[i + 1]; i += 1
        else:
            a["id"] = t
        i += 1
    return a


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_stl(path):
    bpy.ops.wm.stl_import(filepath=path)
    return [o for o in bpy.context.selected_objects if o.type == "MESH"][-1]


def add_game(spec):
    """The hero glb, fitted onto the tile, as a mesh with its own materials."""
    G, T = PS.load_model(spec)
    P, s, fit = PS.fit_to_tile(G, spec)
    for o in list(bpy.data.objects):                       # the copy load_model measured, at its own size
        bpy.data.objects.remove(o)
    # re-import so the materials and uvs come along, then move the vertices to the fitted positions
    bpy.ops.import_scene.gltf(filepath=spec.get("modelPath") or os.path.join(PS.ROOT, "docs/world/models/buildings", spec["hero"] + ".glb"))
    obs = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    for ob in obs:                                         # moving parts (doors, a flag) are nodes of their own: one mesh here
        mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world = mw
    ob = obs[0]
    if len(obs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.join()
    me = ob.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mw = np.array(ob.matrix_world); co = co @ mw[:3, :3].T + mw[:3, 3]
    g = np.stack([co[:, 0], co[:, 2], -co[:, 1]], axis=1)
    p, _, _ = PS.fit_to_tile(g, spec)
    ob.matrix_world = np.eye(4).tolist()
    me.vertices.foreach_set("co", p.ravel()); me.update()
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o)
    return ob


def setup(frame_pts, view, size_pad=1.12, centre=None):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = 700, 600
    sc.render.film_transparent = False
    sh = sc.display.shading
    sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sh.cavity_type = "BOTH"
    sh.show_shadows = True; sh.shadow_intensity = 0.35
    sh.background_type = "VIEWPORT"; sh.background_color = (0.93, 0.92, 0.89)
    sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.93, 0.92, 0.89)
    sc.display.shading.show_object_outline = True
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"
    co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    d = Vector(view).normalized()
    ctr = Vector(centre) if centre is not None else Vector(frame_pts.mean(0))
    co.location = ctr + d * 200
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()                        # or the camera's own axes are still the old ones
    # fit: project the points on the camera's right/up and take the extent
    r = co.matrix_world.to_3x3()
    right, up = r @ Vector((1, 0, 0)), r @ Vector((0, 1, 0))
    pr = frame_pts @ np.array(right); pu = frame_pts @ np.array(up)
    cam.ortho_scale = max((pr.max() - pr.min()) * size_pad * 760 / 900 if False else (pr.max() - pr.min()) * size_pad, (pu.max() - pu.min()) * size_pad * 700 / 600)
    # shift the camera so the points are centred
    co.location += right * ((pr.max() + pr.min()) / 2 - ctr.dot(right)) + up * ((pu.max() + pu.min()) / 2 - ctr.dot(up))
    return co


def cycles(samples=24):
    """The same picture on a machine with no graphics card (--engine cycles)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.93, 0.92, 0.89, 1); bg.inputs[1].default_value = 0.65
    d = sc.camera.matrix_world.to_3x3() @ Vector((-0.75, 0.55, 0.65))
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy = 2.6; o.data.angle = 0.05
            o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def paint(ob, rgb):
    m = bpy.data.materials.new("flat"); m.diffuse_color = (*rgb, 1.0)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(c ** 1.8 for c in rgb), 1.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    ob.data.materials.clear(); ob.data.materials.append(m)


def render(path):
    if ENGINE == "cycles":
        if not any(o.type == "LIGHT" for o in bpy.data.objects):
            so = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); bpy.context.scene.collection.objects.link(so)
        bpy.context.view_layer.update()
        cycles()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


ENGINE = "workbench"


def main():
    global ENGINE
    a = args()
    ENGINE = a["engine"]
    import tempfile, subprocess, json
    tmp = tempfile.mkdtemp(prefix="sheet-")
    spec = json.load(open(a["scenery"], encoding="utf8")) if a["scenery"] else PS.node_spec(a["id"], tmp)[0]
    out = a["out"]
    base = os.path.splitext(out)[0]
    panels = {}
    # the points that frame every panel: the new STL's own bounds, a little generous
    clear(); nw = add_stl(a["new"])
    co = np.array([v.co[:] for v in nw.data.vertices])
    view = [float(x) for x in a["view"].split(",")]
    frame = co
    # game model: its own bounding box without the ground patch is the building; frame by the new STL so panels match
    for key, path in (("game", None), ("old", a["old"]), ("new", a["new"])):
        if key == "old" and not path:                      # a building that has no STL yet
            continue
        clear()
        if key == "game":
            ob = add_game(spec)
        else:
            ob = add_stl(path); paint(ob, (0.74, 0.70, 0.64) if key == "old" else (0.72, 0.62, 0.50))
        if key != "game":
            pass
        cam = setup(frame, view)
        sun = bpy.data.lights.new("s", "SUN"); so = bpy.data.objects.new("s", sun); bpy.context.scene.collection.objects.link(so)
        p = base + "-" + key + ".png"; render(p); panels[key] = p
    if a["back"]:
        clear(); ob = add_stl(a["new"]); paint(ob, (0.72, 0.62, 0.50))
        setup(frame, [-v for v in view[:2]] + [view[2]])
        p = base + "-back.png"; render(p); panels["back"] = p
    for spec_ in a["close"]:
        name_, vals = spec_.split(":")
        cx, cy, cz, sz = [float(x) for x in vals.split(",")]
        clear(); ob = add_stl(a["new"]); paint(ob, (0.72, 0.62, 0.50))
        corners = np.array([[x, y, z] for x in (cx - sz, cx + sz) for y in (cy - sz, cy + sz) for z in (cz - sz, cz + sz)])
        setup(corners, view, size_pad=1.0, centre=(cx, cy, cz))
        p = base + "-" + name_ + ".png"; render(p); panels[name_] = p
    print("SHEET_PANELS " + json.dumps(panels))


if __name__ == "__main__":
    main()
