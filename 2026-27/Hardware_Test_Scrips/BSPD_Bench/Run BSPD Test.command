#!/bin/sh
# macOS: double-click to open the BSPD bench GUI.
cd "$(dirname "$0")" || exit 1
py=python3
if [ -x .venv/bin/python ]; then py=.venv/bin/python; fi
exec "$py" bspd_gui.py "$@"
