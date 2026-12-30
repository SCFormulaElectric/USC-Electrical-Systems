#!/bin/sh
set -eu
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
L=reports/layout
V="$L/views"
mkdir -p "$V"/layers "$V"/drills
b=Motherboard.kicad_pcb
"$K" pcb export svg --layers F.Cu,In1.Cu,In2.Cu,B.Cu --mode-multi --page-size-mode 2 --exclude-drawing-sheet --drill-shape-opt 2 --black-and-white --output "$V/layers/" "$b"
"$K" pcb export svg --layers F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts,F.Fab --mode-multi --page-size-mode 2 --exclude-drawing-sheet --drill-shape-opt 0 --black-and-white --output "$V/layers/" "$b"
"$K" pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format svg --generate-report --report-path "$V/drills/report.txt" --output "$V/drills/" "$b"
for side in top bottom front left; do
  w=2900; h=2250; z=1.14
  case "$side" in
   front|left) w=2500; h=780; z=1.02;;
  esac
  "$K" pcb render --width "$w" --height "$h" --zoom "$z" --quality high --side "$side" --output "$V/$side.png" "$b"
done

"$K" pcb render -w 1510 -h 1020 --rotate '-64,0,20' --pivot '9,-9,1.8' --zoom 3.15 --quality high --output "$V/J303.png" "$b"
