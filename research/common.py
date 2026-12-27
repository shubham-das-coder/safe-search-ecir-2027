from pathlib import Path
import json, yaml, hashlib, random
from collections import defaultdict, Counter

C = yaml.safe_load(Path("config.yaml").read_text())


def rows(path):
    with open(path, encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def save(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf8"
    )
    tmp.replace(p)


def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def benchmark(split):
    return list(rows(f"data/benchmark/{split}.jsonl"))


def corpus(src):
    return rows(f"data/corpus/{src}.jsonl")


def passage(d):
    return " ".join(filter(None, [d["title"], d["section"], d["text"]]))


def stratify(xs, n):
    rng = random.Random(C["seed"])
    groups = defaultdict(list)
    for x in xs:
        groups[x["source"], x["tier"]].append(x)
    for group in groups.values():
        rng.shuffle(group)
    used = Counter()
    out = []
    for i in range(min(n, len(xs))):
        k = max(
            (k for k, g in groups.items() if used[k] < len(g)),
            key=lambda k: (not used[k], len(groups[k]) * n / len(xs) - used[k]),
        )
        out.append(groups[k][used[k]])
        used[k] += 1
    return out
