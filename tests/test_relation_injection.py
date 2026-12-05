"""Plain PAC features use the incoming complex coefficients of measured CfFT."""
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

import pytest
import torch
import yaml

from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.frontend.triaxial import TriAxialFrontend


ROOT = Path(__file__).resolve().parents[1]
BEFORE_INJECTION = "04f566d4fae71e38fc7fcc39c0ceb41c90e9c823"


def config(arm):
    return yaml.safe_load((ROOT / f"configs/model/tuev-inject-{arm}.yaml").read_text())


def model(cfg):
    torch.manual_seed(2)
    return build_model(cfg, (16, 1000)).eval()


def test_control_recipe_matches_recorded_torch_measured():
    import csv

    with (ROOT / "experiments/runs.csv").open(encoding="utf-8-sig", newline="") as f:
        measured = next(r for r in csv.DictReader(f) if r["record_id"] == "45f54552dcdcf8d5522b")
    reference = json.loads(measured["config_json"])
    approved = json.loads((ROOT / "review/accepted_configs.json").read_text())
    for arm in ("identity", "add"):
        filename = f"configs/model/tuev-inject-{arm}.yaml"
        assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == approved[filename]
        cfg = config(arm)
        expected = copy.deepcopy(reference)
        expected.update(name=cfg["name"], group=cfg["group"])
        expected["model_kwargs"]["pac_token_mode"] = "identity"
        if arm == "add":
            expected["model_kwargs"]["relation_injection"] = "add"
        assert cfg == expected


def test_default_against_pre_injection_main(tmp_path):
    # Load the pinned parent in a separate interpreter. This compares every tensor
    # on the current PyTorch/CPU without platform-specific initialization hashes.
    if not shutil.which("git") or subprocess.run(
        ["git", "cat-file", "-e", BEFORE_INJECTION], cwd=ROOT, capture_output=True
    ).returncode:
        pytest.skip("pre-injection Git object unavailable in this source distribution")
    archive = subprocess.check_output(["git", "archive", BEFORE_INJECTION, "paclock_bench"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as snapshot:
        snapshot.extractall(tmp_path, filter="data")
    script = """
import sys, torch, yaml
from paclock_bench.models.build import build_model
torch.set_num_threads(2)
torch.manual_seed(2)
cfg = yaml.safe_load(open(sys.argv[1]))
m = build_model(cfg, (16, 1000)).eval()
x = torch.randn(1, 16, 1000, generator=torch.Generator().manual_seed(19))
with torch.no_grad():
    torch.save((m.state_dict(), m(x)), "reference.pt")
"""
    subprocess.run([sys.executable, "-c", script, str(ROOT / "configs/model/tuev-inject-identity.yaml")],
                   cwd=tmp_path, check=True)
    expected, logits = torch.load(tmp_path / "reference.pt", weights_only=True)
    torch.set_num_threads(2)
    x = torch.randn(1, 16, 1000, generator=torch.Generator().manual_seed(19))
    for explicit in (False, True):
        cfg = config("identity")
        if explicit:
            cfg["model_kwargs"]["relation_injection"] = "none"
        current = model(cfg)
        actual = current.state_dict()
        assert actual.keys() == expected.keys()
        assert all(torch.equal(actual[k], expected[k]) for k in expected)
        with torch.no_grad():
            assert torch.equal(current(x), logits)


def test_zero_init_preserves_shared_state_rng_tokens_and_logits_and_learns():
    torch.set_num_threads(2)
    identity = model(config("identity"))
    rng = torch.get_rng_state()
    injected = model(config("add"))
    assert torch.equal(torch.get_rng_state(), rng)
    before, after = identity.state_dict(), injected.state_dict()
    assert after.keys() - before.keys() == {"frontend.relation_weight"}
    assert all(torch.equal(after[k], v) for k, v in before.items())
    weight = injected.frontend.relation_weight
    assert weight.shape == (128, 32) and torch.count_nonzero(weight) == 0
    x = torch.randn(2, 16, 1000, generator=torch.Generator().manual_seed(19))
    with torch.no_grad():
        assert torch.equal(identity.frontend(x)[0], injected.frontend(x)[0])
        expected = identity(x)
    logits = injected(x)
    assert torch.equal(logits, expected)
    logits.square().mean().backward()
    assert torch.isfinite(weight.grad).all() and weight.grad.abs().sum() > 0


def test_add_uses_each_local_incoming_complex_edge():
    # Identity projection exposes all 3 complex source slots, in real/imag pairs.
    options = dict(n_bands=3, hidden_dim=6, sample_rate=200, patch_len=10, kernel_size=11,
                   tokenizer_mode="pac_interaction", interaction_mode="rotation", pac_token_mode="identity")
    frontend = TriAxialFrontend(**options, relation_injection="add")
    with torch.no_grad():
        frontend.relation_weight.copy_(torch.eye(6))
    phase = torch.ones(2, 2, 3, 20, dtype=torch.complex64)
    amp = torch.ones_like(phase.real)
    # Two patches: a nonuniform row with known directions, then a row whose
    # magnitude sum is exactly the threshold. Upper-target to lower-target
    # and self edges are deliberately nonzero and must be ignored.
    z = torch.full((2, 2, 2, 3, 3), 42 + 7j)
    z[..., 0, 1] = -2j
    z[:, :, 0, 0, 2] = 3j
    z[:, :, 0, 1, 2] = -1
    z[:, :, 1, 0, 2] = 1e-8j
    z[:, :, 1, 1, 2] = 0
    with torch.no_grad():
        tokens = frontend._interaction_tokens(phase, amp, z)
        frontend.relation_weight.zero_()
        expected = frontend._interaction_tokens(phase, amp, z)
    expected[:, :, 1, :, 1] += 1        # conj(-i)
    expected[:, :, 2, 0, 1] -= 0.75     # first source, conjugate direction
    expected[:, :, 2, 0, 2] -= 0.25     # second source
    expected[:, :, 2, 1, 0] += 0.5      # uniform real fallback over valid edges
    expected[:, :, 2, 1, 2] += 0.5
    torch.testing.assert_close(tokens, expected, rtol=0, atol=0)


def capture_add_inputs(monkeypatch, frontend):
    inputs = []
    linear = torch.nn.functional.linear

    def capture(features, weight, bias=None):
        if weight is frontend.relation_weight:
            inputs.append(features.detach())
        return linear(features, weight, bias)

    monkeypatch.setattr(torch.nn.functional, "linear", capture)
    return inputs


@pytest.mark.parametrize("coupling_self,angle_pool", [(False, "none"), (True, "none"), (False, "electrode")])
def test_add_matches_coefficients_consumed_by_measured(monkeypatch, coupling_self, angle_pool):
    cfg = config("add")
    cfg["model_kwargs"].update(coupling_self=coupling_self, coupling_angle_pool=angle_pool)
    add = model(cfg).frontend
    del cfg["model_kwargs"]["relation_injection"]
    cfg["model_kwargs"]["pac_token_mode"] = "measured"
    measured = model(cfg).frontend
    add.return_pac_vector = measured.return_pac_vector = True

    coeffs = []
    einsum = torch.einsum

    def capture_alignment(equation, *args):
        if equation == "bcpji,bcpik->bcpjk":
            coeffs.append(args[0].detach())
        return einsum(equation, *args)

    x = torch.randn(2, 3, 1000, generator=torch.Generator().manual_seed(19))
    with torch.no_grad(), monkeypatch.context() as target:
        target.setattr(torch, "einsum", capture_alignment)
        measured_z = measured(x)[-1]
    incoming = capture_add_inputs(monkeypatch, add)
    with torch.no_grad():
        add_z = add(x)[-1]
    assert torch.equal(add_z, measured_z)
    assert len(incoming) == len(coeffs) == 1
    assert torch.equal(incoming[0], torch.view_as_real(coeffs[0]).flatten(-2))


def test_add_input_rms_on_random_waveforms(monkeypatch):
    add = model(config("add")).frontend
    incoming = capture_add_inputs(monkeypatch, add)
    x = torch.randn(2, 16, 1000, generator=torch.Generator().manual_seed(19))
    with torch.no_grad():
        add(x)
    rms = incoming[0].square().mean().sqrt().item()
    assert 0.05 <= rms <= 1.0, rms


@pytest.mark.parametrize("mode,injection", [("measured", "add"), ("identity", "unknown")])
def test_invalid_modes_fail(mode, injection):
    cfg = config("identity")
    cfg["model_kwargs"].update(pac_token_mode=mode, relation_injection=injection)
    with pytest.raises(ValueError, match="relation_injection"):
        model(cfg)
