#!/bin/bash
# Renders the STLs of the five carriages and wagons (clay grey, millimetres) for their print sheets, and the truck with each load seated in it.
#   bash tools/blender/railway/make_cars_print_previews.sh
cd "$(dirname "$0")/../../.."
BLENDER="${BLENDER:-/c/Users/camer/blender/blender-5.3.1-windows-x64/blender.exe}"
R=tools/blender/railway
S="--background --python $R/preview_stl.py --"
k=4.175
for spec in goods-truck:5.9 goods-van:5.9 mail-van:5.9 guards-van:5.4 carriage:8.0; do
  id=${spec%%:*}; L=${spec##*:}
  Lmm=$(python -c "print(round($L*$k,2))"); mid=$(python -c "print(round($L*$k/2,2))"); d=$(python -c "print(round($L*$k*1.7,1))")
  "$BLENDER" $S --stl $R/print/$id.stl --prefix $id --view front:0,$mid,7:$d:-35:22 --view behind:0,$mid,7:$d:145:22 \
     --view underside:0,$mid,0:$d:180:-88 --view closeup:0,3,6:16:-40:14
done
# the truck's loads seated in it (the hole starts 0.74 m in from the front buffer beam's end wall; the floor is 1.2 m above the rail head)
Y0=$(python -c "print(round(0.74*$k,3))"); Z0=$(python -c "print(round(3.0+0.245*$k+1.2*$k,3))")
for n in stone logs coal crates; do
  "$BLENDER" $S --stl $R/print/goods-truck.stl --stl "$R/print/goods-truck-load-$n.stl@0,$Y0,$Z0" --prefix goods-truck-with-$n --view loaded:0,13,9:46:-40:26
done
