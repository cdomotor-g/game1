"""Round 3, C-TRELLIS.2: microsoft/TRELLIS.2 free Hugging Face space (MIT), full settings. Input: troll-front-rgba.png in %TEMP%/troll-r3 (cutout of the sheet's front view)."""
import os, shutil, sys, time, traceback
from gradio_client import Client, handle_file
T = os.path.join(os.environ["TEMP"], "troll-r3"); t0 = time.time()
try:
    c = Client("microsoft/TRELLIS.2", verbose=False)
    c.predict(api_name="/start_session")
    img = c.predict(input=handle_file(os.path.join(T, "troll-front-rgba.png")), api_name="/preprocess_image")
    print("preprocessed", round(time.time() - t0), flush=True)
    c.predict(randomize_seed=False, seed=7, api_name="/start_generation")
    res = None
    # full settings first; the free ZeroGPU tier caps the GPU time one call may ask for, so step down until the space accepts it
    for resn, steps, tex in (("1536", 20, 4096), ("1536", 12, 2048), ("1024", 12, 2048), ("1024", 8, 2048), ("512", 12, 2048)):
        try:
            res = c.predict(image=handle_file(img["path"] if isinstance(img, dict) else img), seed=7, resolution=resn,
                ss_guidance_strength=7.5, ss_guidance_rescale=0.7, ss_sampling_steps=steps, ss_rescale_t=5.0,
                shape_slat_guidance_strength=7.5, shape_slat_guidance_rescale=0.5, shape_slat_sampling_steps=steps, shape_slat_rescale_t=3.0,
                tex_slat_guidance_strength=1.0, tex_slat_guidance_rescale=0.0, tex_slat_sampling_steps=steps, tex_slat_rescale_t=3.0,
                decimation_target=300000, texture_size=tex, api_name="/generate_glb")
            break
        except Exception as e:
            print("TRIED", resn, steps, tex, "->", repr(e)[:160], flush=True)
    if res is None: raise SystemExit("no setting accepted")
    print("ACCEPTED", resn, steps, tex, "result", res, flush=True)
    glb = res if isinstance(res, str) else res[0]
    shutil.copy(glb, os.path.join(T, "trellis2-raw.glb"))
    print("SAVED", os.path.getsize(glb), "seconds", round(time.time() - t0))
except Exception:
    traceback.print_exc(); print("FAILED after", round(time.time() - t0), "s"); sys.exit(1)
