#!/bin/sh
set -eu
test -f .layout-scratch || { echo 'Create .layout-scratch only in a disposable copy.'; exit 1; }
P=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
S=reports/layout/scripts
"$P" "$S/layout.py"
"$P" "$S/replay.py"
"$P" "$S/silk.py"
python3 "$S/rules.py"
sh "$S/verify.sh"
