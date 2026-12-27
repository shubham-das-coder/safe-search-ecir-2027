"""Isolate FAISS' OpenMP runtime from the Windows PyTorch runtime."""

import sys, json, subprocess
from pathlib import Path
import numpy as np


def launch(p, threads, *args):
    return [
        sys.executable,
        str(Path(__file__).resolve()),
        str(p),
        str(threads),
        *map(str, args),
    ]


class Flat:
    def __init__(self, p, threads):
        self.proc = subprocess.Popen(
            launch(p, threads), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        )
        self.ntotal = int(self.proc.stdout.readline())

    def request(self, *args):
        self.proc.stdin.write(json.dumps(args) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def search(self, vec, k):
        a, b = self.request("search", vec.tolist(), k)
        return np.asarray(a, dtype="float32"), np.asarray(b)

    def reconstruct_batch(self, ids):
        return np.asarray(self.request("vectors", ids.tolist()), dtype="float32")

    def close(self):
        self.proc.stdin.close()
        self.proc.wait()
        self.proc.stdout.close()
        if self.proc.returncode:
            raise RuntimeError("FAISS subprocess failed")


def write(p, threads, n, d):
    subprocess.run(launch(p, threads, n, d), check=True)


if __name__ == "__main__":
    import faiss

    p = Path(sys.argv[1])
    faiss.omp_set_num_threads(int(sys.argv[2]))
    if len(sys.argv) > 3:
        n, d = map(int, sys.argv[3:])
        index = faiss.IndexFlatIP(d)
        index.add(np.memmap(p / "vectors.f32", mode="r", dtype="float32", shape=(n, d)))
        faiss.write_index(index, str(p / "flat.faiss"))
    else:
        index = faiss.read_index(str(p / "flat.faiss"))
        print(index.ntotal, flush=True)
        for line in sys.stdin:
            op, value, *args = json.loads(line)
            if op == "search":
                out = [
                    a.tolist()
                    for a in index.search(np.asarray(value, dtype="float32"), args[0])
                ]
            else:
                out = index.reconstruct_batch(np.asarray(value, dtype="int64")).tolist()
            print(json.dumps(out), flush=True)
