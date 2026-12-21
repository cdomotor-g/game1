"""Round 3, C-Hunyuan: tencent/Hunyuan3D-2.1 free Hugging Face space (Tencent community licence), shape plus texture. Same input cutout."""
import os, shutil, sys, time, traceback
from gradio_client import Client, handle_file
T = os.path.join(os.environ["TEMP"], "troll-r3"); t0 = time.time()
try:
    c = Client("tencent/Hunyuan3D-2.1", verbose=False)
    res = None
    for steps, octr in ((50, 384), (40, 320), (30, 256), (20, 256), (15, 192)):
      try:
        res = c.predict(image=handle_file(os.path.join(T, "troll-front-rgba.png")), mv_image_front=None, mv_image_back=None, mv_image_left=None, mv_image_right=None,
        steps=steps, guidance_scale=5.0, seed=1234, octree_resolution=octr, check_box_rembg=False, num_chunks=8000, randomize_seed=False, api_name="/generation_all")
        print("ACCEPTED", steps, octr, flush=True); break
      except Exception as e:
        print("TRIED", steps, octr, "->", repr(e)[:160], flush=True)
    if res is None: raise SystemExit("no setting accepted")
    print("result", res, round(time.time() - t0), flush=True)
    for i, f in enumerate(res[:2]):
        if isinstance(f, str) and os.path.exists(f):
            shutil.copy(f, os.path.join(T, "hunyuan-raw-%d%s" % (i, os.path.splitext(f)[1])))
            print("SAVED", i, f, os.path.getsize(f))
    print("seconds", round(time.time() - t0))
except Exception:
    traceback.print_exc(); print("FAILED after", round(time.time() - t0), "s"); sys.exit(1)
