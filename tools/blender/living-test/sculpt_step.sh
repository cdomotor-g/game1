#!/bin/bash
# usage: sculpt_step.sh STEP  -> builds the SDF sculpt to that step, renders 6 angles, makes a compare strip against the approved sheet
cd /c/Users/camer/github/game1
STEP=$1; D=/c/Users/camer/art-scratch/sdf
/c/Users/camer/tripo-env/Scripts/python.exe tools/blender/living-test/sdf_troll.py $STEP $D/troll-s$STEP.obj
"/c/Users/camer/blender/blender-5.3.1-windows-x64/blender.exe" --background --python tools/blender/living-test/render6.py -- --model $D/troll-s$STEP.obj --obj-raw --prefix $D/s$STEP --samples 10 --size 480 2>&1 | grep -E "Error|Trace" 
python -I tools/blender/monsters/troll_compare.py $D/step$STEP-compare.png "step $STEP=s$STEP" --dir $D
