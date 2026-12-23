#!/bin/sh
cd "$(dirname "$0")" || exit 1
export RML_PYTHON="${RML_PYTHON:-$(command -v python3)}"
exec ./RMLBench
