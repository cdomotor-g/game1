"""Run a Blender script with no Blender program: only Python and the `bpy` package. How the cloud sessions build people, airships and engines, so no PC is needed.

    python3.13 -m venv ~/bv && ~/bv/bin/python -m pip install bpy numpy pillow      # once; bpy 5.x needs the Python version its page on PyPI names
    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/preview_character.py -- --glb x.glb

It is the same as `blender --background --python <script> -- <args>`. Set TEMP to a folder outside the repository first: the scripts write their working pictures there.
"""
import os
import runpy
import sys

import bpy  # noqa: F401  (loaded first: the scripts expect it to be there)

script = os.path.abspath(sys.argv[1])
sys.argv = ["blender", "--"] + [x for x in sys.argv[2:] if x != "--"]
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
