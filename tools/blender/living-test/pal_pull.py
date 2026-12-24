"""python -I pal_pull.py ATLAS.png SHEET.png x0,y0,x1,y1 : per-channel mean/std transfer of the atlas towards the figure's colours in the sheet box."""
import sys
import numpy as np
from PIL import Image
atlas, sheet, box = sys.argv[1], sys.argv[2], tuple(map(int, sys.argv[3].split(",")))
im = np.asarray(Image.open(sheet).convert("RGB").crop(box), np.float32) / 255
paper = np.array([im[3, 3], im[3, -3], im[-3, 3], im[-3, -3]]).mean(0)
ref = im[np.abs(im - paper).sum(2) > 0.22]
a = np.asarray(Image.open(atlas).convert("RGB"), np.float32) / 255
m = a.reshape(-1, 3)
used = m[np.abs(m - np.median(m, 0)).sum(1) > 0.003] if (m.std(0) > 0.001).any() else m
sm, ss = used.mean(0), used.std(0) + 1e-3
rm, rs = ref.mean(0), ref.std(0) + 1e-3
b = np.clip((a - sm) / ss * (rs * 0.8) + rm, 0, 1)
Image.fromarray((b * 255).astype(np.uint8)).save(atlas)
print("ref mean", rm.round(3), "atlas mean before", sm.round(3))
