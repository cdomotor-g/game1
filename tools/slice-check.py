#!/usr/bin/env python3
"""Slice an STL with the slicer already installed (UltiMaker Cura's own engine) and say whether it needed supports.

    python tools/slice-check.py docs/models/buildings/town-hall.stl [more.stl ...]

Slices each file twice with Cura's engine, a plain 0.4 mm nozzle and 0.12 mm layers, no brim and no raft:
  - supports ALLOWED (Cura's default threshold, 50 degrees from upright, a touch looser than the 45 the models keep): the number of support
    extrusions is how many supports the print would need. 0 means none.
  - supports OFF: the print as it would really run; the layer count and time are printed.
Nothing is installed or changed; a machine with no Cura gets a message and exit code 0 (a check that cannot run is said so).
Only the standard library is used.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

NAME_ZONE_MM = 0.9    # the building's name is cut into the first 0.6 mm of the base: Cura wants to bridge-support the letters

CANDIDATES = [os.environ.get("CURA_DIR", ""), r"C:\Program Files\UltiMaker Cura 5.14.0", r"C:\Program Files\UltiMaker Cura 5.10.1",
              r"C:\Program Files\Ultimaker Cura 5.7.1", r"C:\Program Files\Ultimaker Cura 4.13.1"]


def find_cura():
    for c in CANDIDATES:
        if c and os.path.exists(os.path.join(c, "CuraEngine.exe")):
            return c
    return None


def defaults(path):
    """Every setting's own default value in a Cura definition (the engine wants a value for each one it reads)."""
    d = json.load(open(path, encoding="utf8"))
    out = {}

    def walk(node):
        for k, v in node.items():
            if isinstance(v, dict):
                if "default_value" in v:
                    out[k] = v["default_value"]
                if "children" in v:
                    walk(v["children"])
    walk(d["settings"])
    return out


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, dict)):
        return json.dumps(v)
    return str(v)


def slice_it(cura, stl, supports, work, angle=50):
    R = os.path.join(cura, "share", "cura", "resources", "definitions")
    df = defaults(os.path.join(R, "fdmprinter.def.json"))
    ext = defaults(os.path.join(R, "fdmextruder.def.json"))
    ov = {"support_enable": supports, "support_angle": angle, "support_type": "everywhere", "adhesion_type": "none", "layer_height": 0.12,
          "layer_height_0": 0.2, "machine_width": 220, "machine_depth": 220, "machine_height": 250, "mesh_position_x": 110, "mesh_position_y": 110,
          "support_z_seam_away_from_model": False}
    out = os.path.join(work, ("sup" if supports else "nosup") + ".gcode")
    extra = {}
    for _ in range(60):
        s = {**ov, **extra}
        cmd = [os.path.join(cura, "CuraEngine.exe"), "slice", "-j", os.path.join(R, "fdmprinter.def.json")]
        for k, v in s.items():
            cmd += ["-s", f"{k}={fmt(v)}"]
        cmd += ["-e0", "-j", os.path.join(R, "fdmextruder.def.json"), "-s", "extruder_nr=0", "-l", stl, "-o", out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        m = re.search(r"no value given: (\w+)", r.stdout + r.stderr)
        if m and m.group(1) not in extra:
            key = m.group(1)
            extra[key] = df.get(key, ext.get(key, 0))
            continue
        break
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        return None
    g = open(out, encoding="utf8", errors="replace").read()
    num = lambda tag: (re.search(rf"^;{tag}:([0-9.]+)", g, re.M) or [0, "0"])[1]
    # where the supports are: walk the file, remember the height of the layer, and count the support blocks by height
    z, typ, low, high, zs = 0.0, None, 0, 0, []
    for line in g.splitlines():
        if line.startswith(";TYPE:"):
            typ = line[6:]
        m = re.match(r"G[01] .*Z([0-9.]+)", line)
        if m:
            z = float(m.group(1))
        if typ == "SUPPORT" and line.startswith("G1") and " E" in line and z is not None:
            zs.append(z)
            typ = "SUPPORT-COUNTED"
    low = sum(1 for v in zs if v <= NAME_ZONE_MM)
    return {"layers": int(float(num("LAYER_COUNT"))), "minutes": round(float(num("TIME")) / 60, 1), "maxZ": float(num("MAXZ")),
            "supportBlocks": len(zs), "supportBlocksInNameCut": low, "supportBlocksAbove": len(zs) - low,
            "supportTopMm": round(max(zs), 2) if zs else 0}


def main():
    cura = find_cura()
    files = sys.argv[1:]
    if not files:
        raise SystemExit(__doc__)
    if not cura:
        print("slice-check: no slicer found here (looked for UltiMaker Cura); nothing was sliced")
        return
    for f in files:
        f = os.path.abspath(f)
        with tempfile.TemporaryDirectory() as w:
            nos = slice_it(cura, f, False, w)
            at50 = slice_it(cura, f, True, w, 50)
            if not nos or not at50:
                print(f"slice-check: {os.path.basename(f)}: the slicer would not slice it")
                continue
            # Cura's generator adds support where a surface leans out past its threshold (degrees from upright; its default is 50).
            # The models keep to 45, and Cura is touchy at exactly 45, so also find the threshold at which it adds none.
            clear = 50 if at50["supportBlocksAbove"] == 0 else None
            for ang in (55, 60, 65, 70, 75, 80, 85):
                if clear:
                    break
                if slice_it(cura, f, True, w, ang)["supportBlocksAbove"] == 0:
                    clear = ang
        if at50["supportBlocksAbove"] == 0:
            verdict = "no supports needed at Cura's default threshold (50 degrees)"
        else:
            verdict = f"Cura adds supports at its default 50 degrees ({at50['supportBlocksAbove']} blocks, up to {at50['supportTopMm']} mm) but none once its threshold is {clear} degrees" if clear else "SUPPORTS NEEDED at every threshold up to 85 degrees"
        print(f"slice-check: {os.path.basename(f)}: {verdict}; sliced: {nos['layers']} layers, {nos['minutes']} min, {nos['maxZ']} mm tall (Cura engine, 0.4 nozzle, 0.12 layers)")


if __name__ == "__main__":
    main()
