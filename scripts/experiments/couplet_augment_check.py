"""How far does each training augmentation move the 72 standardized columns? Training windows only."""
import sys
import numpy as np, torch
from pathlib import Path
import v6_atlas_features as vf
from paclock_bench.models.couplet import Couplet
from paclock_bench.models.paclock.augment import _make
d = sys.argv[1]
p, _ = vf.paths(Path("/scratch/zz5070"), d)
x = np.load(p / "train_signals.npy", mmap_mode="r")
i = np.sort(np.random.default_rng(1).choice(len(x), 3200, replace=False))
x = torch.as_tensor(np.stack([x[j] for j in i])).float()
torch.manual_seed(0)
m = Couplet(d, x.shape[-1], 6, "real")
def feats(aug=None):
    out = []
    for b in x.split(32):
        out.append(m.measure(b if aug is None else aug(b)))
    f = torch.cat(out).double()
    return f
clean = feats()
ok = clean.isfinite().all(1)
clean = clean[ok]; mu, sd = clean.mean(0), clean.std(0)
c = (clean - mu) / sd
print(d, "windows", len(c), "stored SD", float(x.std(-1).median()))
for spec in ("flip1.0", "jitter0.05", "mask0.2", "channel0.2", "frequency0.2"):
    a = _make(spec).train()
    f = (feats(a)[ok] - mu) / sd
    good = f.isfinite().all(1); f, k = f[good], c[good]
    r = ((f - f.mean(0)) * (k - k.mean(0))).mean(0) / (f.std(0) * k.std(0))
    shift = (f - k).mean(0)
    for name, s in (("PAC", slice(0, 36)), ("AAC", slice(36, 72))):
        print(f"  {spec:13s}{name} corr with clean: median {r[s].median():.2f} min {r[s].min():.2f} | mean shift in SD: median|.| {shift[s].abs().median():.2f} max|.| {shift[s].abs().max():.2f}")
