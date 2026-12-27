"""Run extended studies without modifying the archived experiments 1–8."""

from importlib import import_module
from .common import rows, digest, C
from .probes import output, corrections, retrieve
from .probe_report import report
from .exp09 import LAGS


def load_unique(path):
    records = {}
    for r in rows(path):
        if r["id"] in records:
            raise ValueError(f"Duplicate ID {r['id']}")
        records[r["id"]] = r
    return records


class Reviewed:
    def __init__(self, exp, records):
        self.exp = exp
        self.records = records

    def variants(self, x):
        r = self.records[x["tier"]]
        if self.exp == 9:
            t = r["lag"]
            if t not in LAGS:
                raise ValueError(t)
            yield f"lag{t}", x["question"], x["history"], dict(lag=t, synthetic=False)
        else:
            yield r["variant"], x["question"], x["history"], dict(synthetic=False)


def labelled_cases(path, exp, sources, mode):
    data = [r for r in rows(path) if r["source"] in sources]
    if not data:
        raise ValueError("No labelled cases for requested sources")
    for x in data:
        if not x["gold_passages"] or not (
            x.get("stale_passages") or x.get("confirmed_empty")
        ):
            raise ValueError("Reviewed rows require gold and assessed stale passages")
        if set(x["gold_passages"]) & set(x["stale_passages"]):
            raise ValueError("Overlapping passage labels")
    if mode == "sample":
        keys = list(dict.fromkeys(x["id"] for x in data))[: C["sample"]]
        data = [x for x in data if x["id"] in keys]
    if exp in (9, 11):
        # Keep the trajectory ID in the ranking and a separate key for per-turn labels.
        seen = set()
        for x in data:
            key = x["id"], x["lag" if exp == 9 else "variant"]
            if key in seen:
                raise ValueError("Duplicate trajectory checkpoint")
            seen.add(key)
    elif len(set(r["id"] for r in data)) != len(data):
        raise ValueError("Each intervention case needs a unique ID")
    return data


def execute(exp, a):
    module = import_module(f".exp{exp:02}", __package__)
    root = output(exp, a.mode)
    if a.cases:
        if exp not in (9, 11, 16):
            raise ValueError("--cases applies to experiments 9, 11 and 16")
        root = root / "reviewed" / digest(a.cases)[:12]
    if a.annotations and exp in (10, 11, 14):
        root = root / "annotated" / digest(a.annotations)[:12]
    if a.action != "report":
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        if a.cuda and device != "cuda":
            raise RuntimeError("CUDA required")
        labels = load_unique(a.annotations) if a.annotations else {}
        data = corrections(a.mode, a.sources)
        if a.cases:
            data = labelled_cases(a.cases, exp, a.sources, a.mode)
        root.mkdir(parents=True, exist_ok=True)
        if exp == 10:
            module.run(
                data,
                root,
                a.mode,
                a.systems,
                a.sources,
                a.generator_device or device,
                a.generators,
                labels,
                not a.without_intervention,
            )
        elif exp == 16:
            module.run(data, root, a.systems, a.sources, device, a.cross_encoder)
        else:
            if a.cases:
                # clean() passes the tier through, so use it as a per-row lookup key.
                lookup = {str(i): x.copy() for i, x in enumerate(data)}
                for i, x in enumerate(data):
                    x["tier"] = str(i)
                module = Reviewed(exp, lookup)
            elif exp == 11:
                if a.annotations:
                    data = [x for x in data if x["id"] in labels]
                data = list(module.build(data, labels))
            elif exp == 14 and a.annotations:
                sim = module.similarity

                class Ratings:
                    @staticmethod
                    def variants(x):
                        if x["id"] in labels:
                            item = sim(x["question"], labels[x["id"]]["similarity"])
                            if item:
                                group, score = item
                                yield group, x["question"], x["history"], dict(
                                    rating=score
                                )

                module = Ratings
            elif exp == 14:
                module = module.SemanticGroups(data, a.cuda)
            if not data:
                raise ValueError("No eligible cases")
            retrieve(exp, module, a.mode, a.systems, a.sources, device=="cuda", data, root)
    if exp == 10:
        module.report(root)
    else:
        report(root, exp)
    print("Results", root, flush=True)
