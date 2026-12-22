import argparse
import json
import math
import os
from pathlib import Path

import yaml

from .gpu import require_cuda
from .analysis import analyze
from .common import METHODS, ROOT, R, read
from .data import hashes, prepare
from .experiment import execute, freeze, stamp
from .inference import doctor, require_gpu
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
        "--all-test-tiers",
        action="store_true",
        help="Include all six test tiers in the pilot/freeze/full protocol",
    )
    parser.add_argument(
        "--rows",
        type=int,
        help="First N questions per method (run only, default all dev rows)",
    )
    parser.add_argument("--top-k", type=int, choices=range(1, 11), default=5)
    parser.add_argument("--answer-tokens", type=int, default=128)
    parser.add_argument(
        "--counterfactual",
        action="store_true",
        help="Run four additional history controls",
    )
    parser.add_argument("--penalty", type=float, default=0.5)
    parser.add_argument(
        "--tier",
        choices=[
            "Correction",
            "Follow-up",
            "Self-repair",
            "Value revision",
            "Return-1",
            "Return-2+",
        ],
    )
    args = parser.parse_args()
    if args.all_test_tiers and args.command not in ("pilot", "freeze", "full"):
        parser.error("--all-test-tiers requires pilot, freeze or full")
    if args.tier and args.command != "run":
        parser.error("--tier requires run")
    if not math.isfinite(args.penalty) or not 0 <= args.penalty <= 1:
        parser.error("--penalty must be in [0,1]")
    if args.rows is not None and (args.command != "run" or args.rows < 1):
        parser.error("--rows requires run and a positive integer")
    if not 1 <= args.answer_tokens <= 1024:
        parser.error("--answer-tokens must be between 1 and 1024")
    default = "gpu.yaml"
    cfg = yaml.safe_load((args.config or ROOT / "configs" / default).read_text())
    if args.all_test_tiers:
        cfg["all_test_tiers"] = True
    cfg.update(
        counterfactual=args.counterfactual,
        penalty=args.penalty,
        tier=args.tier,
        top_k=args.top_k,
        answer_tokens=args.answer_tokens,
    )
    cmd = args.command
    if cmd not in ("doctor", "prepare"):
        require_cuda()
    if cmd == "doctor":
        info = doctor()
        info["backend"] = cfg.get("backend", "local")
        if info["backend"] == "ida":
            info["ida_key_present"] = bool(os.environ.get("IDA_LLM_API_KEY"))
        print(json.dumps(info, indent=2))
        require_gpu(cfg)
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
        if (args.run / "counterfactual.csv").exists():
            from .controls import compare, CONDITIONS

            for name in CONDITIONS:
                (out / name).mkdir()
                analyze(args.run / name, out / name)
            compare(args.run, out)
    else:
        require_gpu(cfg)
        if cfg.get("backend") == "ida" and not os.environ.get("IDA_LLM_API_KEY"):
            parser.error("Set IDA_LLM_API_KEY before starting IDA inference")
        execute(args, cfg)


if __name__ == "__main__":
    main()
