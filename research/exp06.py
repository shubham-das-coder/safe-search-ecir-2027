"""Compare architectures using the same rankings as experiments 1 through 5."""
import shutil

from .common import save


def share_rankings(root, mode, systems, sources):
    for e in range(1, 6):
        for m in systems:
            for src in sources:
                d = root(6, mode) / m / src
                for p in (root(e, mode) / m / src).glob("*/*.jsonl"):
                    target = d / (f"exp{e}_" + p.parent.name) / p.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if not target.exists():
                        try:
                            target.hardlink_to(p)
                        except OSError:
                            shutil.copyfile(p, target)
                save(d / "shared.json", dict(experiments=list(range(1, 6))))
