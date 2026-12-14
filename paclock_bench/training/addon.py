"""Add-on training on a frozen reference model (off unless the config asks).

``init_checkpoint`` loads every tensor of a trained reference into a model that
has a few extra, neutrally initialized parameters; ``trainable_parameters``
freezes everything else. Plan: experiments/audits/frozen-addon-plan-20261215.md.
"""
from __future__ import annotations

from fnmatch import fnmatchcase

import torch


def load_init_checkpoint(model: torch.nn.Module, path: str, new_parameters) -> dict:
    """Load a reference checkpoint into ``model``; only ``new_parameters`` may be absent.

    The checkpoint must hold exactly the model's state minus the listed names,
    with equal shapes, and every loaded tensor is compared after loading.
    """
    saved = torch.load(path, map_location="cpu", weights_only=False)
    state = saved["model"] if isinstance(saved, dict) and "model" in saved else saved
    own = model.state_dict()
    new = set(new_parameters or ())
    missing, unexpected = set(own) - set(state), set(state) - set(own)
    if missing != new or unexpected:
        raise ValueError(
            f"init_checkpoint mismatch: absent from checkpoint {sorted(missing)}, "
            f"declared new {sorted(new)}, not in model {sorted(unexpected)}")
    wrong = [k for k, v in state.items() if own[k].shape != v.shape]
    if wrong:
        raise ValueError(f"init_checkpoint shape mismatch: {wrong}")
    result = model.load_state_dict(state, strict=False)
    if set(result.missing_keys) != new or result.unexpected_keys:
        raise ValueError("init_checkpoint was not loaded as declared")
    loaded = model.state_dict()
    differing = [k for k, v in state.items()
                 if not torch.equal(loaded[k].cpu(), v.to(loaded[k].dtype))]
    if differing:
        raise ValueError(f"init_checkpoint tensors differ after loading: {differing}")
    return {"loaded": len(state), "new": sorted(new)}


def freeze_except(model: torch.nn.Module, patterns) -> list[str]:
    """Leave only parameters whose name matches a pattern trainable; return their names."""
    patterns = list(patterns)
    if not patterns:
        raise ValueError("trainable_parameters must not be empty")
    names = [name for name, _ in model.named_parameters()]
    unused = [p for p in patterns if not any(fnmatchcase(n, p) for n in names)]
    if unused:
        raise ValueError(f"trainable_parameters match nothing: {unused}")
    trainable = []
    for name, parameter in model.named_parameters():
        keep = any(fnmatchcase(name, p) for p in patterns)
        parameter.requires_grad_(keep)
        if keep:
            trainable.append(name)
    return trainable
