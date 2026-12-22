import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

from . import ROOT

REV = "6ab17a1775d47e34ab11477e135756485ba37c5f"
DATA = "datasets/mohammed933/ConvRevise"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(repo, revision, names, dest):
    dest.mkdir(exist_ok=True, parents=True)
    api = repo if repo.startswith("datasets/") else "models/" + repo
    base = "https://huggingface.co/"
    with urlopen(
        base + "api/" + api + "/revision/" + revision + "?blobs=true", timeout=90
    ) as f:
        info = json.load(f)
    if info["sha"] != revision or not set(names).issubset(
        {item["rfilename"] for item in info["siblings"]}
    ):
        raise ValueError("unexpected repository revision or file list")
    for item in info["siblings"]:
        name = item["rfilename"]
        if name not in names:
            continue
        path = dest / Path(name).name
        tmp = path.with_suffix(path.suffix + ".part")

        def valid(p):
            if not p.exists() or p.stat().st_size != item["size"]:
                return False
            if "lfs" in item:
                return sha(p) == item["lfs"]["sha256"]
            return (
                hashlib.sha1(
                    b"blob " + str(item["size"]).encode() + bytes(1) + p.read_bytes()
                ).hexdigest()
                == item["blobId"]
            )

        if valid(path):
            continue
        print(name, item["size"], flush=True)
        for i in range(6):
            try:
                n = tmp.stat().st_size if tmp.exists() else 0
                if n >= item["size"]:
                    n = 0
                req = Request(
                    base
                    + repo
                    + "/resolve/"
                    + revision
                    + "/"
                    + name
                    + "?download=true&attempt="
                    + str(i),
                    headers={"Range": f"bytes={n}-"} if n else {},
                )
                with (
                    urlopen(req, timeout=120) as r,
                    tmp.open("ab" if r.status == 206 and n else "wb") as f,
                ):
                    while chunk := r.read(1024**2):
                        f.write(chunk)
                if not valid(tmp):
                    raise ValueError("incomplete or invalid checksum")
                tmp.replace(path)
                break
            except Exception as e:
                print(e, flush=True)
                if i == 5:
                    raise
                time.sleep(2 + i)


if __name__ == "__main__":
    if sys.argv[1] == "data":
        fetch(
            DATA,
            REV,
            ["benchmark/" + s + ".jsonl" for s in ("train", "dev", "test")]
            + ["corpus/topiocqa.jsonl"],
            ROOT / ".cache/staging",
        )
    else:
        import yaml

        cfg = yaml.safe_load(Path(sys.argv[1]).read_text())
        repo, rev = cfg["model"], cfg["revision"]
        with urlopen(
            "https://huggingface.co/api/models/" + repo + "/revision/" + rev
        ) as f:
            names = [
                x["rfilename"]
                for x in json.load(f)["siblings"]
                if "/" not in x["rfilename"]
                and x["rfilename"].endswith(
                    (".json", ".safetensors", ".txt", ".model", ".jinja")
                )
                # The API holds the weights. Only the tokenizer is needed here.
                and not (cfg.get("backend") == "ida" and "safetensors" in x["rfilename"])
            ]
        fetch(repo, rev, names, ROOT / ".cache/models" / repo / rev)
