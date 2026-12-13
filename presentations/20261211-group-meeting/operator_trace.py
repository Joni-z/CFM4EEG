"""Trace one real TUEV window through the trained CfFT operator.

Saves every intermediate of the tokenizer for one electrode: the learned Sinc
bands, Hilbert phase and envelope, the local PAC moment Z per 0.25 s patch,
and the paired envelope/waveform content before and after the rotation. The
output holds raw EEG, so it stays under .local and is never committed.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.models.build import build_model  # noqa: E402
from paclock_bench.models.paclock.frontend.analytic import hilbert, phase_amplitude  # noqa: E402
from paclock_bench.models.paclock.frontend.triaxial import patch_pac_vector  # noqa: E402


def trace(frontend, x):
    """x: (1, C, T) -> dict of intermediates for all electrodes."""
    captured = {}
    original = frontend._pac_interaction

    def spy(phase_feat, amplitude_feat, pac_vector, waveform_feat=None):
        h = original(phase_feat, amplitude_feat, pac_vector, waveform_feat=waveform_feat)
        mode = frontend.pac_token_mode
        frontend.pac_token_mode = "identity"
        q = original(phase_feat, amplitude_feat, pac_vector, waveform_feat=waveform_feat)
        frontend.pac_token_mode = mode
        captured.update(h=h, q=q, pac_vector=pac_vector)
        return h

    frontend._pac_interaction = spy
    with torch.inference_mode():
        B, C, T = x.shape
        filtered = frontend.sinc(x.reshape(B * C, 1, T)).reshape(B, C, frontend.n_bands, T)
        phase_unit, amplitude = phase_amplitude(hilbert(filtered))
        Z = patch_pac_vector(phase_unit, amplitude, T // frontend.patch_len, frontend.normalize)
        frontend(x)
    frontend._pac_interaction = original
    if not torch.allclose(captured["pac_vector"], Z):
        raise ValueError("Recomputed PAC moment differs from the frontend's")
    band = frontend.band_hz()
    low = (band[:, 0] - band[:, 1] / 2).detach().numpy()
    high = (band[:, 0] + band[:, 1] / 2).detach().numpy()
    return dict(filtered=filtered[0].numpy(), phase=torch.angle(phase_unit[0]).numpy(),
                amplitude=amplitude[0].numpy(), Z=Z[0].numpy(), q=captured["q"][0].numpy(),
                h=captured["h"][0].numpy(), band_low=low, band_high=high)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    saved = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    cfg = {k: v for k, v in saved["config"].items() if k != "checkpoint"}
    model = build_model(cfg, (16, 1000))
    model.load_state_dict(saved["model"], strict=True)
    model.eval()
    frontend = model.frontend
    labels = np.load(args.data / "test_labels.npy")
    signals = np.load(args.data / "test_signals.npy", mmap_mode="r")
    pac = np.load(args.features / "test_cross_frequency.npy", mmap_mode="r")[..., 0]  # X001 delta->beta, per channel
    manifest = json.loads((args.data / "manifest.json").read_text())
    picks = {}
    # Highest delta->beta PAC electrode among spike/sharp-wave windows, and a
    # background window at the median of the same statistic for contrast.
    event = np.flatnonzero(labels == 0)
    best = event[np.argmax(pac[event].max(1))]
    background = np.flatnonzero(labels == 5)
    order = background[np.argsort(pac[background].max(1))]
    picks["event"] = int(best)
    picks["background"] = int(order[len(order) // 2])
    result = dict(config=dict(pac_token_mode=frontend.pac_token_mode, patch_len=frontend.patch_len,
                              n_bands=frontend.n_bands),
                  classes=manifest["protocol"].get("classes"), picks=picks)
    arrays = {}
    for name, index in picks.items():
        x = torch.from_numpy(np.array(signals[index], dtype=np.float32))[None]
        out = trace(frontend, x)
        channel = int(np.argmax(pac[index]))
        result[name] = dict(index=index, label=int(labels[index]), channel=channel,
                            x001_max=float(pac[index].max()))
        arrays[f"{name}_raw"] = x[0].numpy()
        for key, value in out.items():
            arrays[f"{name}_{key}"] = value
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out, **arrays)
    args.out.with_suffix(".json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
