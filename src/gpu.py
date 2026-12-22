"""Explicit CUDA placement for numerical work. No CPU fallback."""

import torch

DEVICE = torch.device("cuda:0")


def require_cuda():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA device 0 required. CPU fallback is disabled.")


def vector(values):
    require_cuda()
    return torch.as_tensor(values, device=DEVICE, dtype=torch.float64)


def total(values):
    return vector(values).sum().item()


def top_indices(values, positive_only):
    """The index is in document ID order, so stable ties preserve ID order."""
    if values.device != DEVICE:
        raise RuntimeError("Ranking requires cuda:0")
    best = torch.argsort(values, descending=True, stable=True)[:10]
    if positive_only:
        best = best[values[best] > 0]
    return best
