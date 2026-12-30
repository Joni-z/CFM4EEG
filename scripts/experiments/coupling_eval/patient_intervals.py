"""Re-cluster L10 and L15 on patients, holding the original validation predictions fixed."""
import sys

from analyze import (HERE, Cluster, NAMES, COUNTER, SEEDS, halves, rep, load_net, summary, plain,
                     calibrate, loss, fixed_models, pair_stats, diagnostic, np, json, kappa)
from patient_probe import validation
from cross import compare


def branch(net, u):
    """L10 uses a different RNG and sample count than L15."""
    draws = np.random.default_rng(20261230).multinomial(u.n, np.ones(u.n)/u.n, size=2000)
    w = np.vstack([np.ones(u.n), draws])

    def score(z):
        cm = np.bincount((u.g * 6 + u.y)*6 + z.argmax(1), minlength=u.n*36).reshape(u.n, 36)
        return kappa((w @ cm).reshape(-1, 6, 6))

    avg = {a: np.mean([score(z) for z in zz], axis=0) for a, zz in net.items()}
    return {'off': summary(avg['off']),
            **{a+'-'+b: summary(avg[a]-avg[b]) for a, b in
               [('real','off'), ('real','perm'), ('perm','off')]}}


def reference_tuev():
    raw = dict(np.load(HERE/'tuev-atlas.npz'))
    y = raw['y']
    u = Cluster(y, raw['g'], 20261231)
    side = next(halves(u))[1]
    diff = [loss(calibrate(raw[a], y, side), y) for a in ('perm', 'real')]
    net, _ = load_net('tuev', u)
    avg = {a: np.mean([u.score(z.argmax(1)) for z in zz], axis=0) for a, zz in net.items()}
    return dict(mbit=u.classes(diff[0]-diff[1]).mean(1),
                **{a: avg['real'] - avg[a] for a in COUNTER})


def analyze(mode):
    assert mode in ('block', 'patient')
    raw, old, new, net = validation()
    y = old.y
    group = new if mode == 'patient' else old
    side = next(halves(old))[1]
    # The half for calibration/diagnostics is intentionally frozen to the old assignment.
    sp = rep.Split(y, group.g, mode)
    z = {a: calibrate(raw[a], y, side) for a in ('M', 'real', 'perm', 'perm2')}
    diff = {a: loss(z[a], y)-loss(z['real'], y) for a in ('M', 'perm', 'perm2')}
    atlas = {a: group.atlas(v, sp) for a, v in diff.items()}
    x = group.classes(diff['perm'])
    first = raw['first']
    weights = 1 / np.bincount(first)[first]
    main, dk, _ = fixed_models(group, net, side, weights, x)
    pairs = pair_stats(group, z['real'], z['perm'], net, NAMES['iiic'])
    ref = reference_tuev()
    between = {b: summary(ref[b]-dk[b]) for b in COUNTER}
    between['mbit'] = summary(ref['mbit'] - x.mean(1))
    result = dict(unit=mode, groups=group.n, groups_by_class=group.per_class,
                  branch=branch(net, group), atlas=atlas, main=main, pairs=pairs,
                  tuev_minus_iiic=between)
    print(mode, 'L10 and L15 validation scores ready', flush=True)
    result['probe'] = diagnostic('iiic', group, raw, net, side)
    print(mode, 'original frozen probe reproduced', flush=True)
    result['cross'] = {name: compare('iiic', name, interval_groups=new.g if mode=='patient' else None)
                       for name in ['best', 'terminal']}
    return result


def portable(tree):
    """Retain interval estimates and group counts only."""
    if isinstance(tree, dict):
        if 'ci' in tree and 'value' in tree:
            return {k: tree[k] for k in ['value', 'ci', 'valid'] if k in tree}
        out = {k: portable(v) for k, v in tree.items() if isinstance(v, dict)}
        return {k: v for k, v in out.items() if v}
    return {}


if __name__ == '__main__':
    result = analyze(sys.argv[1])
    out = portable(result)
    out.update(groups=result['groups'], groups_by_class=result['groups_by_class'])
    for a in result['atlas']:
        item = result['atlas'][a]
        out['atlas'][a]['classes'] = dict(value=item['by_class'], ci=item['ci_t'])
    for name in result['cross']:
        out['cross'][name]['groups'] = result['cross'][name]['groups']
    path = HERE/('intervals-' + sys.argv[1] + '.json')
    with path.open('x') as f:
        json.dump(plain(out), f, allow_nan=False, indent=1)
        f.write('\n')
    print('completed', sys.argv[1], flush=True)
