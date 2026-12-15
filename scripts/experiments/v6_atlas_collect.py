"""Bundle only the six verified aggregate S1 records. No raw arrays leave Torch."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ("tuev", "iiic", "tusz", "chbmit", "isruc", "tuab")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_bundle(results, plan):
    output = {
        "analysis": "S1 six-cohort PAC atlas",
        "plan": sha(plan),
        "code": {p.name: sha(p) for p in sorted(HERE.glob("v6_atlas*.py"))},
        "datasets": {},
        "verification": {},
    }
    for d in NAMES:
        file = results / d / "report.json"
        receipt = json.loads((file.parent / "validation.json").read_text())
        row = json.loads(file.read_text())
        checks = [
            receipt["status"] == "passed", receipt["dataset"] == d == row["dataset"],
            receipt["report_sha256"] == sha(file),
            receipt["verifier_sha256"] == output["code"]["v6_atlas_verify.py"],
            row["analysis_sha256"] == output["code"]["v6_atlas.py"],
            row["inputs"]["code"] == output["code"]["v6_atlas_features.py"],
            row["plan"] == output["plan"] == row["inputs"]["plan"],
            row["inputs"]["splits"]["test"]["n"] == row["n"],
            receipt["max_score_or_ratio_error"] < 1e-12,
            len(row["validation"]) == 8 and len(row["test"]["permuted"]) == 5,
            all(v["C"] == row["validation"]["F"]["C"] for v in row["validation"].values()),
        ]
        if not all(checks):
            raise ValueError(f"{d} rejected checks {[i for i, ok in enumerate(checks) if not ok]}")
        val = {key: item["score"] for key, item in row["validation"].items()}
        placebo = sum(v for k, v in val.items() if k.startswith("shuffle_")) / 5
        row["validation_contrast"] = dict(increment=val["F+P"] - val["F"],
                                          over_permuted=val["F+P"] - placebo,
                                          mean_permuted=placebo)
        if d == "iiic":
            qc = json.loads((file.parent / "complete_test.json").read_text())
            if (qc["report_sha256"] != receipt["report_sha256"]
                    or qc["code_sha256"] != output["code"]["v6_atlas_qc.py"]):
                raise ValueError("Unbound exploratory IIIC sensitivity")
            row["sensitivity"]["exploratory_complete_test"] = qc
        output["datasets"][d] = row
        output["verification"][d] = receipt
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="Directory of <dataset>/{report,validation}.json pairs")
    parser.add_argument("output", type=Path)
    parser.add_argument("--plan", type=Path, default=HERE.parents[1] / "experiments/audits/v6-atlas-plan.md")
    args = parser.parse_args()
    bundle = checked_bundle(args.results, args.plan)
    with args.output.open("x") as f:
        json.dump(bundle, f, indent=2, allow_nan=False)
        f.write("\n")
