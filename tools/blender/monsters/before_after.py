"""The old front-corner render beside the new one:  python tools/blender/monsters/before_after.py <id> <old.png>
Writes tools/blender/monsters/previews/<id>-before-after.png (old on the left, new on the right, same camera and light)."""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
mid, old = sys.argv[1], sys.argv[2]
new = os.path.join(HERE, "previews", mid + "-front-corner.png")
a, b = Image.open(old).convert("RGB"), Image.open(new).convert("RGB")
lab = 34
sheet = Image.new("RGB", (a.width + b.width, max(a.height, b.height) + lab), (24, 24, 24))
sheet.paste(a, (0, lab))
sheet.paste(b, (a.width, lab))
d = ImageDraw.Draw(sheet)
d.text((10, 10), mid + " - before (skins made in code)", fill=(235, 235, 235))
d.text((a.width + 10, 10), mid + " - after (painted swatches)", fill=(235, 235, 235))
out = os.path.join(HERE, "previews", mid + "-before-after.png")
sheet.save(out)
print(out)
