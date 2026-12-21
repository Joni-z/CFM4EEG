"""Construct CfFT, waveform controls, and foundation models with coupling."""
from __future__ import annotations

import torch.nn as nn
from ..paths import expand


def build_model(cfg: dict, input_shape: tuple[int, ...]) -> nn.Module:
    if cfg["model"] in ("cbramod_host", "labram_host"):
        from .foundation_host import build_foundation_host

        return build_foundation_host(cfg, input_shape)
    if cfg["model"] not in ("paclock", "wave_patch_twoaxis", "wave_patch_threeaxis"):
        raise ValueError(
            f"Baseline {cfg['model']!r} must use its original entrypoint under "
            "scripts/rebuild/. Generic baseline construction has been retired."
        )
    from .paclock.build import build_model as build_cfft, load_pretrained_backbone

    channels, length = input_shape[-2:]
    model_config = {
        **cfg.get("model_kwargs", {}),
        "n_channels": channels,
        "seq_len": length,
        "num_classes": cfg["num_classes"],
        "sample_rate": cfg.get("sample_rate", 200),
        "sampling_rate": cfg.get("sample_rate", 200),
        "dataset": cfg["dataset"],
    }
    if cfg["model"] in ("wave_patch_twoaxis", "wave_patch_threeaxis"):
        if cfg.get("checkpoint"):
            raise ValueError("Waveform-patch control is trained from scratch")
        from .wave_patch import WavePatchTwoAxis, WavePatchThreeAxis
        model_class = WavePatchTwoAxis if cfg["model"] == "wave_patch_twoaxis" else WavePatchThreeAxis
        return model_class(model_config)
    model = build_cfft(model_config)
    checkpoint = cfg.get("checkpoint")
    if checkpoint:
        report = load_pretrained_backbone(
            model, expand(checkpoint),
            exclude=tuple(cfg.get("checkpoint_exclude", ())),
        )
        print(f"[CfFT] loaded {len(report['loaded'])} tensors from {checkpoint}; "
              f"skipped shapes: {report['skipped_shape']}; "
              f"excluded: {report['skipped_excluded']}")
    source_gate = cfg.get("source_gate_checkpoint")
    if source_gate:
        # Transfer a trained source gate (network and tables) and keep it fixed.
        import torch
        state = torch.load(expand(source_gate), map_location="cpu", weights_only=False)["model"]
        gate = {k: v for k, v in state.items() if k.startswith("frontend.source_gate_")}
        own = {k for k in model.state_dict() if k.startswith("frontend.source_gate_")}
        if not gate or set(gate) != own:
            raise ValueError("source_gate_checkpoint does not match this model's source gate")
        model.load_state_dict(gate, strict=False)
        for name, parameter in model.named_parameters():
            if name in gate:
                parameter.requires_grad_(False)
        print(f"[CfFT] frozen source gate ({len(gate)} tensors) from {source_gate}")
    return model


def count_params(model: nn.Module) -> float:
    return sum(parameter.numel() for parameter in model.parameters()) / 1e6
