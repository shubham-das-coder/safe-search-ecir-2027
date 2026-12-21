import argparse
import json
from pathlib import Path

import yaml

from .analysis import analyze
from .common import METHODS, ROOT, R, read
from .data import hashes, prepare
from .experiment import execute, freeze, stamp
from .inference import doctor
from .retrieval import build
from .validation import validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices="doctor prepare validate analyze-data build-index smoke pilot dev200 evaluate analyze freeze full report".split(),
    )
    parser.add_argument("--config", type=Path, default=ROOT / "configs/base.yaml")
    parser.add_argument("--method", choices=METHODS)
    for flag in ("run", "frozen", "resume"):
        parser.add_argument("--" + flag, type=Path)
    parser.add_argument("--reviewed", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(args.config.read_text())
    cmd = args.command
    if cmd == "doctor":
        print(json.dumps(doctor(), indent=2))
    elif cmd == "prepare":
        prepare()
    elif cmd in ("validate", "analyze-data"):
        result = validate()
        if result["issues"]:
            raise SystemExit("see results/validation_report.json")
        if cmd == "analyze-data":
            from .visualization import data_plot

            data_plot()
    elif cmd == "build-index":
        print(build())
    elif cmd == "freeze":
        freeze(cfg, args.run, args.reviewed)
    elif cmd in ("evaluate", "report", "analyze"):
        if not args.run:
            parser.error("--run required")
        if hashes() != read(args.run / "manifest.json")["dataset"]["files"]:
            raise ValueError("dataset drift")
        out = R / (args.run.name + "_" + cmd + "_" + stamp())
        out.mkdir()
        analyze(args.run, out)
    else:
        execute(args, cfg)


if __name__ == "__main__":
    main()
