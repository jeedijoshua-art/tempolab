#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3.12}
command -v "$PYTHON" >/dev/null || { echo 'Python 3.12 is required (or set PYTHON to a compatible interpreter).'; exit 1; }
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
for exe in ffmpeg ffprobe; do
    command -v "$exe" >/dev/null || { echo "$exe is required for decoding."; exit 1; }
done
