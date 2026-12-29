from .common import Path, digest
from .download import fetch

MODEL = Path("models/castorini/t5-base-canard")
REV = "f0f21fc4cae5dc130d97e4fa4dc07d7710875b7b"
SHA = "20ef24eaf607954379a4e4d0e2d5a5b53882c8a1e44b012183582dd04eb27460"

if __name__ == "__main__":
    for name in [
        "config.json",
        "spiece.model",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "pytorch_model.bin",
    ]:
        fetch(
            (
                f"https://huggingface.co/castorini/t5-base-canard/resolve/{REV}/{name}",
                MODEL / name,
            )
        )
    if digest(MODEL / "pytorch_model.bin") != SHA:
        raise ValueError("Unexpected model checksum")
