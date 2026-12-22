import hashlib
import json
import os

from . import ROOT

D = ROOT / "dataset"
R = ROOT / "results"
C = ROOT / ".cache"
R.mkdir(exist_ok=True)
C.mkdir(exist_ok=True)
TIERS = ["Follow-up", "Correction", "Return-1", "Return-2+"]
METHODS = [
    "raw_query",
    "full_history",
    "recent_history",
    "correction_aware",
    "contrastive",
]


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def rows(p):
    with p.open(encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def save(p, obj, lines=False):
    tmp = p.with_name(p.name + ".tmp" + str(os.getpid()))
    with tmp.open("w", encoding="utf8", newline="\n") as f:
        if lines:
            for row in obj:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        else:
            json.dump(obj, f, ensure_ascii=False, indent=2)
    tmp.replace(p)
