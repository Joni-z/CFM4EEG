"""How much did the window edges contribute to earlier coupling results?

    python cfc_atlas_edge.py ROOT OUT COHORT

Same probes on features filtered the old way (bare window) and the safe way.
Only the main contrast is repeated: M + relation against M and against perm.
"""
import json
import sys
from pathlib import Path

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep


def main(root, out, dataset):
    splits, result = rep.load(root, out, dataset), {}
    for name in ("data", "data-circular"):
        folder = out.parent / name
        c = json.loads((out.parent / "data" / dataset / "probe/recipe.json").read_text())["C"]
        cohort = probe.Cohort(root, folder, dataset)
        y = {s: probe.torch.as_tensor(cohort.labels(s), device=cohort.device) for s in cohort.y}
        plan, loss, score = probe.arms(), {}, {}
        for arm in ("M", *(f"M|{t}|{a}" for t in (*probe.MAIN, "four") for a in ("real", "perm"))):
            _, z = probe.evaluate(cohort, y, plan[arm], c)
            z = {s: z[s][v.keep].astype(float) for s, v in splits.items() if s in z}
            loss[arm] = rep.calibrated_losses(z, splits)
            score[arm] = {s: rep.metric(dataset, v.y, z[s])[0] for s, v in splits.items()}
        result[name] = dict(scores=score, relations={t: {
            k: {s: v.gain(loss[b][s] - loss[f"M|{t}|real"][s]) for s, v in splits.items()}
            for k, b in (("total", "M"), ("specific", f"M|{t}|perm"))} for t in (*probe.MAIN, "four")})
        print(name, json.dumps(score))
        del cohort
        probe.torch.cuda.empty_cache()
    probe.vf.write_json(out / dataset / "edge.json", dict(dataset=dataset, source=probe.source(), result=result))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
