"""Official EEG classifiers with an optional per-lead coupling residual."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import math
import sys
import types
from pathlib import Path
from unittest.mock import patch

import torch
from torch import nn
from torch.nn import functional as F

from ..paths import expand, vendored
from .paclock.frontend.relation import KINDS, WindowCoupling

WEIGHT_SHA256 = {
    "cbramod": "0792cb808c14e6b7a2bb2ce1dff379bc47bc54c49a779825bdfeb33bf8157178",
    "labram": "7c50583826afac76c4ab18f43d958df40496c8229accc09ed6a227c9bb57c37c",
}
PATCH_LEN = SAMPLE_RATE = 200
N_BANDS = 8
# First electrode of each bipolar lead, in the E14 shared TUEV/IIIC order.
POSITIONS = ("FP1", "F7", "T3", "T5", "FP2", "F8", "T4", "T6",
             "FP1", "F3", "C3", "P3", "FP2", "F4", "C4", "P4")


def load_weights(encoder: str, path: Path, declared_sha256: str):
    expected = WEIGHT_SHA256[encoder]
    if declared_sha256 != expected:
        raise ValueError(f"Unknown {encoder} pretrained SHA-256")
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != expected:
            raise ValueError(f"Pretrained SHA-256 mismatch for {path}")
        file.seek(0)
        # The known LaBraM release includes NumPy metadata and an argparse Namespace.
        return torch.load(file, map_location="cpu", weights_only=(encoder == "cbramod"))


def _source_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _cbramod_source(folder):
    # The released backbone imports its sibling under the absolute name "models".
    transformer = _source_module("_cbramod_transformer", folder / "models/criss_cross_transformer.py")
    with patch.dict(sys.modules, {"models.criss_cross_transformer": transformer}):
        return _source_module("_cbramod_host_source", folder / "models/cbramod.py")


def _drop_path(x, drop_prob=0., training=False):
    if not training or not drop_prob:
        return x
    keep = 1.0 - drop_prob
    shape = (x.shape[0],) + (1,) * (x.ndim - 1)
    mask = x.new_empty(shape).bernoulli_(keep)
    if keep > 0:
        mask.div_(keep)
    return x * mask


def _labram_source(folder):
    # Match the timm helpers used by the released file, including training-time drop_path.
    layers = types.ModuleType("timm.models.layers")
    layers.drop_path = _drop_path
    layers.to_2tuple = lambda x: x if isinstance(x, (tuple, list)) else (x, x)
    layers.trunc_normal_ = nn.init.trunc_normal_
    registry = types.ModuleType("timm.models.registry")
    registry.register_model = lambda function: function
    with patch.dict(sys.modules, {"timm.models.layers": layers, "timm.models.registry": registry}):
        return _source_module("_labram_host_source", folder / "modeling_finetune.py")


def _labram_positions(folder):
    for node in ast.parse((folder / "utils.py").read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "standard_1020"
                                               for t in node.targets):
            names = ast.literal_eval(node.value)
            return [0] + [names.index(p) + 1 for p in POSITIONS]
    raise ValueError("LaBraM source is missing its standard_1020 position table")


class CouplingResidual(WindowCoupling):
    def __init__(self, hidden_dim, seq_len, kinds=KINDS, scale="strength", surrogate="none",
                 direction=True, upper_hz=45.):
        super().__init__(N_BANDS, 0, SAMPLE_RATE, PATCH_LEN,
                         kinds=kinds, scale=scale, surrogate=surrogate, direction=direction)
        if not .5 < upper_hz <= 45.:
            raise ValueError("coupling upper_hz must be in (0.5, 45]")
        # FFT bandpass and Hilbert transform, on a half-window odd reflection at each end.
        self.pad = seq_len // 2
        n = seq_len + 2 * self.pad
        frequencies = torch.fft.rfftfreq(n, 1 / SAMPLE_RATE)
        edges = torch.logspace(math.log10(.5), math.log10(upper_hz), N_BANDS + 1)
        edges[0], edges[-1] = .5, upper_hz
        bands = (frequencies >= edges[:-1, None]) & (frequencies < edges[1:, None])
        bands[-1] |= frequencies == upper_hz
        self.register_buffer("bands", bands, persistent=False)
        # Replace the per-band map with one learned projection of all slow/fast pairs.
        pairs = N_BANDS * (N_BANDS - 1) // 2
        self.weight = nn.Parameter(torch.zeros(hidden_dim, pairs * sum(self.parts.values())))
        if surrogate == "perm":
            self._perm_rng = torch.Generator().manual_seed(torch.initial_seed())

    def _moved(self, batch, spans, device):
        if not self.training:
            return super()._moved(batch, spans, device)
        # Preserve the encoder's dropout stream while drawing the same surrogate.
        with torch.random.fork_rng(devices=[]):
            torch.set_rng_state(self._perm_rng.get_state())
            indices = super()._moved(batch, spans, device)
            self._perm_rng.set_state(torch.get_rng_state())
        return indices

    @torch.no_grad()
    def features(self, x):
        with torch.autocast(device_type=x.device.type, enabled=False):
            x = x.float()
            # Drop the DC offset before the FFT so a constant lead is exactly zero.
            x = x - x[..., :1]
            left = 2 * x[..., :1] - x[..., 1:self.pad + 1].flip(-1)
            right = 2 * x[..., -1:] - x[..., -self.pad - 1:-1].flip(-1)
            spectrum = torch.fft.rfft(torch.cat([left, x, right], -1))
            positive = 2 * spectrum.unsqueeze(-2) * self.bands
            analytic = torch.fft.ifft(positive, n=x.shape[-1] + 2 * self.pad)
            analytic = analytic[..., self.pad:self.pad + x.shape[-1]]
            amplitude = analytic.abs()
            phase = analytic / amplitude.clamp_min(1e-12)
            found = self.measure(phase, amplitude)
            return torch.cat([v[:, :, 0, self.slower, :].flatten(-2)
                              for v in found.values()], dim=-1)

    def add_to_tokens(self, module, args, tokens):
        patches = args[0]
        b, channels, steps, _ = patches.shape
        features = self.features(patches.flatten(2))
        offset = F.linear(features, self.weight).to(tokens.dtype).unsqueeze(2)
        grid = tokens.reshape(b, channels, steps, -1)
        added = grid + offset
        # Keep a native -0 at zero offset while retaining the derivative of addition.
        negative_zero = grid.signbit() & (grid == 0)
        return torch.where(negative_zero, -(-grid - offset), added).reshape_as(tokens)


class FoundationHost(nn.Module):
    def __init__(self, model, channels, seq_len, *, classifier=None, positions=None, coupling=None, couplet=None):
        super().__init__()
        self.model = model
        self.classifier = classifier
        self.positions = positions
        self.input_shape = (channels, seq_len)
        self.couplet = couplet
        self.addon = None
        if coupling is not None:
            if positions is None:
                patch_embed = model.patch_embedding
                hidden_dim = patch_embed.d_model
            else:
                patch_embed = model.patch_embed
                hidden_dim = model.embed_dim
            self.addon = CouplingResidual(hidden_dim, seq_len, **coupling)
            patch_embed.register_forward_hook(self.addon.add_to_tokens)

    def forward(self, x, *, couplet_index=None):
        if x.ndim != 3 or x.shape[1:] != self.input_shape:
            raise ValueError(f"Expected EEG windows [batch, {self.input_shape[0]}, {self.input_shape[1]}]")
        # E14 feeds both encoders the stored µV/100 values directly.
        patches = x.reshape(*x.shape[:2], -1, PATCH_LEN)
        if self.positions is None:
            logits = self.classifier(self.model(patches))
            if self.couplet is not None:
                return self.couplet(logits, x, couplet_index)
            return logits
        return self.model(patches, input_chans=self.positions)

    def backbone_parameters(self):
        # CBraMod's two-rate official optimizer. LaBraM uses the depth-decay hook.
        yield from self.model.parameters()

    def head_parameters(self):
        yield from self.classifier.parameters()
        if self.addon is not None:
            yield from self.addon.parameters()
        if self.couplet is not None:
            yield from self.couplet.parameters()


def build_foundation_host(cfg, input_shape):
    encoder = cfg["model"].removesuffix("_host")
    channels, seq_len = input_shape[-2:]
    if cfg.get("sample_rate", SAMPLE_RATE) != SAMPLE_RATE or seq_len < PATCH_LEN or seq_len % PATCH_LEN:
        raise ValueError("Foundation hosts require 200 Hz and whole one-second patches")
    options = cfg.get("model_kwargs", {})
    folder = Path(expand(options.get("source_dir", vendored(encoder))))
    state = load_weights(encoder, Path(expand(cfg["pretrained_path"])), cfg["pretrained_sha256"])
    classes = cfg["num_classes"]
    coupling = options.get("coupling")
    couplet = None
    if options.get("couplet") is not None:
        from .couplet import Couplet
        if encoder != "cbramod" or coupling is not None:
            raise ValueError("Couplet requires a CBraMod host without token injection")
        couplet = Couplet(cfg["dataset"], seq_len, classes, options["couplet"])
    if encoder == "cbramod":
        model = _cbramod_source(folder).CBraMod()
        model.load_state_dict(state)
        model.proj_out = nn.Identity()
        # Initialize the TUEV all_patch_reps head before adapting its input width,
        # as the native IIIC bridge does.
        hidden = options.get("classifier_hidden_dim", 1000)
        dropout = options.get("dropout", .1)
        classifier = nn.Sequential(nn.Flatten(), nn.Linear(16 * 5 * PATCH_LEN, hidden),
                                   nn.ELU(), nn.Dropout(dropout), nn.Linear(hidden, 200),
                                   nn.ELU(), nn.Dropout(dropout), nn.Linear(200, classes))
        if channels * seq_len != classifier[1].in_features:
            classifier[1] = nn.Linear(channels * seq_len, hidden)
        return FoundationHost(model, channels, seq_len, classifier=classifier, coupling=coupling, couplet=couplet)

    if channels != len(POSITIONS) or seq_len // PATCH_LEN > 16:
        raise ValueError("LaBraM host expects the shared 16-lead montage and at most 16 patches per lead")
    model = _labram_source(folder).labram_base_patch200_200(
        num_classes=classes, init_values=.1, use_mean_pooling=True, qkv_bias=False,
        drop_rate=options.get("dropout", 0.), drop_path_rate=options.get("drop_path_rate", .1),
    )
    state = {k.removeprefix("student."): v for k, v in state["model"].items() if k.startswith("student.")}
    missing, extra = model.load_state_dict(state, strict=False)
    if (set(missing) != {"head.weight", "head.bias", "fc_norm.weight", "fc_norm.bias"}
            or set(extra) - {"mask_token", "lm_head.weight", "lm_head.bias", "norm.weight", "norm.bias"}):
        raise ValueError(f"Unexpected LaBraM weights: missing={missing}, extra={extra}")
    return FoundationHost(model, channels, seq_len, positions=_labram_positions(folder), coupling=coupling)
