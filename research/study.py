"""Resume complete sample first, then full, using one model at a time."""

from .common import *
from .download import download
from .validation import validate
from .pipeline import run
from .indexing import build
from .report import report
import time


def study():
    download()
    validate()
    for mode in ("sample", "full"):
        for system in ("bm25", "e5", "hybrid", "bge"):
            for src in ("orquac", "coral", "topiocqa"):
                t = time.perf_counter()
                print(mode, system, src, flush=True)
                build([system], [src])
                run(mode, [system], [src], list(range(1, 9)))
                print("seconds", time.perf_counter() - t, flush=True)
            report(mode)


if __name__ == "__main__":
    study()
