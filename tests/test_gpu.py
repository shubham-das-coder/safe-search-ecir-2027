import pytest
import torch

from src import gpu, inference
from src.inference import require_gpu
from src.retrieval import build
from src.suppression import replay


def test_no_host_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    for operation in (build, lambda: replay(tmp_path), lambda: gpu.vector([1])):
        with pytest.raises(RuntimeError, match="CUDA"):
            operation()


def test_reject_cpu_tensor():
    with pytest.raises(RuntimeError, match="cuda"):
        gpu.top_indices(torch.ones(3, device="cpu"), False)


def test_ida_needs_cuda_but_not_bf16(monkeypatch, tmp_path):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "is_bf16_supported", lambda **kw: False)
    monkeypatch.setattr(inference, "model_path", lambda cfg: tmp_path)
    (tmp_path / "tokenizer_config.json").write_text("{}")
    cfg = {"backend": "ida"}
    assert inference.settings(cfg)["backend"] == "ida"
    with pytest.raises(RuntimeError, match="BF16"):
        require_gpu(dict(device="cuda:0", dtype="bfloat16"))
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    with pytest.raises(RuntimeError, match="CUDA"):
        require_gpu(cfg)
    with pytest.raises(ValueError, match="backend"):
        require_gpu({"backend": "typo"})
