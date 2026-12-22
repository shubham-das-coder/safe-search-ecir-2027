import platform
import re
import shutil
import subprocess
import sys

import psutil
import torch
import transformers

from .common import ROOT, C, digest
from .download import sha
from .gpu import require_cuda
from .prompting import EXTRA, SHARED


def doctor():
    gpu = None
    if shutil.which("nvidia-smi"):
        gpu = subprocess.run(
            ["nvidia-smi"], capture_output=True, text=True
        ).stdout.split("Processes:")[0]
    return dict(
        os=platform.platform(),
        python=sys.version,
        executable=sys.executable,
        torch=torch.__version__,
        cuda=torch.version.cuda,
        cuda_available=torch.cuda.is_available(),
        native_bf16=torch.cuda.is_available()
        and torch.cuda.is_bf16_supported(including_emulation=False),
        gpu=gpu,
        ram_GiB=psutil.virtual_memory().total / 2**30,
        available_GiB=psutil.virtual_memory().available / 2**30,
    )


def model_path(cfg):
    return C / "models" / cfg["model"] / cfg["revision"]


def require_gpu(cfg):
    backend = cfg.get("backend", "local")
    if backend == "ida":
        require_cuda()
        return
    if backend != "local":
        raise ValueError("Expected local or ida inference backend")
    if (
        cfg.get("dtype") != "bfloat16"
        or cfg.get("device") != "cuda:0"
        or cfg.get("quantization") is not None
    ):
        raise ValueError("Use cuda:0, bfloat16 and no quantization")
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported(
        including_emulation=False
    ):
        raise RuntimeError(
            "Native BF16 CUDA GPU required. No CPU, emulation or FP16 fallback."
        )


def settings(cfg):
    require_gpu(cfg)
    if cfg.get("backend") == "ida":
        path = model_path(cfg)
        if not (path / "tokenizer_config.json").exists():
            raise FileNotFoundError("Missing tokenizer. Run src.download for " + str(path))
        return dict(
            **cfg,
            files={p.name: sha(p) for p in path.iterdir() if p.is_file()},
            transformers=transformers.__version__,
            seed=42,
            max_input=2048,
            max_new=64,
            greedy=True,
            thinking=False,
            shared=digest(SHARED),
            extra=digest(EXTRA),
            code={f: sha(ROOT / "src" / f) for f in ("prompting.py", "api.py")},
        )
    path = model_path(cfg)
    if (
        not list(path.glob("*.safetensors"))
        or not (path / "tokenizer_config.json").exists()
        or list(path.glob("*.part"))
    ):
        raise FileNotFoundError(
            "Missing local snapshot. Run src.download explicitly for " + str(path)
        )
    return dict(
        **cfg,
        resolved="cuda:0",
        files={p.name: sha(p) for p in path.iterdir() if p.is_file()},
        torch=str(torch.__version__),
        transformers=transformers.__version__,
        seed=42,
        max_input=2048,
        max_new=64,
        greedy=True,
        thinking=False,
        shared=digest(SHARED),
        extra=digest(EXTRA),
        code={f: sha(ROOT / "src" / f) for f in ("prompting.py", "inference.py")},
    )


def checked(query, text, reason=None):
    text = text.strip()
    if not reason and (
        not text
        or len(text.splitlines()) != 1
        or not any(c.isalnum() for c in text)
        or re.search(
            r"<[/|]?think|<\||^(?:answer|(?:rewritten |search )?query|here is|the answer is)\s*[: ]",
            text,
            re.I,
        )
    ):
        reason = "invalid format"
    return dict(query=query if reason else text, fallback=reason)


class Engine:
    def __init__(self, cfg):
        if cfg.get("backend", "local") != "local":
            raise ValueError("Local engine requires local configuration")
        torch.manual_seed(42)
        torch.set_num_threads(cfg["threads"])
        path = model_path(cfg)
        self.tokenizer = transformers.AutoTokenizer.from_pretrained(
            path, local_files_only=True, padding_side="left"
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        require_gpu(cfg)
        self.model = (
            transformers.AutoModelForCausalLM.from_pretrained(
                path,
                local_files_only=True,
                use_safetensors=True,
                dtype=torch.bfloat16,
            )
            .eval()
            .to("cuda:0")
        )
        if any(
            p.device.type != "cuda" or p.dtype != torch.bfloat16
            for p in self.model.parameters()
        ):
            raise RuntimeError("Expected CUDA BF16 model parameters")
        self.cfg = cfg

    @torch.inference_mode()
    def generate(self, batch, *, answer_tokens=None):
        tok = self.tokenizer
        inputs = tok.pad(
            [dict(input_ids=item[0]) for item in batch],
            return_tensors="pt",
            return_attention_mask=True,
        ).to(self.model.device)
        width = inputs.input_ids.shape[1]
        eos = self.model.generation_config.eos_token_id
        config = transformers.GenerationConfig(
            do_sample=False,
            num_beams=1,
            max_new_tokens=answer_tokens or 64,
            pad_token_id=tok.pad_token_id,
            eos_token_id=eos,
        )
        outputs = self.model.generate(
            **inputs,
            generation_config=config,
            use_model_defaults=False,
            do_sample=False,
            num_beams=1,
        )[:, width:].tolist()
        stops = eos if isinstance(eos, list) else [eos]
        if answer_tokens:
            out = outputs[0]
            text = tok.decode(out, skip_special_tokens=True).strip()
            status = (
                "truncated"
                if not set(out).intersection(stops)
                else (
                    "empty"
                    if not text
                    else "abstained"
                    if text.upper().rstrip(".") == "UNANSWERABLE"
                    else "generated"
                )
            )
            return dict(answer=text, status=status, output_tokens=len(out))
        return [
            checked(
                q,
                tok.decode(out, skip_special_tokens=True),
                None if set(out).intersection(stops) else "length limit",
            )
            for (_, q), out in zip(batch, outputs)
        ]
