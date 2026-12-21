import os, shutil, sys, time, traceback
from gradio_client import Client, handle_file

T = os.path.join(os.environ["TEMP"], "troll-bake")
t0 = time.time()
try:
    c = Client("trellis-community/TRELLIS", verbose=False)
    c.predict(api_name="/start_session")
    img = c.predict(image=handle_file(os.path.join(T, "troll-front.png")), api_name="/preprocess_image")
    print("preprocessed", img, round(time.time() - t0))
    res = c.predict(image=handle_file(img["path"] if isinstance(img, dict) else img), multiimages=[], seed=7, ss_guidance_strength=7.5, ss_sampling_steps=12,
                    slat_guidance_strength=3.0, slat_sampling_steps=12, multiimage_algo="stochastic", mesh_simplify=0.95, texture_size=1024,
                    api_name="/generate_and_extract_glb")
    print("result", res, round(time.time() - t0))
    glb = res[2] if isinstance(res[2], str) else res[1]
    shutil.copy(glb, os.path.join(T, "trellis-front.glb"))
    print("SAVED", os.path.join(T, "trellis-front.glb"), os.path.getsize(glb), "seconds", round(time.time() - t0))
except Exception:
    traceback.print_exc()
    print("FAILED after", round(time.time() - t0), "s")
    sys.exit(1)
