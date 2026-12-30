"""Read only L7-L10/L12 validation and progress JSON. No per-row output."""
from pathlib import Path
import os, json, hashlib

root = Path(os.environ['ARCHIVE']).resolve()
B = root/'CFM4EEG-couplet-wave-20261229'
D = Path(os.environ['SPLIT'])
F = root/'CFM4EEG-split-20261230'
out = {}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(folder,stage,d,arm,s,mapped=False):
    name=folder.name
    folder=folder/f'seed{s}'
    v=folder/'validation_result.json'
    p=folder/'progress.json'
    a=json.loads(v.read_text())
    c=a['config']
    mk=c['model_kwargs']
    assert a['seed']==c['seed']==s and a['name']==c['name']==name
    assert not c['evaluate_test'] and not a['test_evaluated'] and c['dataset']==d
    assert mk['freq_mixer']=='none'
    if stage=='L12':
        assert mk['space_over_bands'] and mk['tokenizer_mode']=='split' and mk['split']['arm']==arm
    else:
        assert c['model']=='wave_patch_twoaxis' and mk.get('couplet','off')==arm
        assert c.get('couplet_separate',False)==(stage=='L10')
    terminal=stage in ('L9','L10')
    assert c['checkpoint_selection']==('terminal' if terminal else 'validation_best')
    k=a['val_curve']
    assert len(k)==a['epochs_run']==(3 if terminal else 20)
    assert k.index(max(k))==a['best_val_index']
    key=f'{stage}-{d}-{arm}-{s}'
    row=dict(seed=s,stage=stage,dataset=d,arm=arm,curve=k,validation_sha=sha(v))
    out[key]=row
    if mapped:
        return
    h=json.loads(p.read_text())
    assert h['config']==c and len(h['history'])==len(k)
    for z,vk in zip(h['history'],k):
        C=z['confusion']
        rows=[sum(r) for r in C]
        cols=[sum(r) for r in zip(*C)]
        assert rows==h['class_counts']['val'] and len(rows)==6
        n=sum(rows)
        chance=sum(i*j for i,j in zip(rows,cols))
        num=sum(C[j][j] for j in range(6))*n-chance
        assert abs(num/(n*n-chance)-vk)<1e-10
    idx=len(k)-1 if terminal else k.index(max(k))
    q=h['history'][idx]
    row.update(progress_sha=sha(p),epoch=idx+1,kappa=k[idx],confusion=q['confusion'],
               train_loss=q['train_loss'],val_loss=q['val_loss'],smoothing=c['label_smoothing'])

home = Path(__file__).resolve().parent
for a in ('real','wrong','unsplit'):
    for s in range(3 if a=='unsplit' else 5):
        name = f'couplet-split-tuev-{a}'
        read(D/('runs' if s<2 else 'runs-torch')/name,'L12','tuev',a,s,s>=2)
        if s>=2:
            key = f'L12-tuev-{a}-{s}'
            original = out[key]
            read(F/'runs'/name,'L12','tuev',a,s)
            assert out[key]['curve'] == original['curve']
            out[key]['mirror_sha'] = original['validation_sha']
for a in ('real','off','perm'):
    for s in range(3):
        read(Path(os.environ['WAVE_RUNS'])/f'couplet-wave-tuev-{a}','L7','tuev',a,s)
        read(B/'runs'/f'couplet-wave-iiic-{a}','L8','iiic',a,s)
    for d in ('tuev','iiic'):
        for s in range(3,8):
            read(B/'stable'/f'couplet-recipe-{d}-e3-{a}','L9',d,a,s)
        for s in range(8,13):
            read(B/'separate'/f'couplet-separate-{d}-{a}','L10',d,a,s)
assert len(out) == 91 and sum(len(v['curve']) for v in out.values()) == 800
with (home/'records.json').open('x') as f:
    json.dump(out,f,sort_keys=True,indent=1)
