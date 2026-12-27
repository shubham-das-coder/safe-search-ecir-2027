from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, sys

REV = "6ab17a1775d47e34ab11477e135756485ba37c5f"
MODELS = {
    "BAAI/bge-small-en-v1.5": "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
    "intfloat/e5-small-v2": "ffb93f3bd4047442299a41ebb6fa998a38507c52",
}


def fetch(pair):
    url, path = pair
    p = Path(path)
    if p.exists():
        return
    p.parent.mkdir(exist_ok=True, parents=True)
    tmp = str(p) + ".part"
    subprocess.run(
        ["curl.exe", "-fsSL", "--retry", "6", "-C", "-", url, "-o", tmp], check=True
    )
    Path(tmp).replace(p)
    print(p, flush=True)


def download(which="all"):
    jobs = []
    if which != "models":
        for group, names in [
            ("benchmark", "dev train test"),
            ("corpus", "coral orquac topiocqa"),
        ]:
            for name in names.split():
                key = f"{group}/{name}.jsonl"
                jobs.append(
                    (
                        f"https://huggingface.co/datasets/mohammed933/ConvRevise/resolve/{REV}/{key}",
                        "data/" + key,
                    )
                )
    if which != "data":
        for model in ["intfloat/e5-small-v2", "BAAI/bge-small-en-v1.5"]:
            for (
                file
            ) in "config.json tokenizer.json tokenizer_config.json vocab.txt model.safetensors".split():
                jobs.append(
                    (
                        f"https://huggingface.co/{model}/resolve/{MODELS[model]}/{file}",
                        f"models/{model}/{file}",
                    )
                )
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, jobs))
    from .common import digest, json

    expected = json.loads(Path("assets.json").read_text())
    for _, p in jobs:
        if digest(p) != expected[p]:
            raise ValueError("Asset checksum mismatch: " + p)


if __name__ == "__main__":
    download(*sys.argv[1:])
