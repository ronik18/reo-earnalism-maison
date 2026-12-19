#!/usr/bin/env bash
# Usage: render.sh SHOT [render.py options]   e.g.  render.sh 9   |   render.sh 9 --still 0 3 8
# Needs a Python with manim (default: the scratch render venv; override with VECTOR_PY).
set -euo pipefail
PY="${VECTOR_PY:-/tmp/claude-0/s/225564268549/scratchpad/render/venv/bin/python}"
exec "$PY" "$(dirname "$0")/render.py" "$@"
