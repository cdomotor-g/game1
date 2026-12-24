"""Colab, after the install cell: make the two shapes and draw four views of each, without the background remover.

The free Colab has about 12 GB of ordinary memory. The background remover (bria-rmbg-2.0, run on the processor) used
all of it and crashed the session on 24 Dec 2026, so this reads the cut-out pictures already in the repo (*-front-rgba.png).
Run it from a cell with:  exec(urllib.request.urlopen(URL).read())   (URL = the raw address of this file)
"""
import os, gc, time, subprocess, sys, urllib.request
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'fast_simplification'], check=False)
import numpy as np, torch, trimesh
from PIL import Image
RAW = 'https://raw.githubusercontent.com/cdomotor-g/game1/main/tools/blender/living-test/inputs/'
os.makedirs('/content/in', exist_ok=True); os.makedirs('/content/out/views', exist_ok=True)
NAMES = ('troll', 'villager')

def shapes():
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
    pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained('tencent/Hunyuan3D-2mini', subfolder='hunyuan3d-dit-v2-mini', variant='fp16')
    gc.collect()
    for name in NAMES:
        out = f'/content/out/{name}-hunyuan-mini.glb'
        if os.path.exists(out): print(name, 'already made'); continue
        p = f'/content/in/{name}-front-rgba.png'
        if not os.path.exists(p): urllib.request.urlretrieve(RAW + f'{name}-front-rgba.png', p)
        t0 = time.time()
        img = Image.open(p).convert('RGBA')
        with torch.no_grad():
            mesh = pipe(image=img, num_inference_steps=50, octree_resolution=380, num_chunks=20000,
                        generator=torch.manual_seed(12345), output_type='trimesh')[0]
        mesh.export(out)
        print(name, len(mesh.faces), 'faces', round(time.time() - t0), 's')
        del mesh; gc.collect(); torch.cuda.empty_cache()
    del pipe; gc.collect(); torch.cuda.empty_cache()

def views(name, faces=80000):
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    m = trimesh.load(f'/content/out/{name}-hunyuan-mini.glb', force='mesh')
    if len(m.faces) > faces:
        try: m = m.simplify_quadric_decimation(face_count=faces)
        except Exception as e: print('no decimation:', e)
    v = m.vertices - m.bounds.mean(0); f = m.faces
    h = v[:, 1].max() - v[:, 1].min()
    fig, axs = plt.subplots(1, 4, figsize=(16, 5.6), facecolor='#949499')
    # Hunyuan: Y up. az 0 looks at the front (camera on +Z); flip FRONT_SIGN if the first panel shows the back.
    FRONT_SIGN = 1
    for ax, (label, az, zoom) in zip(axs, [('front', 0, 1), ('right-side', 90, 1), ('back', 180, 1), ('face', 0, 4)]):
        a = np.radians(az) + (0 if FRONT_SIGN > 0 else np.pi)
        R = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        p = v @ R.T
        tri = p[f]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        L = np.array([0.45, 0.55, 0.7]); L /= np.linalg.norm(L)
        shade = 0.25 + 0.75 * np.clip(n @ L, 0, 1)
        order = np.argsort(tri[:, :, 2].mean(1))
        col = np.repeat(shade[order, None], 3, 1) * np.array([0.86, 0.84, 0.80])
        pc = PolyCollection(tri[order][:, :, :2], facecolors=col, edgecolors='none', antialiased=False)
        ax.add_collection(pc); ax.set_aspect('equal'); ax.axis('off'); ax.set_facecolor('#949499')
        top = v[:, 1].max()
        if zoom == 1: ax.set_xlim(-0.42 * h, 0.42 * h); ax.set_ylim(-0.53 * h, 0.53 * h)
        else:
            c = top - 0.12 * h; ax.set_xlim(-0.1 * h, 0.1 * h); ax.set_ylim(c - 0.13 * h, c + 0.13 * h)
        ax.set_title(f'{name} {label}', color='white')
    fig.tight_layout(); fig.savefig(f'/content/out/views/{name}.png', dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)
    from IPython.display import display, Image as IImage
    display(IImage(filename=f'/content/out/views/{name}.png'))

shapes()
for n in NAMES: views(n)
