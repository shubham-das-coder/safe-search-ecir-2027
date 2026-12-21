#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  if command -v python3.12 >/dev/null; then python3.12 -m venv .venv
  else python3.11 -m venv .venv; fi
fi
torch_options=()
if command -v nvidia-smi >/dev/null; then
  gpu=$(nvidia-smi --query-gpu=compute_cap,driver_version --format=csv,noheader,nounits | head -n 1) || gpu=""
  if [[ "$gpu" =~ ^([7-9])\.[0-9]+,[[:space:]]*([0-9]+)\. ]] && (( BASH_REMATCH[2] >= 560 )); then
    torch_options=("torch==2.8.0+cu126" --extra-index-url https://download.pytorch.org/whl/cu126)
  fi
fi
.venv/bin/python -m pip install -r requirements.txt "${torch_options[@]}"
.venv/bin/python -m pip check
.venv/bin/python -m src.main doctor
