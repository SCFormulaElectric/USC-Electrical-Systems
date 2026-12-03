#!/bin/sh
cd "$(dirname "$0")" || exit 1
for py in .venv/bin/python python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3 /Library/Frameworks/Python.framework/Versions/3.12/bin/python3; do
    if "$py" -c 'import tkinter, tomllib' 2>/dev/null; then
        exec "$py" bspd_gui.py --five-faults "$@"
    fi
done
echo "The BSPD GUI needs Python 3.11 or newer with Tk." >&2
exit 1
