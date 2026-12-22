import torch

from .gpu import DEVICE, vector


def bootstrap(pairs):
    if not pairs:
        return None, None, None
    groups = {}
    indices = [groups.setdefault(c, len(groups)) for c, _ in pairs]
    values = vector([d for _, d in pairs])
    ix = torch.tensor(indices, device=DEVICE)
    # Stable segmented reductions avoid nondeterministic floating atomic adds.
    order = ix.argsort(stable=True)
    counts = torch.unique_consecutive(ix[order], return_counts=True)[1]
    sums = torch.segment_reduce(values[order], "sum", lengths=counts)
    rng = torch.Generator(device=DEVICE).manual_seed(42)
    draws = torch.randint(
        len(groups), (2000, len(groups)), generator=rng, device=DEVICE
    )
    samples = sums[draws].sum(1) / counts[draws].sum(1)
    return (values.mean().item(), *samples.quantile(vector([0.025, 0.975])).tolist())
