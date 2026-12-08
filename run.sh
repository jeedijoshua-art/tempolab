#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo 'Run ./setup.sh first.'; exit 1; }
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8000}"
