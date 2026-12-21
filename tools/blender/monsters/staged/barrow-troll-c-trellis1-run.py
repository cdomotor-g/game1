"""Round 3, C-TRELLIS (v1): trellis-community/TRELLIS free Hugging Face space (MIT), fallback chosen by the designer 21 Dec 2026 after TRELLIS.2 and Hunyuan3D-2.1 refused anonymous calls.
Input: the sheet's front view cut out on transparent (1280 px). Settings step down only if the free tier refuses the call."""
import os, shutil, sys, time, traceback
from gradio_client import Client, handle_file
T = os.path.join(os.environ["TEMP"], "troll-r3"); t0 = time.time()
try:
    import httpx
    c = Client("trellis-community/TRELLIS", verbose=False, httpx_kwargs={"timeout": httpx.Timeout(300)})
    c.predict(api_name="/start_session")
    img = c.predict(image=handle_file(os.path.join(T, "troll-front-rgba.png")), api_name="/preprocess_image")
    print("preprocessed", round(time.time() - t0), flush=True)
    res = None
    for ss, sl, simp, tex in ((40, 40, 0.5, 2048), (25, 25, 0.7, 2048), (12, 12, 0.9, 1024), (12, 12, 0.95, 1024)):
        try:
            res = c.predict(image=handle_file(img["path"] if isinstance(img, dict) else img), multiimages=[], seed=7, ss_guidance_strength=7.5, ss_sampling_steps=ss,
                            slat_guidance_strength=3.0, slat_sampling_steps=sl, multiimage_algo="stochastic", mesh_simplify=simp, texture_size=tex, api_name="/generate_and_extract_glb")
            print("ACCEPTED", ss, sl, simp, tex, flush=True); break
        except Exception as e:
            print("TRIED", ss, sl, simp, tex, "->", repr(e)[:200], flush=True)
    if res is None: raise SystemExit("no setting accepted")
    glb = res[2] if isinstance(res[2], str) else res[1]
    shutil.copy(glb, os.path.join(T, "trellis1-raw.glb"))
    print("SAVED", os.path.getsize(glb), "seconds", round(time.time() - t0))
except Exception:
    traceback.print_exc(); print("FAILED after", round(time.time() - t0), "s"); sys.exit(1)
