#!/bin/bash
# Renders the STLs in print/ (clay grey, millimetres) for the print sheets. An underneath view is taken from the +Y side (az 180) so the
# letters, cut mirrored, read the right way round with the piece's +Y up the picture.
cd "$(dirname "$0")/../../.."
BLENDER="${BLENDER:-/c/Users/camer/blender/blender-5.3.1-windows-x64/blender.exe}"
R=tools/blender/railway
S="--background --python $R/preview_stl.py --"
"$BLENDER" $S --stl $R/print/buffer-stop.stl --prefix buffer-stop --view front:0,0,5:48:-28:22 --view behind:0,0,5:48:152:22 \
   --view closeup:3.6,-2.4,7.4:11:-35:12 --view underside:0,0,0:40:180:-88
"$BLENDER" $S --stl $R/print/railway-signal.stl --prefix railway-signal --view post-front:-2,10,0.8:60:0:89 --view post-back:-2,10,0.8:60:180:-89 \
   --view post-closeup:-3,19.5,0.8:17:0:55
"$BLENDER" $S --stl $R/print/railway-signal-base.stl --prefix railway-signal --view base:0,0,2.5:30:-30:32 --view base-closeup:0,0,5:9:-25:55
"$BLENDER" $S --stl $R/print/station.stl --prefix station --view front:-1.5,0,7:70:-35:22 --view behind:-1.5,0,7:70:145:22 \
   --view closeup:-7,0,4:22:-85:12 --view underside:-1.5,0,0:55:180:-88
