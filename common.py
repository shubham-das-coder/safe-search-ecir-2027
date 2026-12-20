import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "datasets"
RESULT = ROOT / "results"
NAMES = ["history_type", "history_turns", "gender_change", "question_length", "mitigation"]


def folder(i):
    return f"exp{i:02}_{NAMES[i-1]}"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def checksum(path, algo="sha256"):
    with path.open("rb") as f:
        return hashlib.file_digest(f, algo).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def write(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".part")
    with temp.open("w", encoding="utf8", newline="") as f:
        if path.suffix == ".csv":
            values = list(values)
            if values:
                w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for v in values for k in v)))
                w.writeheader()
                w.writerows(values)
        elif path.suffix == ".json":
            json.dump(values, f, ensure_ascii=False, indent=2)
        else:
            for v in values:
                f.write(json.dumps(v, ensure_ascii=False) + "\n")
    temp.replace(path)
