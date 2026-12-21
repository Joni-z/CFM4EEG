import copy
from pathlib import Path

import pytest
import torch
import yaml
from torch import nn

from paclock_bench.models.build import build_model
from paclock_bench.models.foundation_host import CouplingResidual, FoundationHost, WEIGHT_SHA256
from paclock_bench.training.train import build_optimizer

CHANNELS, LENGTH, WIDTH = 3, 1000, 8


class PatchEmbed(nn.Linear):
    def __init__(self, flatten):
        super().__init__(200, WIDTH)
        self.d_model = WIDTH
        self.flatten = flatten

    def forward(self, patches):
        embedded = super().forward(patches)
        return embedded.flatten(1, 2) if self.flatten else embedded


class CBraMod(nn.Module):
    def __init__(self):
        super().__init__()
        self.patch_embedding = PatchEmbed(flatten=False)
        self.encoder = nn.Sequential(nn.Linear(WIDTH, WIDTH), nn.GELU(), nn.Dropout(.1))

    def forward(self, patches):
        return self.encoder(self.patch_embedding(patches))


class LaBraM(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed_dim = WIDTH
        self.patch_embed = PatchEmbed(flatten=True)
        self.blocks = nn.Sequential(nn.Linear(WIDTH, WIDTH), nn.GELU(), nn.Dropout(.1))
        self.pos_embed = nn.Parameter(torch.randn(1, 4, WIDTH))
        self.head = nn.Linear(WIDTH, 6)

    def no_weight_decay(self):
        return {"pos_embed"}

    def forward(self, patches, input_chans):
        z = self.patch_embed(patches)
        positions = self.pos_embed[:, input_chans[1:]].repeat_interleave(patches.shape[2], dim=1)
        return self.head(self.blocks(z + positions).mean(1))


def host_and_off(encoder, coupling):
    torch.manual_seed(12)
    if encoder == "cbramod":
        model = CBraMod()
        classifier = nn.Sequential(nn.Flatten(), nn.Linear(CHANNELS * (LENGTH // 200) * WIDTH, 6))
        task = {"classifier": classifier}
    else:
        model = LaBraM()
        task = {"positions": [0, 3, 1, 2]}
    off = FoundationHost(copy.deepcopy(model), CHANNELS, LENGTH, **copy.deepcopy(task))
    on = FoundationHost(model, CHANNELS, LENGTH, coupling=coupling, **task)
    return on, off


@pytest.mark.parametrize("encoder", ["cbramod", "labram"])
@pytest.mark.parametrize("surrogate", ["none", "perm"])
def test_zero_projection_bitwise_matches_native(encoder, surrogate):
    on, off = host_and_off(encoder, {"surrogate": surrogate})
    assert torch.count_nonzero(on.addon.weight) == 0
    off_weights = off.state_dict()
    on_weights = on.state_dict()
    assert on_weights.keys() - off_weights.keys() == {"addon.weight"}
    for name, reference in off_weights.items():
        assert torch.equal(on_weights[name], reference)

    x = torch.randn(2, CHANNELS, LENGTH)
    patches = x.reshape(2, CHANNELS, -1, 200)
    for training in (False, True):
        on.train(training)
        off.train(training)
        torch.manual_seed(91)
        if off.positions is None:
            native = off.classifier(off.model(patches))
        else:
            native = off.model(patches, input_chans=off.positions)
        torch.manual_seed(91)
        actual = on(x)
        assert torch.equal(native.view(torch.int32), actual.view(torch.int32))


@pytest.mark.parametrize("encoder", ["cbramod", "labram"])
@pytest.mark.parametrize("kind, scale", [("pac", "strength"), ("aac", "share")])
def test_flat_lead_backward_and_live_addon(encoder, kind, scale):
    model, off = host_and_off(encoder, {"kinds": [kind], "scale": scale, "upper_hz": 40.})
    x = torch.randn(3, CHANNELS, LENGTH)
    x[:, 0] = .25
    x.requires_grad_()
    model.eval()
    off.eval()
    before = model(x)
    before.square().sum().backward()
    assert torch.isfinite(x.grad).all()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
    assert model.addon.weight.grad.count_nonzero() > 0
    features = model.addon.features(x)
    assert features[:, 0].count_nonzero() == 0
    assert features[:, 1:].count_nonzero() > 0
    with torch.no_grad():
        model.addon.weight.sub_(model.addon.weight.grad)
        assert not torch.equal(model(x), off(x))


def test_permuted_features_are_repeatable_at_evaluation():
    model, _ = host_and_off("labram", {"surrogate": "perm"})
    control, _ = host_and_off("labram", {"surrogate": "none"})
    x = torch.randn(2, CHANNELS, LENGTH)
    model.eval()
    permuted = model.addon.features(x)
    assert torch.equal(permuted, model.addon.features(x))
    assert not torch.equal(permuted, control.addon.features(x))
    model.train()
    assert not torch.equal(model.addon.features(x), model.addon.features(x))


def test_zero_projection_preserves_signed_zero_and_gradient():
    addon = CouplingResidual(WIDTH, LENGTH)
    patches = torch.randn(2, CHANNELS, LENGTH // 200, 200)
    tokens = torch.full(patches.shape[:-1] + (WIDTH,), -0.)
    output = addon.add_to_tokens(None, (patches,), tokens)
    assert torch.equal(output.view(torch.int32), tokens.view(torch.int32))
    output.sum().backward()
    assert addon.weight.grad.count_nonzero() > 0


@pytest.mark.parametrize("encoder", ["cbramod", "labram"])
@pytest.mark.parametrize("coupling", [None, {}])
def test_optimizer_covers_every_parameter_once(encoder, coupling):
    host, _ = host_and_off(encoder, coupling)
    cfg = ({"multi_lr": True, "lr": .0001} if encoder == "cbramod"
           else {"layer_decay": .65, "lr": .0005})
    opt = build_optimizer(host, {**cfg, "batch_size": 64, "weight_decay": .05})
    groups = {id(p): group for group in opt.param_groups for p in group["params"]}
    assert sum(len(group["params"]) for group in opt.param_groups) == len(list(host.parameters()))
    assert groups.keys() == {id(p) for p in host.parameters()}

    assert groups[id((host.classifier[-1] if encoder == "cbramod" else host.model.head).weight)]["lr"] == .0005
    if encoder == "cbramod":
        assert groups[id(host.model.patch_embedding.weight)]["lr"] == .0001
    else:
        assert groups[id(host.model.patch_embed.weight)]["lr"] == pytest.approx(.0005 * .65 ** 4)
        assert groups[id(host.model.blocks[0].weight)]["lr"] == pytest.approx(.0005 * .65 ** 3)
        assert groups[id(host.model.pos_embed)]["weight_decay"] == 0.
    if host.addon is not None:
        assert groups[id(host.addon.weight)]["lr"] == .0005
        assert groups[id(host.addon.weight)]["weight_decay"] == .05


@pytest.mark.parametrize("encoder", ["cbramod", "labram"])
def test_build_rejects_unknown_weights_before_deserialization(tmp_path, monkeypatch, encoder):
    path = tmp_path / "unknown.pth"
    path.write_bytes(b"untrusted payload")
    cfg = {"model": f"{encoder}_host", "pretrained_path": str(path),
           "pretrained_sha256": WEIGHT_SHA256[encoder]}

    def forbid_load(*args, **kwargs):
        pytest.fail("Unrecognized bytes reached torch.load")
    monkeypatch.setattr(torch, "load", forbid_load)

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        build_model(cfg, (16, 1000))
    cfg["pretrained_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Unknown .* SHA-256"):
        build_model(cfg, (16, 1000))


@pytest.mark.parametrize("encoder", ["cbramod", "labram"])
@pytest.mark.parametrize("dataset, upper_hz", [("tuev", 45.), ("iiic", 40.)])
def test_config_trios_only_vary_by_coupling(encoder, dataset, upper_hz):
    root = Path(__file__).resolve().parents[1] / "configs" / "host"
    recipes, conditions = [], []
    for arm in ("off", "add", "perm"):
        name = f"{encoder}-{dataset}-{arm}"
        config = yaml.safe_load((root / f"{name}.yaml").read_text())
        assert config.pop("name") == name
        assert config["evaluate_test"] is False
        conditions.append(config["model_kwargs"].pop("coupling"))
        recipes.append(config)
    assert recipes[0] == recipes[1] == recipes[2]
    assert conditions[0] is None
    assert conditions[1] == {"surrogate": "none", "kinds": ["pac", "aac"],
                             "scale": "strength", "upper_hz": upper_hz}
    assert conditions[2] == {**conditions[1], "surrogate": "perm"}
