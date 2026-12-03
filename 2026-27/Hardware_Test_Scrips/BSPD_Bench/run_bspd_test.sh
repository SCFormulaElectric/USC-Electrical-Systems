#!/bin/sh
# Linux: open the BSPD bench GUI (add --simulate to try it without hardware).
cd "$(dirname "$0")" || exit 1
py=python3
if [ -x .venv/bin/python ]; then py=.venv/bin/python; fi
exec "$py" bspd_gui.py "$@"
