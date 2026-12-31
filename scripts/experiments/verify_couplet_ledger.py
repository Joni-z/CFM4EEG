"""Check the 2026-12-31 Couplet import offline. No model or EEG files are needed."""
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / 'experiments'
OLD_SIZE = 5966507
OLD_SHA = '6e934c908d1d2c2b6c68fa38b43432023b4647c90f61544395b802a829f58be6'
CARDS = {'L7': 9, 'L8': 9, 'L9-screen': 18, 'L9': 30, 'L10': 30, 'L12': 13,
         'L17': 30, 'L18': 24, 'L19': 9, 'L20': 12}
TEST_COLS = ('primary_value', 'cohen_kappa', 'pr_auc', 'average_precision', 'auroc',
             'balanced_acc', 'weighted_f1', 'accuracy', 'test_windows', 'metrics_json')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(name):
    with (EXP / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def audit(name):
    return json.loads((EXP / 'audits' / (name + '.json')).read_text())


def check_scores(row, rec):
    """Check against the published cohorts, indexed by arm, fold and seed."""
    v = rec['validation']
    card, d, s = v['card'], row['dataset'], int(row['seed'])
    arm = row['run_name'].split('-')[-1]
    assert json.loads(row['diagnostic']) == v
    assert row['primary_metric'] == v['metric'] == ('pr_auc' if d == 'tusz' else 'cohen_kappa')
    binding = audit('coupling-evaluation-20261231/prediction-3')['data'][d]
    assert row['data_binding'] == binding['hashes']['manifest']
    assert float(row['best_val']) == rec['best_val']
    if card != 'L17':
        curve = rec['val_curve']
        assert rec['best_val'] == max(curve) and int(row['peak_index']) == curve.index(max(curve))
        assert v['value'] == (curve[-1] if card in ('L9-screen', 'L9', 'L10') else max(curve))
    if card in ('L7', 'L8', 'L9', 'L10'):
        family = {'L9': 'stable', 'L10': 'separate'}.get(card, 'basic-trunk')
        a = audit(f'coupling-method-20261222/{family}-{d}')
        i = a.get('seeds', [0, 1, 2]).index(s)
        assert a['curves'][arm][i] == curve
    elif card == 'L9-screen':
        a = audit('coupling-method-20261222/schedule')['last_epoch']
        assert a[d][str(rec['epochs_run'])][s] == v['value']
    elif card == 'L12':
        assert d == 'tuev' and row['status'] == 'completed_with_test_summary'
        training = audit('tokenizer-split-20261230/training-tuev')['runs']
        assert [x['val_curve'] for x in training if (x['arm'], x['seed']) == (arm, s)] == [curve]
        test = audit('tokenizer-split-20261230/test-tuev')
        archived = test['runs'][arm + str(s)]
        assert json.loads(row['metrics_json']) == archived
        assert int(row['test_windows']) == test['windows'] == 29421
        assert float(row['primary_value']) == float(row['cohen_kappa']) == archived['kappa']
        for field in ('balanced_acc', 'weighted_f1', 'accuracy'):
            assert float(row[field]) == archived[field]
        assert all(not row[k] for k in ('pr_auc', 'auroc', 'average_precision'))
    elif card in ('L17', 'L18'):
        a = audit(f'couplet-trunk-20261231/results-{d}')
        f = v.get('fold', -1)
        if f != -1:
            split = a['inputs']['folds'][f]
            assert v['fold_sha256'] == a['inputs']['fold_sha256']
            assert v['fit_windows'] + split['rows'] + split.get('removed', 0) == binding['rows']
            assert f"fold{f}_{split['groups']}p_{split['rows']}w" in row['protocol']
        if card == 'L17':
            raw = next(x for x in a['receipts'] if x['fold'] == f and x['seed'] == s)
            assert raw == rec['ema_receipt'] and not row['peak_index']
            assert v['raw_epoch3'] == raw['raw']['metrics']['cohen_kappa']
            assert v['value'] == raw['ema']['metrics']['cohen_kappa'] == rec['best_val']
        else:
            assert f != -1 and v['scope'].startswith('validation_')
            selection = next(x for x in a['selected'] if x['seed'] == s)['folds'][f]
            assert selection['kappa'] == v['value'] and selection['sha256'] == row['checkpoint_sha256']
            assert v['outer_holdout_kappa'] == a['oof']['arms']['selected']['folds'][f][s]
    elif card == 'L19':
        sel = audit('coupling-evaluation-20261231/four-cohort')['data'][d]['selection']
        a = next(x for x in sel if x['seed'] == s)
        assert a['original'] == v['value'] and a['checkpoint'] == row['checkpoint_sha256']
        assert a['record'] == v['receipt_sha256']
        if d == 'tusz':
            assert row['metric_convention'] == 'project_trapezoid_PR'
            assert a['n_select'] == rec['config']['val_subsample'] == 20000
    elif card == 'L20':
        a = audit('couplet-window-20261231/second-implementation')['own_cohort'][d]
        assert math.isclose(a['kappa'][arm][s], v['value'], rel_tol=0, abs_tol=2e-12)
    if card != 'L12':
        assert row['status'] == 'completed_validation_only' and all(not row[k] for k in TEST_COLS)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O; assertions are required')
    csv.field_size_limit(sys.maxsize)
    data = (EXP / 'runs.csv').read_bytes()
    assert sha(data[:OLD_SIZE]) == OLD_SHA
    all_rows = rows('runs.csv')
    assert len(all_rows) == len({r['record_id'] for r in all_rows}) == 1798 + sum(CARDS.values())
    new = all_rows[1798:]
    print('PASS 1798 old rows and header, byte-identical prefix', OLD_SIZE, 'bytes, SHA256', OLD_SHA)
    manifest = json.loads((EXP / 'summary.json').read_text())
    assert manifest['clinical_records'] == len(all_rows)
    bundle = 'experiments/receipts/couplet-20261231.jsonl'
    for name in [bundle, 'experiments/audits/tokenizer-split-20261230/test-tuev.json']:
        assert sha((ROOT / name).read_bytes()) == manifest['input_hashes'][name]
    receipts = [json.loads(x) for x in (ROOT / bundle).read_text().splitlines()]
    lookup = {(x['name'], x['seed']): x for x in receipts}
    assert len(lookup) == len(receipts) == len(new)
    keys = Counter((r['run_name'], int(r['seed'])) for r in all_rows if r['seed'].isdigit())
    assert all(keys[k] == 1 for k in lookup)
    source = {x['artifact_sha256']: x for x in map(json.loads, (EXP / 'source-records.jsonl').read_text().splitlines())}
    owners = {x['record_id']: x['owner'] for x in rows('ownership/ownership-runs.csv')}
    checkpoints = {(x['host'], x['checkpoint_ref']): x for x in rows('checkpoints.csv')}
    cards, hosts, weights = Counter(), Counter(), Counter()
    for row in new:
        rec = lookup[row['run_name'], int(row['seed'])]
        card = rec['validation']['card']
        cards[card] += 1
        assert owners[row['record_id']] == 'operator' and row['encoder_axes'].startswith('双轴')
        assert not rec['test_evaluated'] and not rec['config']['evaluate_test']
        assert row['setting'] == 'scratch' and json.loads(row['config_json']) == rec['config']
        assert row['recipe_id'] and row['model_version']
        src = source[row['artifact_sha256']]
        assert src['training_record_key'] == row['training_record_key'] == row['artifact_sha256']
        assert row['record_id'] == src['training_record_key'][:20]
        payload = json.dumps(src['document'], sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        assert sha(payload.encode()) == row['artifact_sha256']
        assert src['sources'][0]['sha256'] == rec['validation']['receipt_sha256']
        release = json.loads(row['source_release'])
        host = release['host']
        hosts[host] += 1
        assert release == rec['source_run'] and re.fullmatch('[a-f0-9]{40}', release['commit'])
        assert bool(release['slurm']) == (host == 'torch')
        assert row['source_ref'] == host + ':' + rec['source_path']
        check_scores(row, rec)
        if row['checkpoint_ref']:
            ck = checkpoints[host, row['checkpoint_ref']]
            assert row['checkpoint_sha256'] == ck['sha256'] == rec['checkpoint_sha256']
            assert int(ck['bytes']) == rec['checkpoint_bytes'] > 0
            weights[Path(row['checkpoint_ref']).name] += 1
        else:
            assert card == 'L17' and rec['ema_receipt']['fold'] >= 0 and not row['checkpoint_sha256']
    assert cards == CARDS and hosts == {'torch': 142, '145': 42}
    assert weights == {'terminal.pt': 78, 'best.pt': 76, 'average.pt': 6}
    print('PASS 184 unique completions', CARDS, dict(hosts))
    print('PASS 171 validation-only, all test fields empty; 13 paired L13 summaries, 29421 windows each')
    print('PASS 48 outer-fold models, 24 validation-selected and 24 fixed EMA; 160 stored weights', dict(weights))
    pub = json.loads((EXP / 'publication-check.json').read_text())
    assert pub['status'] == 'PASS' and pub['clinical_records'] == len(all_rows)
    active = set(manifest['by_dataset'])
    assert active == {r['dataset'] for r in all_rows} and len(active) == pub['dataset_pages']
    pages = []
    for path in (EXP / 'datasets').glob('*.csv'):
        ids = [r['record_id'] for r in rows(path)]
        if path.stem not in active:
            # The pre-split archive includes two unlinked pages for the other repository.
            assert all(owners[key] == 'demodulation' for key in ids)
            print('OUTSIDE INDEX', path.name, len(ids), 'demodulation rows')
            continue
        assert Counter(ids) == Counter(r['record_id'] for r in all_rows if r['dataset'] == path.stem)
        assert Counter(ids) == Counter(re.findall(r'`([0-9a-f]{20}(?:-natural)?)`', path.with_suffix('.md').read_text()))
        pages.extend(ids)
    assert Counter(pages) == Counter(r['record_id'] for r in all_rows)
    index = (EXP / 'two-axis.md').read_text()
    assert all(index.count(r['record_id']) == 1 for r in new)
    print('PASS 1982 records exported once across', pub['dataset_pages'], 'dataset pages; 184 entries in the two-axis index')


if __name__ == '__main__':
    main()
