"""Coupling selection arms: default-off identity, neutral initialization, shapes."""
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

import numpy as np
import pytest
import torch
import yaml

from paclock_bench.data.artifact_mix import ArtifactMix, add_artifact, load_bank
from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.frontend.triaxial import TriAxialFrontend


ROOT = Path(__file__).resolve().parents[1]
BEFORE_SELECTION = "f813eddf"  # main before pair_gate / broadband_alignment / artifact_mix
SHAPES = {"tuev": (16, 1000), "tusz": (16, 2000)}


def config(name):
    return yaml.safe_load((ROOT / f"configs/model/{name}.yaml").read_text())


def model(cfg):
    torch.manual_seed(2)
    return build_model(cfg, SHAPES[cfg["dataset"]]).eval()


def signal(dataset="tuev", batch=2):
    return torch.randn(batch, *SHAPES[dataset], generator=torch.Generator().manual_seed(19))


def test_reference_arms_repeat_recorded_recipes():
    import csv
    import json

    csv.field_size_limit(10 ** 9)
    with (ROOT / "experiments/runs.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = {r["record_id"]: json.loads(r["config_json"]) for r in csv.DictReader(f)
                if r["record_id"] in ("45f54552dcdcf8d5522b", "3a0d527cd2686f53f7ea")}
    for name, record in (("tuev-select-reference", "45f54552dcdcf8d5522b"),
                         ("tusz-select-reference", "3a0d527cd2686f53f7ea")):
        cfg, expected = config(name), rows[record]
        # The wall-clock cap is a compute limit below the Slurm limit, not part of the recipe.
        expected.update(name=cfg["name"], group=cfg["group"], seed=2, max_hours=cfg["max_hours"])
        assert cfg["max_hours"] == {"tuev": 5.5, "tusz": 8.0}[cfg["dataset"]]
        assert cfg == expected


@pytest.mark.parametrize("name", ["tuev-select-reference", "tusz-select-reference", "tuev-inject-add"])
def test_default_off_matches_main_before_selection(tmp_path, name):
    if not shutil.which("git") or subprocess.run(
        ["git", "cat-file", "-e", BEFORE_SELECTION], cwd=ROOT, capture_output=True
    ).returncode:
        pytest.skip("pre-selection Git object unavailable in this source distribution")
    archive = subprocess.check_output(["git", "archive", BEFORE_SELECTION, "paclock_bench"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as snapshot:
        snapshot.extractall(tmp_path, filter="data")
    script = """
import sys, torch, yaml
from paclock_bench.models.build import build_model
torch.set_num_threads(2)
torch.manual_seed(2)
cfg = yaml.safe_load(open(sys.argv[1]))
m = build_model(cfg, (16, int(sys.argv[2]))).eval()
x = torch.randn(2, 16, int(sys.argv[2]), generator=torch.Generator().manual_seed(19))
with torch.no_grad():
    torch.save((m.state_dict(), m(x)), "reference.pt")
"""
    cfg = config(name)
    length = SHAPES[cfg["dataset"]][1]
    subprocess.run([sys.executable, "-c", script, str(ROOT / f"configs/model/{name}.yaml"), str(length)],
                   cwd=tmp_path, check=True)
    expected, logits = torch.load(tmp_path / "reference.pt", weights_only=True)
    torch.set_num_threads(2)
    for explicit in (False, True):
        cfg = config(name)
        if explicit:
            cfg["model_kwargs"].update(pair_gate="none", broadband_alignment="none", pac_scale_init="default")
        current = model(cfg)
        actual = current.state_dict()
        assert actual.keys() == expected.keys()
        assert all(torch.equal(actual[k], expected[k]) for k in expected)
        with torch.no_grad():
            assert torch.equal(current(signal(cfg["dataset"])), logits)


@pytest.mark.parametrize("arm,added", [
    ("pairgate", {"frontend.pair_gate_logit"}),
    ("sourcegate", {"frontend.source_gate_table", "frontend.source_gate_net.0.weight",
                    "frontend.source_gate_net.0.bias", "frontend.source_gate_net.2.weight",
                    "frontend.source_gate_net.2.bias"}),
])
def test_gates_start_neutral_and_learn(arm, added):
    torch.set_num_threads(2)
    reference = model(config("tuev-select-reference"))
    rng = torch.get_rng_state()
    gated = model(config(f"tuev-select-{arm}"))
    assert torch.equal(torch.get_rng_state(), rng)
    before, after = reference.state_dict(), gated.state_dict()
    assert after.keys() - before.keys() == added
    assert all(torch.equal(after[k], v) for k, v in before.items())
    table = gated.frontend.pair_gate_logit if arm == "pairgate" else gated.frontend.source_gate_table
    assert table.shape[-2:] == (16, 16) and torch.count_nonzero(table) == 0
    x = signal()
    with torch.no_grad():
        assert torch.equal(reference.frontend(x)[0], gated.frontend(x)[0])
        expected = reference(x)
    logits = gated(x)
    assert torch.equal(logits, expected)
    logits.square().mean().backward()
    grad = table.grad
    assert torch.isfinite(grad).all() and grad.abs().sum() > 0
    # Only slow-to-fast pairs (target row j, source column i < j) are used.
    assert torch.count_nonzero(grad.triu()) == 0


def test_source_gate_logits_and_auxiliary_loss():
    cfg = config("tuev-select-sourcegate")
    gated = model(cfg)
    net = gated.frontend.source_gate_net
    x, y = signal(batch=3), torch.tensor([0, 5, 4])
    gated(x).square().mean().backward()
    assert gated.frontend.last_source_logits.shape == (3, 16, 20, 3)
    # The task loss reaches the tables only; the network and filters see the auxiliary loss only
    # through detached magnitudes.
    assert all(p.grad is None for p in net.parameters())
    gated.zero_grad()
    gated(x)
    loss = gated.source_aux_loss(y)
    assert torch.isfinite(loss) and loss.item() > 0
    loss.backward()
    assert all(torch.isfinite(p.grad).all() and p.grad.abs().sum() > 0 for p in net.parameters())
    others = [p.grad for n, p in gated.named_parameters() if "source_gate_net" not in n]
    assert all(g is None or torch.count_nonzero(g) == 0 for g in others)
    weights = torch.tensor(cfg["model_kwargs"]["source_group_weights"])
    counts = torch.tensor([526 + 10963 + 5515, 39904, 984 + 10553.0])
    torch.testing.assert_close(weights, counts.sum() / (3 * counts), atol=1e-4, rtol=0)
    with pytest.raises(ValueError, match="source_aux_loss"):
        model(config("tuev-select-reference")).source_aux_loss(y)


def test_pair_gate_rescales_before_normalization():
    options = dict(n_bands=3, hidden_dim=6, sample_rate=200, patch_len=10, kernel_size=11,
                   tokenizer_mode="pac_interaction", interaction_mode="rotation", pac_token_mode="measured")
    plain = TriAxialFrontend(**options)
    gated = TriAxialFrontend(**options, pair_gate="learned")
    gated.load_state_dict(plain.state_dict(), strict=False)
    coeffs = []
    einsum = torch.einsum

    def capture(equation, *args):
        if equation == "bcpji,bcpik->bcpjk":
            coeffs.append(args[0].detach())
        return einsum(equation, *args)

    z = torch.randn(2, 2, 2, 3, 3, dtype=torch.complex64, generator=torch.Generator().manual_seed(3))
    phase = torch.randn(2, 2, 2, 3, 3, dtype=torch.complex64, generator=torch.Generator().manual_seed(4))
    amp = torch.randn(2, 2, 2, 3, 3, generator=torch.Generator().manual_seed(5))
    with torch.no_grad():
        gated.pair_gate_logit[2, 0] = 1.5
        gated.pair_gate_logit[2, 1] = -0.5
        torch.einsum = capture
        try:
            plain._pac_interaction(phase, amp, z)
            gated._pac_interaction(phase, amp, z)
        finally:
            torch.einsum = einsum
    base, new = coeffs
    weight = base[..., 2, :2].abs() * torch.tensor([1.5, -0.5]).exp()
    torch.testing.assert_close(new[..., 2, :2].abs(), weight / weight.sum(-1, keepdim=True))
    torch.testing.assert_close(new[..., 2, :2].angle(), base[..., 2, :2].angle())
    torch.testing.assert_close(new[..., 1, :], base[..., 1, :])


def test_mechanism_arm_shapes_neutral_start_and_shuffle():
    torch.set_num_threads(2)
    cfg = config("tuev-select-mechanism")
    assert cfg["model_kwargs"]["pac_patch_len"] == [50, 1000]
    assert cfg["model_kwargs"]["pac_scale_init"] == "first"
    reference = model(config("tuev-select-reference"))
    rng = torch.get_rng_state()
    arm = model(cfg)
    assert torch.equal(torch.get_rng_state(), rng)
    cfg["model_kwargs"]["broadband_alignment"] = "none"
    two_windows = model(cfg)
    weight, proj = arm.frontend.alignment_weight, arm.frontend.scale_proj
    assert weight.shape == (16, 128) and torch.count_nonzero(weight) == 0
    assert proj.weight.shape == (128, 256) and torch.count_nonzero(proj.bias) == 0
    assert torch.equal(proj.weight, torch.cat([torch.eye(128), torch.zeros(128, 128)], dim=1))
    before, after = two_windows.state_dict(), arm.state_dict()
    assert after.keys() - before.keys() == {"frontend.alignment_weight"}
    assert all(torch.equal(after[k], v) for k, v in before.items())
    # Every tensor shared with the single-window reference starts identical.
    base = reference.state_dict()
    assert after.keys() - base.keys() == {
        "frontend.alignment_weight", "frontend.scale_proj.weight", "frontend.scale_proj.bias"}
    assert all(torch.equal(after[k], v) for k, v in base.items())
    x = signal(batch=3)
    with torch.no_grad():
        tokens = arm.frontend(x)[0]
        assert tokens.shape == (3, 16, 16, 20, 128)
        assert torch.equal(tokens, two_windows.frontend(x)[0])
        assert torch.equal(arm(x), two_windows(x))
        # Neutral start: the arm computes the reference function (up to the
        # rounding of one identity matmul).
        torch.testing.assert_close(tokens, reference.frontend(x)[0], atol=1e-6, rtol=0)
        torch.testing.assert_close(arm(x), reference(x), atol=1e-5, rtol=0)
    captured = []
    original = arm.frontend._broadband_alignment
    arm.frontend._broadband_alignment = lambda *a: captured.append(original(*a)) or captured[-1]
    logits = arm(x)
    alignment = captured[0]
    assert alignment.shape == (3, 16, 20) and not alignment.requires_grad
    assert alignment.min() >= 0 and alignment.max() <= 1 + 1e-5 and alignment.std() > 0
    logits.square().mean().backward()
    assert torch.isfinite(weight.grad).all() and weight.grad.abs().sum() > 0
    # The long-window half of the projection starts at zero and receives gradient.
    assert proj.weight.grad[:, 128:].abs().sum() > 0
    # The long window is one estimate per 5 s: constant over the 20 token patches.
    seen = []
    interact = arm.frontend._pac_interaction
    arm.frontend._pac_interaction = lambda p, a, z, **k: seen.append(z) or interact(p, a, z, **k)
    with torch.no_grad():
        arm.frontend(x)
    arm.frontend._pac_interaction = interact
    short, long = seen
    assert short.shape == long.shape == (3, 16, 20, 16, 16)
    assert torch.equal(long, long[:, :, :1].expand_as(long)) and not torch.equal(short, long)
    # Shuffled coupling exchanges the alignment scalar together with the moments.
    with torch.no_grad():
        weight.copy_(torch.randn(weight.shape, generator=torch.Generator().manual_seed(7)))
        real = arm.frontend(x)[0]
        arm.frontend.pac_token_mode = "sample_shuffle"
        shuffled = arm.frontend(x)[0]
        arm.frontend.pac_token_mode = "measured"
        two_windows.frontend.pac_token_mode = "sample_shuffle"
        base = two_windows.frontend(x)[0]
    added = alignment.roll(1, dims=0)[:, :, None, :, None] * weight[:, None, :]
    torch.testing.assert_close(shuffled, base + added, atol=1e-6, rtol=0)
    assert not torch.equal(shuffled, real)


def test_strong_coupling_in_all_pairs_raises_alignment():
    frontend = TriAxialFrontend(n_bands=4, hidden_dim=8, sample_rate=200, patch_len=50, kernel_size=11,
                                tokenizer_mode="pac_interaction", interaction_mode="rotation",
                                pac_token_mode="measured", broadband_alignment="add")
    t = torch.arange(100) / 200
    phase = torch.exp(2j * torch.pi * 8 * t).expand(1, 1, 4, 100)
    locked = (1 + torch.cos(2 * torch.pi * 8 * t)).expand(1, 1, 4, 100)
    noise = torch.rand(1, 1, 4, 100, generator=torch.Generator().manual_seed(1))
    from paclock_bench.models.paclock.frontend.triaxial import patch_pac_vector
    values = [frontend._broadband_alignment(a, patch_pac_vector(phase, a, 2), 2).mean().item()
              for a in (locked, noise)]
    assert values[0] > 0.6 > 0.3 > values[1]


def test_transferred_source_gate_is_loaded_and_frozen(tmp_path, monkeypatch):
    trained = model(config("tuev-select-sourcegate"))
    with torch.no_grad():
        trained.frontend.source_gate_table.normal_(generator=torch.Generator().manual_seed(1))
    runs = tmp_path / "tuev-select_sourcegate_torch_20261214/seed2"
    runs.mkdir(parents=True)
    torch.save({"model": trained.state_dict()}, runs / "best.pt")
    monkeypatch.setenv("COUPLING_SELECT_RUNS", str(tmp_path))
    reference = model(config("tusz-select-reference"))
    transferred = model(config("tusz-select-sourcegate"))
    state = transferred.state_dict()
    gate = {k for k in state if k.startswith("frontend.source_gate_")}
    assert len(gate) == 5
    assert all(torch.equal(state[k], trained.state_dict()[k]) for k in gate)
    assert all(torch.equal(state[k], v) for k, v in reference.state_dict().items())
    frozen = {n for n, p in transferred.named_parameters() if not p.requires_grad}
    assert frozen == gate
    x = signal("tusz")
    with torch.no_grad():
        assert not torch.equal(transferred(x), reference(x))
    cfg = config("tusz-select-reference")
    cfg["source_gate_checkpoint"] = str(runs / "best.pt")
    with pytest.raises(ValueError, match="source_gate_checkpoint"):
        model(cfg)


def test_artifact_mix(tmp_path):
    rng = np.random.default_rng(0)
    np.save(tmp_path / "train_signals.npy", rng.normal(size=(6, 2, 10)).astype(np.float32))
    np.save(tmp_path / "train_labels.npy", np.array([5, 3, 4, 0, 3, 5]))
    bank = load_bank(str(tmp_path), "train", [3, 4])
    assert bank.shape == (3, 2, 10)
    base = [(torch.zeros(2, 20), 1), (torch.ones(2, 20), 0)]
    assert all(torch.equal(a[0], b[0]) and a[1] == b[1]
               for a, b in zip(ArtifactMix(base, bank, 0.0, (0.5, 1.5)), base))
    mixed = ArtifactMix(base, bank, 1.0, (0.5, 1.5))
    assert len(mixed) == 2
    torch.manual_seed(0)
    for _ in range(20):
        x, y = mixed[0]
        assert y == 1 and x.shape == (2, 20)
        active = x.abs().sum(0).nonzero().flatten()
        assert active.max() - active.min() == 9
        start = active.min().item()
        ratio = x[:, start:start + 10] / torch.from_numpy(bank)
        scale = ratio[:, 0, 0]
        match = [i for i in range(3) if torch.allclose(ratio[i], scale[i].expand(2, 10), atol=1e-5)]
        assert len(match) == 1 and 0.5 <= scale[match[0]] <= 1.5
    assert torch.equal(base[0][0], torch.zeros(2, 20))
    torch.testing.assert_close(add_artifact(torch.ones(2, 20), torch.ones(2, 10), 2.0, 10)[:, 9:11],
                               torch.tensor([[1., 3.], [1., 3.]]))
    with pytest.raises(ValueError):
        add_artifact(torch.ones(2, 20), torch.ones(3, 10), 1.0, 0)
    with pytest.raises(ValueError):
        add_artifact(torch.ones(2, 20), torch.ones(2, 10), 1.0, 11)


@pytest.mark.parametrize("update", [
    dict(pair_gate="unknown"), dict(broadband_alignment="unknown"),
    dict(pair_gate="learned", pac_token_mode="identity"),
    dict(broadband_alignment="add", pac_token_mode="uniform"),
    dict(pair_gate="learned", coupling_measure="aac"),
    dict(broadband_alignment="add", pac_patch_len=[1000, 50]),
    dict(pair_gate="learned", tokenizer_mode="raw"),
    dict(pac_scale_init="unknown"), dict(pac_scale_init="first"),
])
def test_invalid_modes_fail(update):
    cfg = config("tuev-select-reference")
    cfg["model_kwargs"].update(update)
    with pytest.raises(ValueError, match="pair_gate|broadband_alignment|pac_scale_init"):
        model(cfg)
