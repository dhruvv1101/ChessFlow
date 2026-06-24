#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-./venv/bin/python}"

"$PYTHON_BIN" -m pip install pyinstaller
"$PYTHON_BIN" -m PyInstaller \
  --noconfirm \
  --windowed \
  --name ChessFlow \
  --add-data "assets:assets" \
  --add-data "data:data" \
  launcher.py
