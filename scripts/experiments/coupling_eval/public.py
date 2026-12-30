"""Release aggregate estimates only. Run in a private copy after combine.py."""
from pathlib import Path
import json
from math import ceil
import sys


def take(x, keys):
    return {k: x[k] for k in keys.split()}


def rounded(x, n=4):
    if isinstance(x, list):
        return [rounded(v, n) for v in x]
    if isinstance(x, dict):
        return {k: rounded(v, n) for k, v in x.items()}
    if isinstance(x, float):
        return round(x, n)
    return x


def cohort(d):
    out = take(d, 'labels n unit groups groups_by_class counts perm2_order raw_atlas_kappa')
    out['C'] = d['metadata']['C']
    out['atlas'] = {k: rounded(take(v, 'balanced by_class natural balanced_jackknife'), 2)
                    for k, v in d['atlas'].items()}
    out['calibration'] = [dict(draw=v['draw'], mbit=round(v['mbit'], 2),
                               **({'rho': v['rho']} if 'rho' in v else {})) for v in d['calibration']]
    if 'main' in d:
        out.update(take(d, 'max_share effective_groups training_log perm2_vs_model'))
        out['waveforms'] = rounded(d['waveforms'], 2)
        if 'posthoc_drop_shared' in d:
            out['posthoc_drop_shared'] = take(d['posthoc_drop_shared'],
                'excluded groups shared across_folds full_classes perm off')
        out['main'] = {}
        for a, x in d['main'].items():
            row = take(x, 'kappa recall class_order balanced_accuracy changed fixed hurt kappa_equal_waveform')
            row['oracle_kappa_gain'] = ceil(x['oracle_kappa_gain'] * 10000) / 10000
            out['main'][a] = row
        out['pairs'] = {'rho': d['pairs']['rho'], 'pairs': {
            k: dict(n=v['n'], mbit=rounded(v['mbit']['value'], 2),
                    perm=v['perm']['value'], off=v['off']['value'])
            for k, v in d['pairs']['pairs'].items()}}
        out['models'] = {k: {a: take(x, 'seeds mean_dk sd_dk rho seed_rho dk')
                             for a, x in v.items()} for k, v in d['models'].items()}
        p = d['probe']
        out['probe'] = take(p, 'mean_loss smoothed_lower')
        for a in ['held', 'seen']:
            out['probe'][a] = dict(**take(p[a], 'kappa balanced_bits'),
                                  perm={'kappa': p[a]['perm']['kappa']})
    return out


def transfer(t):
    out = take(t, 'labels val_n counts groups')
    out['atlas_mbit'] = rounded(t['atlas']['value'], 2)
    out['batches'] = {}
    for key, x in t['batches'].items():
        m = out['batches'][key] = dict(seeds=x['seeds'])
        for arm in ['perm', 'off']:
            z = m[arm] = dict(all_target_delta_k=t['all_target'][key][arm]['delta_k'])
            for route in ['within', 'cross']:
                y = x[route][arm]
                z[route] = {k: y[k]['value'] for k in ['delta_r', 'rho_conditional', 'rho', 'kappa']}
                z[route]['real_kappa'] = x[route]['real']['kappa']['value']
                z[route]['delta_k'] = y['delta_k']
            z['cross_minus_within'] = take(x['cross_minus_within'][arm], 'rho extra_k')
    return out


def extract(r):
    out = take(r, 'seeds nboot ranking_pass practical_pass dataset_order_match tuev_minus_iiic')
    out['datasets'] = {k: cohort(v) for k, v in r['datasets'].items()}
    out['cross'] = {k: {name: transfer(t) for name, t in v['targets'].items()}
                    for k, v in r['cross'].items()}
    return rounded(out)


if __name__ == '__main__':
    value = extract(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=1))
