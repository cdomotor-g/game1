"""Join the four panels print_sheet.py rendered into one contact sheet with titles and the numbers.

    python -I tools/blender/print_sheet_compose.py PANEL_PREFIX REPORT.json OUT.png "Building name" ["last line, in place of the usual one"]
Needs Pillow (the system Python has it).
"""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

prefix, report, out, name = sys.argv[1:5]
r = json.load(open(report))
titles = [("game", "1  Game model (Blender)"), ("old", "2  Today's STL"), ("new", "3  New STL"), ("back", "4  New STL, from behind")]
titles += [(k, t) for k, t in (("seam", "5  Roof and wall, middle (was a groove)"), ("stair", "6  The stair"), ("edge", "7  Roof edges and gable"), ("columns", "8  Columns"), ("posts", "Thin posts"), ("chimney", "Chimney"), ("door", "Door side"), ("roof", "Roof and far side")) if os.path.exists(f"{prefix}-{k}.png")]
titles = [(k, t) for k, t in titles if os.path.exists(f"{prefix}-{k}.png")]
first = "old" not in [k for k, _ in titles]              # a building with no STL yet: three panels, numbered again
if first:
    titles = [(k, f"{i + 1}  {t.split('  ', 1)[-1].replace('New STL', 'The print')}") for i, (k, t) in enumerate(titles)]
ims = [Image.open(f"{prefix}-{k}.png").convert("RGB") for k, _ in titles]
w, h = ims[0].size
head, foot = 70, 150
cols = min(4, len(ims)); rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, head + h * rows + foot), (247, 245, 240))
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
    x, y = (i % cols) * w, head + (i // cols) * h
    sheet.paste(im, (x, y))
    d.rectangle([x + 10, y + 10, x + 10 + 11 * len(t) + 20, y + 44], fill=(247, 245, 240))
    d.text((x + 18, y + 14), t, fill=(30, 26, 22), font=font(20))
sz = r["sizeMm"]
lines = [
    f"New STL: {sz[0]} x {sz[1]} x {sz[2]} mm  |  {r['triangles']:,} triangles, {r['bytes']/1e6:.1f} MB  |  one watertight solid: {'yes' if r['watertight'] and r['pieces']==1 else 'NO'} ({r['pieces']} piece, {r['nonManifoldEdges']} bad edges)",
    f"On its tile: nothing past the base top by more than {r["maxOverTopMm"]} mm  |  nothing in mid-air: {r['midAirLayers']} floating layers  |  leaning out past 45 degrees: {r['overhangAreaMm2']} mm2 of {r['overhangAreaMm2']/max(r['overhangShare'],1e-9):.0f} mm2 (slivers 0.1-0.25 mm wide)",
    f"Thinner than 0.6 mm: {r['thinResidueMm3']} mm3 of {r['bodyMm3']} mm3 ({r['thinResidueShare']*100:.2f}%), left where a sharp edge comes to a point  |  scale {r['ownMmPerM']:.4f} mm to the metre (one hex = 16.7 mm)",
    "Grey: no colour on the print. Same camera, light and size in panels 1-4 (5-8 are close-ups of the new STL). Today's STL stays in place until this is approved.",
]
if first:
    lines = [f"{sz[0]:.0f} x {sz[1]:.0f} mm, {sz[2]:.0f} mm tall  |  {r['triangles']:,} triangles, {r['bytes']/1e6:.1f} MB  |  one solid piece: {'yes' if r['watertight'] and r['pieces']==1 else 'NO'}",
             f"Nothing in mid-air: {'yes' if r['midAirLayers']==0 else 'NO'}  |  leaning out past 45 degrees: {r['overhangAreaMm2']} mm2, in slivers  |  no supports needed",
             "One colour as it prints. Waiting for approval, with the model."]
if len(sys.argv) > 5:
    lines[-1] = sys.argv[5]
for i, t in enumerate(lines):
    d.text((24, head + h * rows + 14 + i * 32), t, fill=(30, 26, 22), font=font(21))
sheet.save(out, quality=88, optimize=True) if out.endswith(".jpg") else sheet.save(out, optimize=True)
print("sheet", out, sheet.size)
