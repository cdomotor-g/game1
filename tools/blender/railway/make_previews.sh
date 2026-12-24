#!/bin/bash
# Renders every preview picture of the three railway models (Blender, Cycles, a few minutes each), then the contact sheets and print sheets.
#   bash tools/blender/railway/make_previews.sh [buffer-stop|railway-signal|station ...]
cd "$(dirname "$0")/../../.."
BLENDER="${BLENDER:-/c/Users/camer/blender/blender-5.3.1-windows-x64/blender.exe}"
P="$BLENDER --background --python tools/blender/railway/preview.py --"
G=tools/blender/railway/staged
ids=("$@"); [ ${#ids[@]} -eq 0 ] && ids=(buffer-stop railway-signal station)
for id in "${ids[@]}"; do
  case $id in
    buffer-stop)
      $P --glb $G/buffer-stop.glb --prefix buffer-stop --target 0,0.1,0.85 --dist 6 --track --person 2.0,-0.9,100 \
         --closeup beam:0.4,-0.35,1.3:2.6:-35:12 --closeup braces:0,1.0,0.8:3.2:150:20 ;;
    railway-signal)
      $P --glb $G/railway-signal.glb --prefix railway-signal --target 0,0,2.75 --dist 13 --arm-drop --person 1.3,-1.0,100 \
         --closeup head:-0.4,-0.25,4.9:4.2:-12:6 --closeup-dropped head-dropped:-0.4,-0.25,4.9:4.2:-12:6 --closeup base:0,-0.2,0.7:3.4:-35:14 --closeup ladder:0,0.2,4.6:4.2:160:10 ;;
    station)
      $P --glb $G/station.glb --prefix station --target 0,0,1.7 --dist 17 --person 1.9,-5.3,180,0.0 \
         --closeup gable:0,-4.0,2.6:6.0:-15:10 --closeup platform:-2.6,0.3,1.4:6.5:-75:12 --closeup back:0.4,4.0,3.2:8:170:14 ;;
  esac
done
