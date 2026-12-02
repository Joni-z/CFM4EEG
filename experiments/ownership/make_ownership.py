"""Ownership lists for splitting CFM4EEG (base commit 1f1cc1d) into cfm-operator and demodulation.

Read-only on the repository. Writes ownership-*.csv next to this file.
Owners: operator, demodulation, shared (identical copy in both repositories).
File names avoid the names scanned by scripts/experiments/build_ledger.py.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path('/Users/mr.z/Projects/CFM4EEG')
BASE = '1f1cc1d'
csv.field_size_limit(10**9)


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def table(name):
    text = git('show', f'{BASE}:experiments/{name}').decode('utf-8-sig')
    return list(csv.DictReader(text.splitlines(keepends=True)))


def write(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows), dict(Counter(r['owner'] for r in rows)))


# ---------------------------------------------------------------- runs.csv
runs = table('runs.csv')
C_EVAL = {'9313390815cc919aca52', '9313390815cc919aca52-natural'}


def own_run(r):
    a = r['encoder_axes']
    if a.startswith('双轴'):
        return 'operator', 'two_axis'
    if a == '宿主编码器':
        return 'operator', 'host_encoder_transplant'
    if a.startswith('网格编码器'):
        return 'operator', 'history_grid_time_and_per_band_electrode_no_cross_band'
    if r['record_id'] in C_EVAL:
        return 'operator', 'candidate_c_evaluation'
    if a.startswith('三轴'):
        return 'demodulation', 'three_axis_explicit'
    if a == '平坦编码器':
        return 'demodulation', 'history_flat_raw'
    if a.startswith('频带混合'):
        if r['content_rows'] == '1':
            return 'demodulation', 'three_axis_by_code_default_single_band_row'
        return 'demodulation', 'three_axis_by_code_default_space_over_bands_False'
    if a == '未记录':
        return 'shared', 'handcrafted_feature_baseline' if r['model_display'] == 'feat_best' else 'baseline_model'
    raise SystemExit(f'unassigned run {r["record_id"]} {a}')


run_owner, out = {}, []
for r in runs:
    o, why = own_run(r)
    run_owner[r['record_id']] = o
    out.append(dict(record_id=r['record_id'], owner=o, reason=why, dataset=r['dataset'],
                    run_name=r['run_name'], seed=r['seed'], encoder_axes=r['encoder_axes']))
write('ownership-runs.csv', out)


def combine(owners):
    owners = set(owners)
    return owners.pop() if len(owners) == 1 else 'shared'


# -------------------------------------------------------------- models.csv
by_version = defaultdict(set)
for r in runs:
    by_version[r['model_version']].add(run_owner[r['record_id']])
write('ownership-models.csv', [dict(model_version=m['model_version'], owner=combine(by_version[m['model_version']]),
                                    reason='owners_of_its_runs:' + '+'.join(sorted(by_version[m['model_version']])),
                                    model_display=m['model_display']) for m in table('models.csv')])

# ------------------------------------------------------------- studies.csv
DEMOD_STUDY = ('demod-', 'legacy-triaxial-')
SHARED_STUDY = ('legacy-protocol-reaudit', 'chbmit-four-cells-audit', 'chbmit-control-audit', 'explanation-audit',
                'own-model-audit', 'native-recovery', 'no-training-resolution', 'pretrained145', 'iiic-',
                'cbramod-chbmit-audit')
OP_STUDY = ('autoresearch-', 'cfc-', 'pac-', 'finetuned-cfc-', 'tfm-real-pac', 'original-cfft-', 'frozen_probe',
            'chbmit-c-eval-legacy', 'lenovo-copula')
out = []
for i, s in enumerate(table('studies.csv')):
    n = s['study']
    if n.startswith(DEMOD_STUDY):
        o = 'demodulation'
    elif n.startswith(SHARED_STUDY):
        o = 'shared'
    elif n.startswith(OP_STUDY):
        o = 'operator'
        if n == 'frozen_probe' and re.search(r'triaxial|threeaxis|demod', s['source_ref']):
            o = 'demodulation'
    else:
        raise SystemExit(f'unassigned study {n}')
    out.append(dict(row=i, record_id=s['record_id'], record_kind=s['record_kind'], study=n,
                    experiment=s['experiment'], owner=o, reason='study_name'))
write('ownership-studies.csv', out)

# ----------------------------------------------------------- conflicts.csv
result_owner = {}
for r in runs:
    for x in json.loads(r['original_result_ids'] or '[]'):
        result_owner[x] = run_owner[r['record_id']]
out = []
for i, c in enumerate(table('conflicts.csv')):
    if c['record_id']:
        o, why = run_owner[c['record_id']], 'record_id'
    else:
        ids = set(re.findall(r'[0-9a-f]{12,64}', c['details'] or ''))
        hit = {result_owner[x] for x in ids if x in result_owner}
        o, why = (combine(hit), 'original_result_ids') if hit else ('shared', 'unresolved_kept_in_both')
    out.append(dict(row=i, conflict_id=c['conflict_id'], record_id=c['record_id'], run_name=c['run_name'], owner=o, reason=why))
write('ownership-conflicts.csv', out)

# --------------------------------------------------------- checkpoints.csv
by_sha, by_dir, by_name = defaultdict(set), defaultdict(set), defaultdict(set)
for r in runs:
    o = run_owner[r['record_id']]
    if r['checkpoint_sha256']:
        by_sha[r['checkpoint_sha256']].add(o)
    if not re.fullmatch(r'seed\d+', r['run_name']):  # generic directory name, not a run name
        by_name[r['run_name']].add(o)
    for ref in json.loads(r['all_source_refs'] or '[]'):
        by_dir[str(Path(ref.split(':', 1)[1]).parent)].add(o)
out = []
for i, c in enumerate(table('checkpoints.csv')):
    d = str(Path(c['checkpoint_ref']).parent)
    if by_sha.get(c['sha256']):
        o, why = combine(by_sha[c['sha256']]), 'checkpoint_sha256'
    elif by_dir.get(d):
        o, why = combine(by_dir[d]), 'same_run_directory'
    elif any(part in by_name for part in Path(c['checkpoint_ref']).parts):
        o, why = combine(x for part in Path(c['checkpoint_ref']).parts for x in by_name.get(part, ())), 'run_name_in_path'
    else:
        o, why = 'shared', 'unresolved_kept_in_both'
    out.append(dict(row=i, host=c['host'], checkpoint_ref=c['checkpoint_ref'], sha256=c['sha256'], owner=o, reason=why))
write('ownership-checkpoints.csv', out)

# ----------------------------------------------------- source-records.jsonl
out = []
for line in git('show', f'{BASE}:experiments/source-records.jsonl').decode().splitlines():
    d = json.loads(line)
    key = d['training_record_key'][:20]
    o, why = (run_owner[key], 'training_record_key') if key in run_owner else ('shared', 'no_run_row_kept_in_both')
    out.append(dict(artifact_sha256=d['artifact_sha256'], training_record_key=d['training_record_key'], owner=o, reason=why))
write('ownership-source-records.csv', out)

# --------------------------------------------------------------- git files
BOTH, OP, DE = 'shared', 'operator', 'demodulation'
SIX = 'pac_candidate_search|pac_metric_calibration|pac_singlepath|pac_singlepath_search|pac_token_candidates|pac_tokenizer_learning'
RULES = [
    (r'papers/demodulation/', DE), (r'presentations/demodulation\.pptx$', DE), (r'docs/DEMODULATION_CONTROLS\.md$', DE),
    (r'experiments/audits/demod-', DE),
    (r'configs/model/.*(demodulation|capacity2|threeaxis|legacy-triaxial-identity)', DE),
    (r'scripts/experiments/(demodulation_reconstruction|legacy_rotation_probe)\.py$', DE),
    (r'tests/test_(demodulation_controls|legacy_rotation_probe)\.py$', DE),
    (r'papers/pac/', OP), (r'presentations/pac\.pptx$', OP), (r'docs/(CFC_OPERATOR|PAC_PROBE)\.md$', OP),
    (r'experiments/audits/cfc-stage-comparison-20261116\.md$', BOTH),
    (r'experiments/audits/(README\.md$|baseline-training|chbmit-protocol/)', BOTH),
    (r'experiments/audits/(cfc-|cfft-|finetuned-cfc-|pac-|real-eeg-pac-|tuev-main-checkpoint)', OP),
    (r'experiments/originals/tuev/geometric-fusion/', OP),
    (r'configs/model/(tuev-scratch|tuev-wave-patch)\.yaml$', BOTH),
    (r'configs/model/', OP),
    (rf'scripts/experiments/({SIX}|pac_real_eeg_probe)\.py$', BOTH),
    (r'scripts/experiments/(cfc_|pac_)', OP),
    (r'scripts/experiments/(build_ledger|render_workbook|publish_records)\.py$', BOTH),
    (r'tests/test_(aac_control|cfc_.*|copula_frontend|pac_.*|real_eeg_pac)\.py$', OP),
    (r'tests/', BOTH),
    (r'review/(CFC_|PAC_)', OP), (r'review/', BOTH),
    (r'slurm/torch_pac_readout\.slurm$', OP), (r'slurm/rebuild/', BOTH),
    (r'(paclock_bench|preprocessing|environments|upstream|data_reference)/', BOTH),
    (r'configs/(baselines|datasets|planned|deferred)/', BOTH),
    (r'scripts/(__init__|accept_processed_copy|accept_rebuilt_dataset|audit_processed_rebuild|fetch_upstream|inspect_ckpt)\.py$', BOTH),
    (r'scripts/rebuild/', BOTH),
    (r'docs/(AUDIT|CHBMIT_SCORE_AUDIT|DATA|EXPERIMENTS|MODEL|PROJECT_LAYOUT|UPSTREAM)\.md$', BOTH),
    (r'presentations/README\.md$', BOTH), (r'experiments/(receipts|storage)/', BOTH),
    (r'experiments/datasets/', BOTH),
    (r'experiments/(README\.md|Experiment-Records\.xlsx|checkpoints\.csv|conflicts\.csv|models\.csv|runs\.csv|studies\.csv|'
     r'source-records\.jsonl|summary\.json|publication-check\.json)$', BOTH),
    (r'(README\.md|AGENTS\.md|\.gitignore|\.gitattributes|requirements-dev\.txt)$', BOTH),
]
DERIVED = re.compile(r'experiments/(datasets/|README\.md$|Experiment-Records\.xlsx$|[a-z-]+\.(csv|jsonl|json)$)')
REWRITE = re.compile(r'(README\.md|AGENTS\.md|\.gitignore|docs/(EXPERIMENTS|MODEL|PROJECT_LAYOUT)\.md|presentations/README\.md|'
                     r'experiments/audits/README\.md|scripts/experiments/(build_ledger|publish_records)\.py)$')
out = []
for line in git('ls-tree', '-r', BASE).decode().splitlines():
    meta, path = line.split('\t', 1)
    path = path.strip('"')
    owner = next((o for p, o in RULES if re.match(p, path)), None)
    if owner is None:
        raise SystemExit(f'unassigned file {path}')
    after = 'rebuilt_per_repository' if DERIVED.match(path) else 'edited_per_repository' if REWRITE.fullmatch(path) else 'unchanged'
    out.append(dict(path=path, owner=owner, after_split=after, blob=meta.split()[2]))
write('ownership-files.csv', out)
print('runs reasons', Counter(r['reason'] for r in csv.DictReader((HERE / 'ownership-runs.csv').open())))
