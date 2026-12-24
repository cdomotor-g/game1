"""python tools/blender/living-test/strip6.py PREFIX OUT.png : the six renders of PREFIX on one 3x2 sheet."""
import sys
from PIL import Image
p, out = sys.argv[1], sys.argv[2]
n = ['front', 'front-3q', 'right-side', 'back', 'back-3q', 'face']
ims = [Image.open(f'{p}-{x}.png') for x in n]
w, h = ims[0].size; s = Image.new('RGB', (w * 3, h * 2))
for i, im in enumerate(ims): s.paste(im, ((i % 3) * w, (i // 3) * h))
s.save(out)
