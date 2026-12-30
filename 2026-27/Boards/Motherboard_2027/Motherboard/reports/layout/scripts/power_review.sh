#!/bin/sh
# From the full KiCad project root, on the review machine.
set -eu
L=reports/layout
W=${1:-"$(mktemp -d)"}
PY=${POWER_PY:-/opt/homebrew/opt/python@3.11/libexec/bin/python3}
echo "Power mesh work directory  $W"
"$PY" "$L/scripts/power_dc.py" --workspace "$W"
"$PY" "$L/scripts/power_dc.py" --workspace "$W" --reuse --px 20 --main-only --output "$L/power-dc-fine.csv"
"$PY" "$L/scripts/power_dc.py" --workspace "$W" --reuse --px 20 --select K106.5,K105.5,K104.5 --output "$L/power-dc-contact-fine.csv"
"$PY" "$L/scripts/power_dc.py" --workspace "$W" --reuse --outer-um 70 --output "$L/power-dc-70um.csv"
"$PY" "$L/scripts/power_summary.py"
