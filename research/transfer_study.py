"""Reproduce Experiments 18–20, with optional explicit fetching of static inputs."""

from pathlib import Path
import argparse, subprocess, sys
from .common import digest, C, save
from .sweep import read, np, fuse
from .fetch_transfer import MODEL, BANK, SHA


def invoke(module, *args):
    subprocess.run(
        [sys.executable, "-X", "utf8", "-u", "-m", "research." + module, *args],
        check=True,
    )


def inputs():
    for p, expected in [
        (MODEL / "model.safetensors", SHA),
        (
            BANK / "train.csv",
            "b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b",
        ),
        (
            BANK / "test.csv",
            "d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d",
        ),
    ]:
        if digest(p) != expected:
            raise ValueError(f"Unexpected asset: {p}")
    for base in [BANK, MODEL]:
        for name, sha in read(base / "checksums.json").items():
            assert digest(base / name) == sha


def validate(i):
    import csv

    p = Path(f"results/exp{i}/full")
    files = read(p / "inventory.json")
    for name, sha in files.items():
        assert digest(p / name) == sha, name
    for name in ["summary", "paired"]:
        assert digest(p / (name + ".csv")) == digest(
            Path(f"paper/exp{i}") / (name + ".csv")
        )
    for spec in p.rglob("protocol.json"):
        cfg = read(spec)
        if "mapping" not in cfg:
            for name, sha in cfg.items():
                assert digest(Path(name.replace(chr(92), "/"))) == sha, name
    systems = C["systems"]
    counts = {}
    for path in sorted(p.rglob("map.json")):
        folder = path.parent
        queries = read(folder / "queries.json")
        mapping = read(path)
        n = len(queries)
        assert len(set(queries)) == n
        idx = {s: np.load(folder / (s + ".npy")) for s in systems}
        for s, a in idx.items():
            assert a.shape == (n, 100)
            assert (np.diff(np.sort(a, axis=1), axis=1) > 0).all()
        for a, b, h in zip(idx["bm25"], idx["e5"], idx["hybrid"], strict=True):
            assert np.array_equal(fuse([a, b])[0], h)
        counts[folder.relative_to(p).as_posix()] = dict(
            cases=len(mapping),
            unique_queries=n,
            rankings=n * len(systems),
            condition_rows=sum(map(len, mapping.values())) * len(systems),
        )
    expected = {18: 521, 19: 558, 20: 1547}
    assert sum(x["cases"] for x in counts.values()) == expected[i]
    with (p / "per_question.csv").open(encoding="utf8") as f:
        seen = set()
        for r in csv.DictReader(f):
            key = r["id"], r["variant"], r["system"]
            assert key not in seen
            seen.add(key)
            assert int(r["success"]) == int(
                int(r["hit10"]) and not int(r["stale_hit10"])
            )
            assert 0 <= float(r["exposure10"]) <= 1 and 0 <= float(r["mrr10"]) <= 1
    assert (
        len(seen)
        == {
            18: 521 * 7 * 4,
            19: (308 * 12 + 250 * 5) * 4,
            20: (1239 * 7 + 308 * 9) * 4,
        }[i]
    ), len(seen)
    save(
        Path(f"paper/exp{i}/verified.json"),
        dict(per_question_rows=len(seen), ranking_batches=counts),
    )
    print("verified", i, len(seen), "policy rows", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument(
        "--experiments", nargs="+", type=int, choices=[18, 19, 20], default=[18, 19, 20]
    )
    opts = parser.parse_args()
    if opts.download:
        invoke("fetch_transfer")
    if set(opts.experiments) & {19, 20}:
        inputs()
    for i in sorted(set(opts.experiments)):
        if not opts.verify_only:
            invoke("exp" + str(i))
            if i == 19:
                invoke("transfer_dev")
            if i == 20:
                invoke("semantic_transfer")
            invoke("transfer_report", str(i))
            invoke("transfer_figures", str(i))
        validate(i)


if __name__ == "__main__":
    main()
