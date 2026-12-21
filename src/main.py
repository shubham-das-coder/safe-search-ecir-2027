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
        choices="doctor prepare validate analyze-data build-index run smoke pilot dev200 evaluate analyze freeze full report".split(),
    )
    parser.add_argument("--config", type=Path)
    parser.add_argument("--method", choices=METHODS)
    for flag in ("run", "frozen", "resume"):
        parser.add_argument("--" + flag, type=Path)
    parser.add_argument("--reviewed", action="store_true")
    parser.add_argument(
        "--rows",
        type=int,
        help="First N questions per method (run only, default all dev rows)",
    )
    parser.add_argument("--top-k", type=int, choices=range(1, 11), default=5)
    parser.add_argument("--answer-tokens", type=int, default=128)
    args = parser.parse_args()
    if args.rows is not None and (args.command != "run" or args.rows < 1):
        parser.error("--rows requires run and a positive integer")
    if not 1 <= args.answer_tokens <= 1024:
        parser.error("--answer-tokens must be between 1 and 1024")
    default = "rag.yaml" if args.command == "run" else "base.yaml"
    cfg = yaml.safe_load((args.config or ROOT / "configs" / default).read_text())
    cfg.update(top_k=args.top_k, answer_tokens=args.answer_tokens)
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
