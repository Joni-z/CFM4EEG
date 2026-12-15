"""Post hoc IIIC decision counts from two copies of the same validation predictions.

Supply --scope from git show 747183c:experiments/audits/iiic-shape/stats-appendix.md.
Always index tables by the true class, identity prediction, then measured prediction.
No fitting, scoring of new models or resampling. Only aggregate counts leave the job.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path

import numpy as np

SCOPE = "f4ba0f4105d254cee982c02688c0f69337863b3d10e8bdb206701da7efbf2692"
REPORT = "c561f55ee7b945856dc7036ec963946f1f87d41138bdefe69a7543c6cf8d2979"
PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
CLASSES = ("Other", "SZ", "LPD", "GPD", "LRDA", "GRDA")
COUNTS = [2901, 3092, 2240, 2402, 2407, 2736]
# Per true focal class, the three focal errors in the order below.
WRONG = {2: (4, 3, 5), 3: (5, 2, 4), 4: (2, 5, 3), 5: (3, 4, 2)}
ERRORS = ("Other", "SZ", "waveform", "space", "both")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"digest mismatch for {path.name}")
    return raw


def inputs(models, stats, scope):
    checked(scope, SCOPE)
    report = json.loads(checked(stats / "report.json", REPORT))
    receipt = json.loads(checked(models / "receipt.json", report["model_receipt_sha256"]))
    require(receipt["test_evaluated"] is False, "unexpected test evaluation")
    require(receipt["plan_sha256"] == report["plan_sha256"] == PLAN, "plan mismatch")
    require(receipt["manifest_sha256"] == report["manifest_sha256"], "manifest mismatch")
    require(tuple(report["classes"]) == CLASSES, "class order mismatch")
    require(receipt["class_counts"]["val"] == COUNTS, "validation counts mismatch")
    digests = receipt["output_sha256"]
    require(digests["val_labels.npy"] == receipt["label_sha256"]["val"], "label origin")

    def array(name):
        return np.load(BytesIO(checked(models / name, digests[name])), allow_pickle=False)

    y = array("val_labels.npy")
    n = sum(COUNTS)
    require(y.shape == (n,) and y.dtype.kind in "iu" and np.bincount(y).tolist() == COUNTS,
            "validation labels")
    archive = report["arrays_sha256"]["predictions.npz"]
    source = checked(stats / "predictions.npz", archive)
    with np.load(BytesIO(source), allow_pickle=False) as z:
        require(np.array_equal(y, z["y"]), "validation order mismatch")
        logits = z["logits"]
    require(logits.shape == (2, n, 6) and logits.dtype == np.float32 and np.isfinite(logits).all(),
            "invalid validation logits")
    for i, arm in enumerate(("measured", "identity")):
        other = array(f"val_logits_{arm}.npy")
        require(other.dtype == logits.dtype and np.array_equal(other, logits[i]),
                f"{arm} logits or row order mismatch")
    ref = report["analyses"]["block368"]
    require(ref["n"] == n and ref["class_counts"] == COUNTS, "report denominators")
    require(ref["confusions"] == report["analyses"]["block736"]["confusions"], "report margins")
    provenance = dict(scope_sha256=SCOPE, plan_sha256=PLAN, report_sha256=REPORT,
                      model_receipt_sha256=report["model_receipt_sha256"], predictions_sha256=archive,
                      validation_sha256={name: digests[name] for name in (
                          "val_labels.npy", "val_logits_identity.npy", "val_logits_measured.npy")})
    return y, logits[1].argmax(1), logits[0].argmax(1), ref["confusions"], provenance


def summarize(y, identity, measured, margins):
    for a in (y, identity, measured):
        require(a.shape == (len(y),) and a.dtype.kind in "iu" and ((a >= 0) & (a < 6)).all(),
                "expected equally sized vectors of six-class labels")
    table = np.zeros((6, 6, 6), dtype=np.int64)
    np.add.at(table, (y, identity, measured), 1)
    for arm, axis in (("identity", 2), ("measured", 1)):
        require(np.array_equal(table.sum(axis), margins[arm]), f"{arm} confusion mismatch")
    rows = {}
    for i, label in enumerate(CLASSES):
        cross = table[i]
        n, same, both = int(cross.sum()), int(cross.trace()), int(cross[i, i])
        lost, recovered = int(cross[i].sum()) - both, int(cross[:, i].sum()) - both
        neither = n - both - lost - recovered
        counts = dict(n=n, both_correct=both, identity_only_correct=lost,
                      measured_only_correct=recovered, neither_correct=neither,
                      same_prediction=same, both_wrong_different=neither - (same - both))
        row = dict(identity_by_measured=cross.tolist(), counts=counts)
        if i in WRONG:
            indices = (0, 1, *WRONG[i])
            row["lost_to"] = {k: int(cross[i, j]) for k, j in zip(ERRORS, indices)}
            row["recovered_from"] = {k: int(cross[j, i]) for k, j in zip(ERRORS, indices)}
            require(sum(row["lost_to"].values()) == lost and
                    sum(row["recovered_from"].values()) == recovered, "destination mismatch")
        rows[label] = row
    totals = {key: sum(r["counts"][key] for r in rows.values()) for key in rows["Other"]["counts"]}
    return dict(classes=CLASSES, axes=["identity", "measured"], by_true_class=rows, totals=totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("models", "stats", "scope", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    y, identity, measured, margins, metadata = inputs(args.models, args.stats, args.scope)
    result = summarize(y, identity, measured, margins)
    metadata.update(script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    job=os.getenv("SLURM_JOB_ID"), numpy=np.__version__)
    result.update(provenance=metadata, analysis="Post hoc validation decision counts")
    payload = json.dumps(result, indent=2, allow_nan=False) + "\n"
    with args.out.open("x") as f:
        f.write(payload)
    print("Paired validation counts verified", sha256(payload.encode()).hexdigest())


if __name__ == "__main__":
    main()
