#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
export DEMO_MODE=1
echo "Open http://127.0.0.1:8000 in the browser."
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
