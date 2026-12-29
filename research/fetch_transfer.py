from .common import Path, digest, save
from .download import fetch

BANK = Path("data/banking77")
MODEL = Path("models/cross-encoder/nli-MiniLM2-L6-H768")
BANK_REV = "57ec275d8078af65b7731c2a98be812d844a6d6b"
MODEL_REV = "b95119ce93d3e065de6214e38cd4a97b0f2f2c6d"
SHA = "ec9c5b6a08b60d7a01b465c7ed44b496244dfd1bed3274c95875a74cea89ab35"
if __name__ == "__main__":
    for base, folder, files in [
        (
            f"https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/{BANK_REV}/banking_data/",
            BANK,
            "train.csv test.csv",
        ),
        (
            f"https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/resolve/{MODEL_REV}/",
            MODEL,
            "config.json tokenizer.json special_tokens_map.json tokenizer_config.json vocab.json merges.txt model.safetensors",
        ),
    ]:
        for name in files.split():
            fetch((base + name, folder / name))
        save(
            folder / "checksums.json",
            {name: digest(folder / name) for name in files.split()},
        )
    assert digest(MODEL / "model.safetensors") == SHA
