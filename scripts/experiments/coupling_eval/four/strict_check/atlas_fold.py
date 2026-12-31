"""OOF atlas, in original row order. Never instantiate the all-split atlas class."""
from pathlib import Path
import hashlib
import json
import os
import sys
import numpy as np

from common import (NAMES, FOLD_SHA, CUT_SHA, compact, equivalent, gain, linear, linked, pinned,
                    read, require, save, sha, split_rows, standardize)


def columns(root, d, split, full):
    require(d in NAMES and split in ('train', 'val'), 'closed data')
    atlas = root / 'CFM4EEG-cfc-atlas-20261221'
    folder = atlas / 'data' / d
    sys.path.insert(0, str(atlas / 'src-9'))
    import cfc_atlas_probe as ap
    recipe = json.loads(read(folder / 'probe/recipe.json'))
    for filename, checksum in recipe['source'].items():
        require(sha(atlas / 'src-9' / filename) == checksum, 'feature code')
    processed = root / 'CFM4EEG-rebuild-20261021/data/processed' / d
    manifest = sha(processed / 'manifest.json')
    require(manifest == ap.vf.COHORTS[d][1], 'manifest')
    spec = folder / (split + '.json')
    require(sha(spec) == recipe['records'][split], 'feature record')
    spec = json.loads(read(spec))
    label_file = processed / f'{split}_labels.npy'
    y = np.load(label_file, allow_pickle=False).reshape(-1).astype(int)
    require(spec['safe'] and spec['n'] == len(y), 'feature count')
    hashes = {'manifest': manifest, 'labels': sha(label_file)}
    names = {k: [c.split('|') for c in v] for k, v in ap.af.names().items()}

    def load(key):
        p = folder / f'{split}_{key}.npy'
        hashes[key] = sha(p)
        require(hashes[key] == spec['files'][key]['sha256'], 'feature checksum')
        raw = np.load(p, mmap_mode='r', allow_pickle=False)
        require(len(raw) == len(y), 'row count')
        return raw

    x = {}
    if full:
        path = root / 'CFM4EEG-v6-atlas-20261215/results' / d / f'{split}_summaries.npy'
        hashes['spectrum'] = sha(path)
        spectrum = np.load(path, mmap_mode='r', allow_pickle=False)[:, :96]
        x['M'] = np.column_stack([spectrum, load('marginal')]).astype('f4')
        require(x['M'].shape == (len(y), 516), 'wrong baseline')
    for a in ['real', 'perm']:
        key = 'local_' + a
        idx = []
        for kind in ('PAC', 'AAC'):
            family, rule = ap.strength(kind, a)
            keep = [i for i, c in enumerate(names[key]) if rule(c)]
            require(family == key and len(keep) == 36, 'wrong coupling columns')
            idx.extend(keep)
        x[a] = load(key)[:, idx].astype('f4')
    return x, y, hashes


def verify_waveforms(data, f, meta, d):
    raw = np.load(data / 'train_signals.npy', mmap_mode='r')
    rows = data / 'train_rows.npy'
    rows = np.load(rows) if rows.is_file() else np.arange(len(raw))
    require(len(rows) == len(f['y']), 'signal and label length')
    keys = np.empty(len(rows), dtype='V32')
    zero = np.zeros(len(rows), bool)
    for i, j in enumerate(rows):
        if d == 'iiic':
            zero[i] = not np.any(raw[j])
        keys[i] = hashlib.sha256(np.ascontiguousarray(raw[j])).digest()
    require(hashlib.sha256(keys).hexdigest() == meta['waves'], 'original waveform order')
    wave = compact(keys)
    if d == 'tuev':
        require(equivalent(linked(f['unit'], wave), f['component']), 'wrong patient components')
    else:
        patient = Path(os.environ['PATIENT_MAP']) / 'train_patient.npy'
        require(sha(patient) == meta['mapping_sha256'] ==
                '192ac4a2ddc9515a333d53d1f1ab5a4b44b338cd16262bed82cce8b971eb90d2', 'wrong map')
        require(np.array_equal(compact(np.load(patient)), f['unit']), 'patient row mismatch')
        require(np.array_equal(zero, f['zero']), 'wrong zero rows')
        require(equivalent(wave, f['wave']), 'wrong duplicates')
    for q in range(4):
        train, hold, _ = split_rows(f, q)
        require(not np.intersect1d(wave[train], wave[hold]).size, 'duplicate in held fold')


def fit_atlas(x, f):
    y = f['y']
    z = {a: np.full((len(y), 6), np.nan) for a in ('real', 'perm')}
    folds = []
    for q in range(4):
        fit, hold, cut = split_rows(f, q)
        desc = {'hold': len(hold), 'fit': len(fit), 'removed': len(cut)}
        m = standardize(x['M'], fit)
        for a in z:
            features = np.column_stack([m, standardize(x[a], fit)])
            w, desc[a + '_iterations'] = linear(features[fit], y[fit])
            z[a][hold] = features[hold] @ w[:-1] + w[-1]
            del features
        print('fold', q, desc, flush=True)
        folds.append(desc)
    require(all(np.isfinite(v).all() for v in z.values()), 'incomplete atlas predictions')
    return z, folds


def main(d, folder):
    root = Path(os.environ['ARCHIVE'])
    f, meta = pinned(folder, d)
    x, y, hashes = columns(root, d, 'train', True)
    require(np.array_equal(y, f['y']), 'training labels')
    require(all(hashes[k] == meta[k] for k in ('labels', 'manifest')), 'different training arrays')
    verify_waveforms(root / 'CFM4EEG-rebuild-20261021/data/processed' / d, f, meta, d)
    print(d, 'source rows, labels, folds and exclusions verified', flush=True)
    z, folds = fit_atlas(x, f)
    output = Path(d + '-atlas.npz')
    with output.open('xb') as stream:
        np.savez(stream, **z, **f)
    count = np.bincount(y)
    score = np.bincount(y, weights=gain(z['real'], z['perm'], y)) / count
    save(d + '-receipt.json', dict(hashes=hashes, scores_sha=sha(output), code=sha(__file__),
         common=sha('common.py'), folds_sha=FOLD_SHA[d], cuts_sha=CUT_SHA[d]))
    save(d + '-summary.json', dict(dataset=d, labels=NAMES[d], folds=folds, n=len(y),
         counts=count, units=len(np.unique(f['unit'])), components=len(np.unique(f['component'])),
         x_mbit=score, balanced_mbit=score.mean(), job=os.getenv('SLURM_JOB_ID')))


if __name__ == '__main__':
    main(sys.argv[1], Path(sys.argv[2]))
