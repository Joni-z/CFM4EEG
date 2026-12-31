"""Bind the training-side atlas to the heldout strict predictions and render aggregates."""
from pathlib import Path
import argparse
import json
import numpy as np

from common import (FOLD_SHA, CUT_SHA, NAMES, N, pinned, read, require, save, sha, split_rows,
                    gain, first_indices)
from ranking import (CONTROLS, PAIRS, evaluate, interval, resample)


def load_atlas(root, d, f):
    receipt = json.loads(read(root / (d + '-receipt.json')))
    path = root / (d + '-atlas.npz')
    require(receipt['scores_sha'] == sha(path) and receipt['folds_sha'] == FOLD_SHA[d]
            and receipt['cuts_sha'] == CUT_SHA[d], 'wrong atlas receipt')
    with np.load(path) as cache:
        for key in f:
            require(np.array_equal(f[key], cache[key]), 'atlas alignment ' + key)
        atlas = {k: cache[k] for k in ('real', 'perm')}
    require(all(v.shape == (len(f['y']), 6) and np.isfinite(v).all() for v in atlas.values()),
            'incomplete atlas')
    return atlas


def check_fit(f, details):
    require(len(details) == 16, 'need sixteen held-out cells')
    expected = set()
    wave = f.get('wave', f['component'])
    for record in details:
        i, j = record['outer'], record['inner']
        query = (f['outer'] == i) & (f['inner'] == j)
        candidates = (f['outer'] == i) & ~query
        cut = np.isin(wave[candidates], wave[query]).sum()
        require(record['held'] == query.sum() and record['removed'] == cut
                and record['fit'] == candidates.sum() - cut, 'wrong inner fit')
        expected.add((i, j))
    require(expected == {(i, j) for i in range(4) for j in range(4)}, 'repeated cell')


def load_scores(folder, d, f):
    source = json.loads(read(folder / 'source.json'))
    require(source['split']['sha256'] == FOLD_SHA[d] and
            source['split'].get('removed_sha256', CUT_SHA['tuev']) == CUT_SHA[d], 'wrong split completion')
    require(len(source['score']) == len(source['fit']) == 3, 'missing seed data')
    data = {a: [] for a in ('real', 'perm', 'off')}
    for seed in range(3):
        path = folder / f'oof-seed{seed}.npz'
        score = source['score'][seed]
        fit = source['fit'][seed]
        require(score['dataset'] == fit['name'] == d and score['seed'] == fit['seed'] == seed,
                'different seeds or dataset')
        require(score['fold_sha256'] == FOLD_SHA[d] and score['oof_sha256'] == sha(path),
                'wrong source')
        require(sorted(t['fold'] for t in score['folds']) == list(range(4)), 'outer fold missing')
        for desc in score['folds']:
            rows = split_rows(f, desc['fold'])
            require([desc[k] for k in ('fit', 'held', 'removed')] == list(map(len, rows)), 'outer counts')
        with np.load(path, allow_pickle=False) as raw:
            require(int(raw['seed']) == seed and str(raw['fold_sha256']) == FOLD_SHA[d],
                    'OOF scores mislabeled')
            for k in ('y', 'inner', 'outer'):
                require(np.array_equal(f[k], raw[k]), 'OOF alignment ' + k)
            data['off'].append(raw['logits'])
        with np.load(folder / f'pred-seed{seed}.npz', allow_pickle=False) as pred:
            for a in ('real', 'perm'):
                key = 'strict_' + a
                check_fit(f, fit['fits'][key])
                data[a].append(pred[key])
    return {a: np.stack(v) for a, v in data.items()}


def practical(y, unit, net):
    """Mirror the heldout 4,000-draw, original unit bootstrap for the kappa gate."""
    n = int(unit.max()) + 1
    w = np.vstack((np.ones(n), np.random.default_rng(0).multinomial(n, np.full(n, 1 / n), size=4000)))

    def all_k(z):
        keys = 36 * unit + 6 * y + z.argmax(1)
        cm = (w @ np.bincount(keys, minlength=n*36).reshape(n, 36)).reshape(-1, 6, 6)
        size = cm.sum((1, 2))
        expected = (cm.sum(1) * cm.sum(2)).sum(1)
        return (cm.trace(axis1=1, axis2=2) * size - expected) / (size**2 - expected)

    k = {a: np.stack([all_k(z) for z in scores]) for a, scores in net.items()}
    diffs = {a: k['real'] - k[a] for a in CONTROLS}
    return {a: interval(v.mean(0)) for a, v in diffs.items()}


def verify_independent(result, folder):
    """If the producing worker has finished reporting, also match its strict summaries."""
    source = folder / 'source.json'
    require(source.is_file(), 'missing independent reference')
    ref = json.loads(read(source))['strict']
    require(ref['windows'] == result['n'] and ref['clusters'] == result['units'], 'different units')
    for arm in ('off', 'real', 'perm'):
        truth = [z['kappa'] for z in ref['runs'][arm]]
        np.testing.assert_allclose(truth, result['kappa'][arm], rtol=0, atol=1e-10)
    for a in CONTROLS:
        pair = ref['pairs']['real-' + a]
        np.testing.assert_allclose(pair['by_seed'], result['delta_kappa'][a]['per_seed'], atol=1e-10)
        np.testing.assert_allclose(pair['ci'], result['delta_kappa'][a]['ci'], atol=1e-10)
        recall = np.subtract(ref['mean']['real']['recall'], ref['mean'][a]['recall'])
        np.testing.assert_allclose(recall, result['class'][a]['y'], atol=1e-10)
    require(ref['passed'] == result['practical_gate'], 'kappa decision')
    return True


def evaluation_only(d, f, atlas):
    y, c = f['y'], f['component']
    w = resample(f['outer'], c, N)
    table = lambda v: np.bincount(6*c + y, weights=v, minlength=w.shape[1]*6).reshape(-1, 6)
    n = table(np.ones(len(y)))
    totals = w @ n
    def values(ix=None):
        if ix is not None:
            v = gain(atlas['real'][:, ix], atlas['perm'][:, ix], (y == ix[1]).astype(int))
        else:
            v = gain(atlas['real'], atlas['perm'], y)
        with np.errstate(invalid='ignore'):
            score = w @ table(v) / totals
        return score if ix is None else score[:, ix].mean(1)
    x = values()
    return dict(dataset=d, rows=len(y), units=len(first_indices(f['unit'])), components=w.shape[1],
                groups=(n > 0).sum(0), n_draws=N, balanced_mbit=interval(x.mean(1)),
                by_class={k: interval(x[:, j]) for j, k in enumerate(NAMES[d])},
                pairs={NAMES[d][i] + '-' + NAMES[d][j]: interval(values([i, j])) for i, j in PAIRS})


def run(d, folder, root, prep=False):
    require(prep or (folder / 'source.json').is_file(), 'awaiting source.json')
    f, _ = pinned(folder, d)
    atlas = load_atlas(root, d, f)
    if prep:
        return evaluation_only(d, f, atlas)
    net = load_scores(folder, d, f)
    result = evaluate(d, f, atlas, net)
    delta = practical(f['y'], f['unit'], net)
    for a in CONTROLS:
        m = result['delta_kappa'][a]
        require(abs(delta[a]['value'] - m['mean']) < 1e-10, 'kappa mismatch')
        m['ci'] = delta[a]['ci']
    result['practical_gate'] = bool(result['both_at_least_005'] and delta['perm']['ci'][0] > 0
        and all(min(result['delta_kappa'][a]['per_seed']) > 0 for a in CONTROLS))
    result['matches_source_report'] = verify_independent(result, folder)
    if (root / (d + '-evaluation.json')).is_file():
        prior = json.loads(read(root / (d + '-evaluation.json')))
        for level, names, key in [('class', result['labels'], 'by_class'), ('pair', result['pairs'], 'pairs')]:
            np.testing.assert_allclose(result[level]['x_mbit'],
                                       [prior[key][label]['value'] for label in names], atol=1e-8, rtol=0)
    return result


def render(r):
    def fmt(x):
        return '—' if x is None or not np.isfinite(x) else f'{x:+.3f}'
    def ci(x):
        return '—' if x is None else ' 到 '.join(fmt(v) for v in x)
    outcomes = {'supported': '支持', 'nonpositive': '方向不支持',
                'insufficient': '证据不足', 'descriptive': '只描述'}
    lines = [f"# {r['dataset'].upper()} 训练集折外排序", '',
             '三层排序' + ('全部通过。' if r['all_supported'] else '未全部通过。'),
             f"{r['n']:,} 行，{r['units']} 个原始单位，{r['components']} 个抽样组。"
             '按外折分层整组重抽 10,000 次，固定读出和三个种子。只计净纠错。', '',
             '|层次|真减对照|ρ|95% 区间|有效次数|随机均值|随机 95% 分位|达到实测值的比例|三个种子|判定|',
             '|---|---|---:|---|---:|---:|---:|---:|---|---|']
    for key, label in [('class', '类别'), ('pair', '类对'), ('unit', '患者')]:
        x = r[key]
        for arm, title in [('perm','打乱'), ('off','不加')]:
            item = x[arm]
            rank, null = item['rho'], item['chance']
            decision = outcomes[x['decision']] if arm == 'perm' else ''
            lines.append(f"|{label}|{title}|{fmt(rank['value'])}|{ci(rank['ci'])}|{rank['valid']}|"
                         f"{fmt(null['mean'])}|{fmt(null['q95'])}|{fmt(null['tail'])}|"
                         f"{', '.join(map(fmt, item['per_seed']))}|{decision}|")
    lines.extend(['', '类别和类对使用同一组 720 个类别排列。患者按外折、主类及合组构成整组置换。'
                  '区间不含重训变动。两库均按患者分折。', ''])
    for arm, title in [('perm','打乱'), ('off','不加')]:
        v = r['delta_kappa'][arm]
        lines.append(f"- 真减{title}的平均 κ 为 {fmt(v['mean'])}，原单位重抽 4,000 次区间 {ci(v['ci'])}。")
    lines.extend(['', '按折外方案的实际增益门槛' + ('通过。' if r['practical_gate'] else '未过。'), '',
                  '|类别或类对|毫比特|真减打乱百分点|真减不加百分点|', '|---|---:|---:|---:|'])
    for key, names in [('class', r['labels']), ('pair', r['pairs'])]:
        row = r[key]
        for j, name in enumerate(names):
            lines.append(f"|{name}|{row['x_mbit'][j]:+.1f}|{row['perm']['y'][j]*100:+.2f}|"
                         f"{row['off']['y'][j]*100:+.2f}|")
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('dataset', choices=NAMES)
    p.add_argument('folder', type=Path)
    p.add_argument('--root', type=Path, default=Path.cwd())
    p.add_argument('--atlas-only', action='store_true')
    args = p.parse_args()
    result = run(args.dataset, args.folder, args.root, args.atlas_only)
    prefix = args.dataset + ('-evaluation' if args.atlas_only else '-ranks')
    save(prefix + '.json', result)
    if not args.atlas_only:
        with open(prefix + '.md', 'x') as stream:
            stream.write(render(result))
    print('verified', args.dataset, prefix)
