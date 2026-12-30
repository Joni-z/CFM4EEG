"""Reproduce the fixed L15 probe, then redo its two halves with disjoint patients."""
import sys
from pathlib import Path

from analyze import (HERE, ROOT, Cluster, SEEDS, np, json, os, read, load_net,
                     small_probe, summary, plain, halves, loss, ap)
from prepare import P


def validation():
    raw = dict(np.load(HERE / 'iiic-atlas.npz', allow_pickle=False))
    y = np.load(P / 'iiic/val_labels.npy', allow_pickle=False).reshape(-1).astype(int)
    assert np.array_equal(y, raw['y']) and len(y) == 15778
    path = Path(os.environ['PATIENT_MAP']) / 'val_patient.npy'
    assert ap.vf.sha(path) == 'a1374b2cbe04615ecc96386a99810e178069e93f5b47f86e97f512e317d12ef6'
    g = np.unique(np.load(path, allow_pickle=False), return_inverse=True)[1].reshape(-1)
    assert len(g) == len(y) and len(np.unique(g)) == 545
    old = Cluster(y, raw['g'], 20261232)
    new = Cluster(y, g, 20261232)
    assert old.n == 43
    net, _ = load_net('iiic', old)
    return raw, old, new, net


def balanced_half(counts, draw):
    """Fix near-equal patient counts and minimize imbalance without model scores."""
    rng = np.random.default_rng([20261221, draw])
    n = len(counts)
    table = np.column_stack([counts, counts.sum(1)])
    total = table.sum(0)
    best, keep = np.inf, None
    for _ in range(256):
        mask = rng.permutation(n) < n / 2
        left = table[mask].sum(0)
        if np.any(left == 0) or np.any(left == total):
            continue
        err = np.sum((2 * left / total - 1)**2)
        if err < best:
            best, keep = err, mask
    assert keep is not None
    return keep


def describe(raw, group, side, net):
    y = group.y
    estimates = {}
    for a in ('real', 'perm', 'off'):
        scores, bits = [], []
        for z in net['off']:
            v = z if a == 'off' else np.column_stack([z, raw['val_' + a]])
            pred = np.empty_like(z)
            for take in (side, ~side):
                pred[take] = small_probe(v[~take], y[~take], v[take], 6)
            assert np.isfinite(pred).all()
            scores.append(group.score(pred.argmax(1)))
            bits.append(group.simple(loss(pred, y)).mean() / 1000.)
        estimates[a] = (np.array(scores), np.mean(bits))
    return dict(kappa={a: t[0][:, 0].mean() for a, t in estimates.items()},
                balanced_bits={a: t[1] for a, t in estimates.items()},
                **{a: summary((estimates['real'][0] - estimates[a][0]).mean(0))
                   for a in ('perm', 'off')})


def main(task):
    raw, old, new, net = validation()
    assert list(SEEDS) == [8, 9, 10, 11, 12]
    if task == -1:
        side = next(halves(old))[1]
    else:
        assert task in range(10)
        side = balanced_half(new.count, task)[new.g]
    left, right = [np.unique(new.g[m]) for m in (side, ~side)]
    overlap = len(np.intersect1d(left, right))
    assert task == -1 or overlap == 0
    first = raw['first']
    shared = np.intersect1d(first[side], first[~side])
    out = dict(draw=task, patients=[len(left), len(right)], overlap=overlap,
               shared_waveforms=len(shared), shared_rows=np.isin(first, shared).sum(),
               counts=[np.bincount(new.y[m], minlength=6) for m in (side, ~side)])
    if task == -1:
        out['original'] = describe(raw, old, side, net)
    out['patient'] = describe(raw, new, side, net)
    with (HERE / f'probe-{task}.json').open('x') as f:
        json.dump(plain(out), f, allow_nan=False, indent=1)
        f.write('\n')
    print(task, overlap, plain(out['patient']['perm']), flush=True)


if __name__ == '__main__':
    main(int(sys.argv[1]))
