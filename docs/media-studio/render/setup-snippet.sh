#!/usr/bin/env bash
# Candidate setup-script lines for the deterministic render lane. NOT applied to any environment.
# Verified route on Ubuntu 24.04 / Python 3.13 (Blender via the `bpy` wheel; Manim via pip).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
RENDER_HOME="${RENDER_HOME:-/opt/render-lane}"      # keep large files outside the repo
apt-get update -qq
apt-get install -y -qq ffmpeg libcairo2-dev libpango1.0-dev pkg-config python3-dev python3-venv build-essential fonts-dejavu-core
[ -d "$RENDER_HOME/venv" ] || python3 -m venv "$RENDER_HOME/venv"
"$RENDER_HOME/venv/bin/pip" install -q bpy manim
apt-get clean && rm -rf /var/lib/apt/lists/*
"$RENDER_HOME/venv/bin/python" -c "import bpy, manim; print('bpy', bpy.app.version_string, 'manim', manim.__version__)"
