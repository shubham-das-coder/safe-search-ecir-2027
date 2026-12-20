import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "datasets"


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def checksum(path, algo="sha256"):
    with path.open("rb") as f:
        return hashlib.file_digest(f,algo).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def write(path, values):
    if path.suffix != ".jsonl":
        raise ValueError("Expected a JSONL path")
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix(".jsonl.part")
    with temp.open("w",encoding="utf8",newline="\n") as f:
        for v in values:
            f.write(json.dumps(v,ensure_ascii=False,allow_nan=False)+"\n")
    temp.replace(path)
