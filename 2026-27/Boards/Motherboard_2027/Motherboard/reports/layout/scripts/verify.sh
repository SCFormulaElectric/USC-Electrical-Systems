#!/bin/sh
# Run only in a disposable, complete copy of Motherboard at its original depth.
set -eu
test -f .layout-scratch || { echo 'Create .layout-scratch only in a disposable copy.'; exit 1; }
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
P=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
L=reports/layout
S=$L/scripts
"$K" version
"$K" sch export netlist --format kicadxml -o "$L/final.xml" Motherboard.kicad_sch
"$K" sch erc --format json -o "$L/erc.json" Motherboard.kicad_sch
"$K" pcb drc --refill-zones --save-board --schematic-parity --all-track-errors --format json -o "$L/drc.json" Motherboard.kicad_pcb
"$K" pcb drc --refill-zones --schematic-parity --all-track-errors --format json -o "$L/reopened-drc.json" Motherboard.kicad_pcb
python3 reports/reset_guard_test.py "$L/final.xml" > "$L/reset_guard.txt"
cat "$L/reset_guard.txt"
"$P" "$S/verify.py"
"$P" "$S/fab.py"
"$P" "$S/ink.py"
"$P" "$S/relay_bspd_report.py"
"$P" "$S/vcu_references.py" Motherboard.kicad_pcb
"$P" "$S/mechanical.py"
python3 "$S/warnings.py"
