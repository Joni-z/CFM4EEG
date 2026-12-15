"""Synthetic checks for the post hoc IIIC validation decision tables."""
from hashlib import sha256
import json

import numpy as np
import pytest

from scripts.experiments import iiic_shape_switches as switches


def marginal(y, prediction):
    out = [[0] * 6 for _ in range(6)]
    for truth, guess in zip(y, prediction, strict=True):
        out[truth][guess] += 1
    return out


def test_table_orientation_counts_and_destinations():
    y = np.array([2] * 7 + [0])
    identity = np.array([2, 2, 2, 5, 1, 0, 4, 0])
    measured = np.array([2, 0, 4, 2, 2, 0, 3, 3])
    ref = {"identity": marginal(y, identity), "measured": marginal(y, measured)}
    result = switches.summarize(y, identity, measured, ref)
    row = result["by_true_class"]["LPD"]
    assert row["identity_by_measured"][4][3] == 1
    assert row["identity_by_measured"][3][4] == 0
    assert row["counts"] == dict(n=7, both_correct=1, identity_only_correct=2,
                                  measured_only_correct=2, neither_correct=2,
                                  same_prediction=2, both_wrong_different=1)
    assert row["lost_to"] == dict(Other=1, SZ=0, waveform=1, space=0, both=0)
    assert row["recovered_from"] == dict(Other=0, SZ=1, waveform=0, space=0, both=1)
    assert "lost_to" not in result["by_true_class"]["Other"]
    assert result["totals"]["identity_only_correct"] == 3
    with pytest.raises(ValueError, match="confusion mismatch"):
        switches.summarize(y, measured, identity, ref)
    with pytest.raises(ValueError, match="six-class labels"):
        switches.summarize(y, identity - 1, measured, ref)


def test_all_focal_categories():
    # For all six possible guesses, repeat guess j exactly j+1 times.
    y = np.repeat(np.arange(6), 21)
    guesses = np.tile(np.repeat(np.arange(6), np.arange(1, 7)), 6)
    ref = {"identity": marginal(y, y), "measured": marginal(y, guesses)}
    rows = switches.summarize(y, y, guesses, ref)["by_true_class"]
    for label, pos in zip(switches.CLASSES[2:], (2, 3, 4, 5)):
        truth = switches.CLASSES[pos]
        expected = dict(Other=1, SZ=2)
        for guess, name in enumerate(switches.CLASSES[2:], start=2):
            if name != truth:
                category = "waveform" if name[0] == truth[0] else "space" if name[1:] == truth[1:] else "both"
                expected[category] = guess + 1
        assert rows[label]["lost_to"] == expected
        assert sum(rows[label]["recovered_from"].values()) == 0


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("fault", ["none", "label_order", "arm_order", "row_order", "model_sha", "npz_sha"])
def test_input_authentication(tmp_path, monkeypatch, fault):
    y = np.array([0, 1, 2, 3, 4, 5, 2])
    counts = np.bincount(y).tolist()
    monkeypatch.setattr(switches, "COUNTS", counts)
    scope = tmp_path / "scope"
    scope.write_text("Synthetic check")
    monkeypatch.setattr(switches, "SCOPE", digest(scope))
    logits = np.arange(2 * len(y) * 6, dtype=np.float32).reshape(2, len(y), 6)
    np.save(tmp_path / "val_labels.npy", y)
    for arm, x in zip(("measured", "identity"), logits):
        np.save(tmp_path / f"val_logits_{arm}.npy", x)
    output = {p.name: digest(p) for p in tmp_path.glob("*.npy")}
    meta = dict(plan_sha256=switches.PLAN, manifest_sha256="fixture")
    receipt = dict(**meta, test_evaluated=False, class_counts={"val": counts}, output_sha256=output,
                   label_sha256={"val": output["val_labels.npy"]})
    (tmp_path / "receipt.json").write_text(json.dumps(receipt))
    if fault == "label_order":
        y = np.roll(y, 1)
    if fault == "arm_order":
        logits = logits[::-1]
    if fault == "row_order":
        # Identical labels. Only a row-level logit check can detect this reorder.
        logits[:, [2, 6]] = logits[:, [6, 2]]
    archive = tmp_path / "predictions.npz"
    np.savez(archive, y=y, logits=logits)
    cm = marginal(y, logits[0].argmax(1))
    summary = dict(n=len(y), class_counts=counts, confusions=dict(measured=cm, identity=cm))
    report = dict(**meta, classes=switches.CLASSES, model_receipt_sha256=digest(tmp_path / "receipt.json"),
                  arrays_sha256={archive.name: digest(archive)}, analyses=dict(block368=summary, block736=summary))
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report))
    monkeypatch.setattr(switches, "REPORT", digest(path))
    if fault == "model_sha":
        (tmp_path / "val_logits_identity.npy").write_bytes(b"altered")
    if fault == "npz_sha":
        archive.write_bytes(b"altered")
    if fault == "none":
        values = switches.inputs(tmp_path, tmp_path, scope)
        assert switches.summarize(*values[:4])["totals"]["same_prediction"] == 7
    else:
        with pytest.raises(ValueError, match="digest mismatch|order mismatch"):
            switches.inputs(tmp_path, tmp_path, scope)
