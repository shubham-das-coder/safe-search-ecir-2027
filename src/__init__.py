import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".venv"
if Path(sys.prefix) != ENV or Path(sys.executable).absolute().parent.parent != ENV:
    raise SystemExit("Run via the project .venv interpreter")
os.environ["HF_HOME"] = str(ROOT / ".cache/hf")
os.environ["MPLCONFIGDIR"] = str(ROOT / ".cache/mpl")
