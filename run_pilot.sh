#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
config="${1:-configs/gpu.yaml}"
for cmd in doctor prepare validate analyze-data build-index; do
  .venv/bin/python -m src.main "$cmd" --config "$config"
done
.venv/bin/python -m pytest -q
.venv/bin/python -m src.main smoke --counterfactual --config "$config"
.venv/bin/python -m src.main pilot --counterfactual --config "$config"
