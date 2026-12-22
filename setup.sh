#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  if command -v python3.12 >/dev/null; then python3.12 -m venv .venv
  else python3.11 -m venv .venv; fi
fi
cuda="${1:-cu128}"
[[ "$cuda" == cu126 || "$cuda" == cu128 ]] || exit 2
torch_options=("torch==2.8.0+$cuda" --extra-index-url "https://download.pytorch.org/whl/$cuda")
.venv/bin/python -m pip install -r requirements.txt "${torch_options[@]}"
.venv/bin/python -m pip check
.venv/bin/python -m src.main doctor --config "${2:-configs/gpu.yaml}"
