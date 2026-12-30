"""Equal-patient gains over all five seeds, IIIC -> TUEV. Training and validation windows only.

    python equal_patients.py TUEV OUT      OUT as in scripts/experiments/cross_dataset.py, with repeat/ and terminal/

class_equal: within each class every patient weighs the same, class totals unchanged (the L14 definition).
patient_equal: every patient weighs the same over all of its windows. drop_k: class_equal without the k
patients that help real most.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts/experiments"))
import cross_dataset as cd

tuev, out = Path(sys.argv[1]), Path(sys.argv[2])
rows, y = cd.shared(tuev, "tuev")
g = np.concatenate([np.load(out / "tuev" / f"{s}_patient.npy")[rows[s]] for s in rows])
g = np.unique(g, return_inverse=True)[1]
n = g.max() + 1


def read(*files):
    return {k: v for f in files for k, v in np.load(out / f).items()}


def kappa(c):
    return float(cd.kappa(c.reshape(9)))


name = "logits-iiic-tuev.npz"
result = {}
for epoch, z in (("best", read(name, f"repeat/{name}")), ("last", read(f"terminal/{name}"))):
    c = {k: np.stack([np.bincount((y * 3 + v.argmax(1))[g == i], minlength=9) for i in range(n)]).reshape(n, 3, 3).astype(float)
         for k, v in z.items()}
    held = next(iter(c.values())).sum(2)
    total = held.sum(0)

    def by_class(m, keep):
        h = held[keep]
        return kappa((m[keep] / np.maximum(h, 1)[:, :, None]).sum(0) * (total / (h > 0).sum(0))[:, None])

    def by_patient(m, keep):
        return kappa((m[keep] / m[keep].sum((1, 2), keepdims=True)).sum(0))

    for seeds in ((3, 4, 5), (6, 7), (3, 4, 5, 6, 7)):
        for b in ("off", "perm"):
            def gain(f, keep):
                return float(np.mean([f(c[f"real{s}"], keep) - f(c[f"{b}{s}"], keep) for s in seeds]))
            keep, drops = np.ones(n, bool), []
            row = dict(pooled=gain(lambda m, k: kappa(m[k].sum(0)), keep), class_equal=gain(by_class, keep), patient_equal=gain(by_patient, keep))
            for _ in range(5):
                worst = min(np.flatnonzero(keep), key=lambda i: gain(by_class, np.where(np.arange(n) == i, False, keep)))
                keep[worst] = False
                drops.append(gain(by_class, keep))
            row.update(drop_1=drops[0], drop_5=drops[-1])
            result.setdefault(epoch, {}).setdefault("seeds " + ",".join(map(str, seeds)), {})[f"real-{b}"] = {k: round(v, 4) for k, v in row.items()}
print(json.dumps(result, indent=1))
