#!/bin/bash
# usage: sculpt_step_v.sh STEP -> villager SDF sculpt to that step, 6 angles, compare strip against the Corin Vale sheet
cd /c/Users/camer/github/game1
STEP=$1; D=/c/Users/camer/art-scratch/sdf
/c/Users/camer/tripo-env/Scripts/python.exe tools/blender/living-test/sdf_villager.py $STEP $D/vill-s$STEP.obj
"/c/Users/camer/blender/blender-5.3.1-windows-x64/blender.exe" --background --python tools/blender/living-test/render6.py -- --model $D/vill-s$STEP.obj --obj-raw --prefix $D/v$STEP --samples 10 --size 480 2>&1 | grep -E "Error|Trace"
/c/Users/camer/tripo-env/Scripts/python.exe tools/blender/living-test/villager_compare.py $D/vstep$STEP-compare.png "step $STEP=v$STEP" --dir $D
