"""Replay frozen validation-best models, without initializing any other split."""
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import torch
import yaml

from paclock_bench.models.build import build_model
from paclock_bench.training.metrics import compute_metrics, primary_metric

from patients import ARCHIVE, DATA, K, VAL, PLAN, inputs, require, sha, save

PREDICTION = '0e2bbcf391302007a294e64124238bb33c32320a8ce1166c67ee9bf301fbf7bc'
REPLAY_MAX = .003


def validate(cfg, rec, idx):
    """Check completion metadata and the original selection rule before replay."""
    require(rec['config'] == cfg and rec['seed'] == idx and rec['name'] == cfg['name']
            and rec['test_evaluated'] is False, 'run mismatch')
    d = cfg['dataset']
    key = primary_metric(d)
    require(rec['selection_metric'] == key and cfg['checkpoint_selection']=='validation_best'
            and not cfg['amp'] and not cfg['evaluate_test'], 'selection')
    require(rec['stopped_by'] in ('epochs','patience'), 'unfinished run')
    epochs = rec['epochs_run']
    require(epochs == cfg['epochs'] or (d=='tusz' and rec['stopped_by']=='patience'
                                       and 0 < epochs <= cfg['epochs']), 'incomplete run')
    curve = np.asarray(rec['val_curve'])
    require(np.isfinite(curve).all() and (len(curve)==epochs if d!='tusz' else len(curve)>epochs),
            'validation cadence')
    require(int(curve.argmax()) == rec['best_val_index'] and
            float(curve.max()) == rec['best_val'] == rec['best_val_metrics'][key], 'wrong best')


def load_validated(d):
    require(sha('plan-3.md')==PLAN and sha('prediction-3.json')==PREDICTION, 'prediction lock')
    project = Path(os.environ['PROJECT'])
    base = ARCHIVE/'CFM4EEG-base-20261231'
    recipe = project/'configs/couplet'/('split/tuev-unsplit.yaml' if d=='tuev' else f'base/{d}.yaml')
    cfg = yaml.safe_load(recipe.read_text())
    kw = cfg['model_kwargs']
    require(cfg['dataset']==d and cfg['num_classes']==K[d] and kw['tokenizer_mode']=='split'
            and kw['split']['arm']=='unsplit' and kw['freq_mixer']=='none'
            and cfg.get('flatten_sequences',False)==(d=='isruc') and not kw.get('couplet'), 'wrong base')
    folders = Path('l12') if d=='tuev' else base/'runs'/cfg['name']
    paths = [folders/f'seed{i}' for i in range(3)]
    require(all((p/'validation_result.json').is_file() and (p/'best.pt').is_file() for p in paths),
            'missing a final validation receipt or checkpoint')
    records = []
    for i,p in enumerate(paths):
        rec = json.loads((p/'validation_result.json').read_text())
        validate(dict(cfg,seed=i),rec,i)
        records.append(rec)
    return paths, records, sha(recipe)


@torch.no_grad()
def infer(net, x, index, bs):
    out = []
    for start in range(0,len(index),bs):
        batch = torch.from_numpy(np.ascontiguousarray(x[index[start:start+bs]],dtype='f4'))
        out.append(net(batch.to('cuda')).float().cpu().numpy())
    z = np.concatenate(out,axis=0).reshape(len(index),-1)
    require(np.isfinite(z).all(), 'nonfinite logits')
    return z


def run(d):
    require(d in K and torch.cuda.is_available(),'task')
    paths, records, code = load_validated(d)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    y, _ = inputs(d,'val')
    proof = json.loads(Path(f'{d}-splits.json').read_text())
    data = DATA/d
    require(sha(data/'val_labels.npy')==proof['hashes']['labels'] and not (data/'val_rows.npy').exists(),
            'labels, sidecar')
    x = np.load(data/'val_signals.npy',mmap_mode='r',allow_pickle=False)
    x = x.reshape(-1,*x.shape[-2:])
    require(len(y)==len(x)==VAL[d], 'validation shape')
    full = np.arange(len(y))
    selected = np.sort(np.random.default_rng(0).choice(len(y),20000,replace=False)) if d=='tusz' else full
    key = primary_metric(d)
    seeds, values = [], []
    for i,(path,rec) in enumerate(zip(paths,records,strict=True)):
        start = time.monotonic()
        cfg = rec['config']
        require(cfg.get('val_subsample',0)==(20000 if d=='tusz' else 0),'selection subset')
        model_file = path/'best.pt'
        state = torch.load(model_file, map_location='cpu', weights_only=False)
        require(state['config']==cfg and state['tag']==rec['best_val_tag']
                and state['best_val']==rec['best_val'], 'selection mismatch')
        net = build_model(cfg, tuple(x.shape[1:]))
        net.load_state_dict(state['model'],strict=True)
        net.cuda().eval()
        logits = infer(net,x,full,cfg['batch_size'])
        require(logits.shape[1] in ((1,2) if d=='tusz' else (K[d],)), 'output width')
        replay = compute_metrics(y[selected],logits[selected],K[d])[key]
        if abs(replay-rec['best_val']) >= REPLAY_MAX and d=='tusz':
            # Verify exact selection batch composition as well as full-array replay.
            isolated = infer(net,x,selected,cfg['batch_size'])
            require(np.allclose(isolated,logits[selected],rtol=.0005,atol=.0005),'full replay discrepancy')
            replay = compute_metrics(y[selected],isolated,K[d])[key]
        require(abs(replay-rec['best_val']) < REPLAY_MAX, 'replay disagreement')
        seeds.append(dict(seed=i, checkpoint=sha(model_file), record=sha(path/'validation_result.json'),
                          selection=rec['best_val_tag'], metric=key, n_select=len(selected),
                          original=rec['best_val'], replay=replay, seconds=time.monotonic()-start))
        if d=='tusz' and logits.shape[1]==2:
            logits = (logits[:,1:]-logits[:,:1])
        values.append(logits)
        del net, state
        print(d, 'seed', i, 'replayed', len(y), 'rows', flush=True)
    dest = Path(d+'-base.npz')
    with dest.open('xb') as f:
        np.savez(f, logits=np.stack(values), y=y)
    save(dest.with_suffix('.json'),dict(dataset=d, plan=PLAN, prediction=PREDICTION, seeds=seeds,
        sha256=sha(dest), code=sha(__file__), recipe=code, hardware=torch.cuda.get_device_name(),
        labels=proof['hashes']['labels'], splits=proof['sha256'], job=os.getenv('SLURM_JOB_ID')))


if __name__ == '__main__':
    run(sys.argv[1])
