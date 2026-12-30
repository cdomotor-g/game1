"""Put every extra that mix.py has made on the list the game reads: data/components.json personModel.heroes.

    python3 tools/blender/extras/enlist.py          write it (then: node tools/build-people.mjs, node tools/build-data.mjs)
    python3 tools/blender/extras/enlist.py --check  fail if it is out of step with recipes.json or with the files

One line a model in `models` (its file and how tall it stands), and the ids in `extras.rooms`, `.streets`, `.children`
as recipes.json `where` says. Nothing else in the file is touched. Needs nothing installed.
"""
import json, re, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA, FILES, LOW = ROOT / "data/components.json", ROOT / "assets/models/extras", ROOT / "docs/world/models/crews/low.glb"
TALL = 0.94                                      # the kit's people are a little taller than the game's towns are built for


def height(f):
    d = f.read_bytes()
    j = json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])
    a = [j["accessors"][p["attributes"]["POSITION"]] for m in j["meshes"] for p in m["primitives"]]
    return max(x["max"][1] for x in a) - min(x["min"][1] for x in a)


def main():
    R = json.loads((Path(__file__).parent / "recipes.json").read_text())["extras"]
    lost = [q["id"] for q in R if not (FILES / f"{q['id']}.glb").exists()]
    if lost:
        sys.exit(f"no file yet for {', '.join(lost)}: run mix.py")
    rows = [f'"extra-{q["id"]}": {{ "source": "{q["id"]}.glb", "dir": "extras", "hair": "{"man" if q["sex"] == "m" else "woman"}", "heightM": {height(FILES / (q["id"] + ".glb")) * TALL:.2f} }}' for q in R]
    ids = lambda where, small: [f"extra-{q['id']}" for q in R if where in q["where"] and bool(q.get("child")) == small]
    lists = {"rooms": ids("rooms", False), "streets": ids("streets", False), "children": [f"extra-{q['id']}" for q in R if q.get("child")]}
    was = s = DATA.read_text()
    at = s.index('"personModel"')
    head, s = s[:at], s[at:]
    s = re.sub(r'\n +"extra-[^"]+": \{ "source"[^\n]*', "", s)
    pad = re.search(r'\n( +)"peasant-man": *\{', s)
    s = s[:pad.start()] + "".join(f"\n{pad.group(1)}{r}," for r in rows) + s[pad.start():]
    for k, v in lists.items():
        s, n = re.subn(rf'("extras": \{{(?:(?!\n      \}}).)*?"{k}": )\[[^\]]*\]', lambda m: m.group(1) + json.dumps(v), s, count=1, flags=re.S)
        if not n:
            sys.exit(f"personModel.heroes.extras has no list {k}")
    # who works aboard and who keeps a place: lists of their own, so none of them is met in a street or a room
    for k, where in (("ships", "ships"), ("pirates", "pirates"), ("staff", "places")):
        s, n = re.subn(rf'(\n    "crews": \{{(?:(?!\n    \}}).)*?"{k}": )\[[^\]]*\]', lambda m: m.group(1) + json.dumps(ids(where, False)), s, count=1, flags=re.S)
        if not n:
            sys.exit(f"personModel.crews has no list {k}")
    s = head + s
    C = json.loads(s)["personModel"]["crews"]
    used = {q["who"] for p in (C["vessels"], C["places"]) for v in p.values() for q in v}
    d = LOW.read_bytes() if LOW.exists() else None
    light = {n.get("name") for n in json.loads(d[20:20 + struct.unpack("<I", d[12:16])[0]])["nodes"]} if d else set()
    gone = sorted((used | {f"extra-{q['id']}" for q in R if set(q["where"]) & {"ships", "pirates", "places"}}) - light)
    if gone:
        sys.exit(f"no light copy of {', '.join(gone)}: run low.py")
    if "--check" in sys.argv:
        sys.exit(0 if s == was else "data/components.json is out of step with the extras: run tools/blender/extras/enlist.py")
    DATA.write_text(s)
    print(len(rows), "extras:", {k: len(v) for k, v in lists.items()})


main()
