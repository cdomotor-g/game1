"""Join the four panels print_sheet.py rendered into one contact sheet with titles and the numbers.

    python -I tools/blender/print_sheet_compose.py PANEL_PREFIX REPORT.json OUT.png "Building name"
Needs Pillow (the system Python has it).
"""
import json
import sys
from PIL import Image, ImageDraw, ImageFont

prefix, report, out, name = sys.argv[1:5]
r = json.load(open(report))
titles = [("game", "1  The game model (Blender, as the game shows it)"), ("old", "2  Today's STL (the code-built model)"),
          ("new", "3  New STL (made from the Blender model)"), ("close", "4  Close-up of the new STL: door end, stair, arcade")]
ims = [Image.open(f"{prefix}-{k}.png").convert("RGB") for k, _ in titles]
w, h = ims[0].size
head, foot = 70, 150
sheet = Image.new("RGB", (w * 2, head + h * 2 + foot), (247, 245, 240))
d = ImageDraw.Draw(sheet)
def font(sz):
    for f in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()
d.text((24, 16), f"{name}: from the Blender model to a printable STL", fill=(30, 26, 22), font=font(34))
for i, ((k, t), im) in enumerate(zip(titles, ims)):
    x, y = (i % 2) * w, head + (i // 2) * h
    sheet.paste(im, (x, y))
    d.rectangle([x + 10, y + 10, x + 10 + 8 * len(t) + 24, y + 46], fill=(247, 245, 240))
    d.text((x + 20, y + 16), t, fill=(30, 26, 22), font=font(21))
sz = r["sizeMm"]
lines = [
    f"New STL: {sz[0]} x {sz[1]} x {sz[2]} mm  |  {r['triangles']:,} triangles, {r['bytes']/1e6:.1f} MB  |  one watertight solid: {'yes' if r['watertight'] and r['pieces']==1 else 'NO'} ({r['pieces']} piece, {r['nonManifoldEdges']} bad edges)",
    f"On its tile: {r['offTilePoints']} points off the base top  |  nothing in mid-air: {r['midAirLayers']} floating layers  |  leaning out past 45 degrees: {r['overhangAreaMm2']} mm2 of {r['overhangAreaMm2']/max(r['overhangShare'],1e-9):.0f} mm2 (slivers 0.1-0.25 mm wide)",
    f"Thinner than 0.6 mm: {r['thinResidueMm3']} mm3 of {r['bodyMm3']} mm3 ({r['thinResidueShare']*100:.2f}%), left where a sharp edge comes to a point  |  scale {r['ownMmPerM']:.4f} mm to the metre (one hex = 16.7 mm)",
    "Grey: no colour on the print. Same camera, light and size in all four panels. Today's STL stays in place until this is approved.",
]
for i, t in enumerate(lines):
    d.text((24, head + h * 2 + 14 + i * 32), t, fill=(30, 26, 22), font=font(21))
sheet.save(out, quality=88, optimize=True) if out.endswith(".jpg") else sheet.save(out, optimize=True)
print("sheet", out, sheet.size)
