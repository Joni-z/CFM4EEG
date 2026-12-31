"""Audit label support without reading any model outputs."""
import hashlib
import json
from pathlib import Path

import numpy as np


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def support(y, group):
    unit = np.unique(group, return_inverse=True)[1].reshape(-1)
    c = np.zeros((unit.max()+1, y.max()+1), int)
    np.add.at(c, (unit,y), 1)
    w = c / c.sum(0)
    eff = 1/(w*w).sum(0)
    scale = np.linalg.norm(w.mean(1))
    return dict(n=len(y), units=len(c), patients=(c>0).sum(0).tolist(),
                windows=c.sum(0).tolist(), largest_share=w.max(0).tolist(),
                effective=eff.tolist(), scale=float(scale), half_width=float(1.96*scale),
                equivalent=float(1/scale**2))


if __name__ == '__main__':
    import sys
    base = Path(sys.argv[1])
    out = {}
    for d, fp in [('tusz', 'f5761afe294f02d6ad6da1bd83f7ba268d160d0572dac1ef66c6205892a5e051'),
                  ('isruc','67adea5dbecefee9b3f52e012ac871fdb087247d88ee9beaa53b03f005a18a31')]:
        p = base/'CFM4EEG-structure-20261219/data'/d/'val_patient.npy'
        data = base/'CFM4EEG-rebuild-20261021/data/processed'/d
        meta = json.loads(p.with_suffix('.json').read_text())
        assert meta['sha256'] == sha(p) == fp and meta['manifest_sha256'] == sha(data/'manifest.json')
        y = np.load(data/'val_labels.npy',allow_pickle=False).reshape(-1)
        g = np.load(p,allow_pickle=False)
        assert y.shape == g.shape and len(y)==meta['n'] and len(set(g))==meta['patients']
        out[d] = support(y,g)
    with open('support.json','x') as f:
        json.dump(out,f,indent=2)
