"""Torch only. Train/validation inputs, fixed atlas probes and frozen forward passes."""
from pathlib import Path
import sys, os, hashlib, json, gc
import numpy as np
import torch

ROOT = Path(os.environ['ARCHIVE']).resolve()
A = ROOT/'CFM4EEG-cfc-atlas-20261221'
B = ROOT/'CFM4EEG-couplet-wave-20261229'
P = ROOT/'CFM4EEG-rebuild-20261021/data/processed'
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(A/'src-9'), str(B/'src-dac981eb')]
import cfc_atlas_probe as ap
from paclock_bench.models.build import build_model

SPLITS = ('train','val')
MAIN = ('tuev','iiic')
DS = (*MAIN,'isruc','tusz')
def guard(event, args):
    if event == 'open' and isinstance(args[0], (str,bytes)):
        p = Path(os.fsdecode(args[0]))
        # Two-axis models import the historical Python module, never a three-axis run.
        if (ROOT/'miniconda3') in p.parents or ((B/'src-dac981eb') in p.parents and p.suffix in ('.py','.pyc')):
            return
        if ROOT in p.parents and any(t.lower().startswith(('test','triaxial','cross-20261230')) for t in p.parts):
            raise PermissionError('outside analysis scope')
sys.addaudithook(guard)

def read(p):
    return json.loads(p.read_text())

class Subset(ap.Cohort):
    """Avoid the stock constructor and its unrelated splits and external cohort."""
    def __init__(self,d):
        self.root, self.folder, self.dataset, self.device = ROOT,A/'data'/d,d,'cpu'
        self.names = {k:[v.split('|') for v in vs] for k,vs in ap.af.names().items()}
        self.names['spectrum'] = [['F',str(i)] for i in range(96)]
        self.cache, self.y, self.external = {},{},None
        recipe = read(self.folder/'probe/recipe.json')
        self.C, self.k = recipe['C'], recipe['k']
        self.hashes = {}
        def pin(p, expected=None):
            h = ap.vf.sha(p)
            if expected:
                assert h == expected, str(p)
            self.hashes[str(p.relative_to(ROOT))] = h
        pin(P/d/'manifest.json',ap.vf.COHORTS[d][1])
        for f,h in recipe['source'].items():
            pin(A/'src-9'/f,h)
        for s,n in zip(SPLITS,ap.vf.COHORTS[d][0]):
            metadata = self.folder/(s+'.json')
            pin(metadata,recipe['records'][s])
            m = read(metadata)
            labels = P/d/f'{s}_labels.npy'
            pin(labels)
            y = np.load(labels).reshape(-1).astype(int)
            assert m['safe'] and m['n']==len(y)==n and np.array_equal(np.unique(y),np.arange(self.k))
            self.y[s] = y
            for family in ('marginal','local_real','local_perm','local_perm2'):
                pin(self.path(s,family),m['files'][family]['sha256'])
            pin(self.path(s,'spectrum'))

def groups(d,y):
    path = ROOT/'CFM4EEG-structure-20261219/data'/d
    if d=='iiic':
        g = np.load(path/'val_groups.npz')['first']//368
    else:
        g = np.load(path/'val_patient.npy')
    g = np.unique(g,return_inverse=True)[1].reshape(-1)
    assert g.shape==y.shape
    out = dict(g=g,y=y)
    if d in MAIN:
        val = np.load(P/d/'val_signals.npy',mmap_mode='r')
        assert len(val)==len(y)
        seen = {}
        first = np.array([seen.setdefault(hashlib.sha256(np.ascontiguousarray(row)).digest(),i)
                          for i,row in enumerate(val)])
        if d=='iiic':
            assert np.array_equal(g, np.unique(first//368,return_inverse=True)[1].reshape(-1))
        else:
            assert np.array_equal(first,np.load(path/'val_groups.npz')['first'])
            out['mixed']=np.isin(first,np.unique(first[g!=g[first]]))
        out['first'] = first
    return out

def atlas(d):
    cohort = Subset(d)
    y = torch.as_tensor(cohort.y['train'],device='cpu')
    out = groups(d,cohort.y['val'])
    meta = dict(C=cohort.C,input_hashes=cohort.hashes,job=os.getenv('SLURM_JOB_ID'),iterations={})
    for arm in ('M','real','perm','perm2'):
        blocks = [] if arm=='M' else [ap.strength(t,arm) for t in ('PAC','AAC')]
        x = cohort.matrix(ap.M+blocks,'train')
        assert x.shape[1]==(516 if arm=='M' else 588)
        theta,n = ap.fit(x,y,cohort.k,cohort.C)
        meta['iterations'][arm]=n
        del x
        z = ap.logits(theta,cohort.matrix(ap.M+blocks,'val'))
        assert torch.isfinite(z).all()
        out[arm] = z.float().cpu().numpy()
        if d in MAIN and arm in ('real','perm'):
            for s in SPLITS:
                out[f'{s}_{arm}'] = cohort.matrix(blocks,s).float().cpu().numpy()
        print(d,arm,n,'iterations',flush=True)
    if d in MAIN:
        out['train_y']=cohort.y['train']
    out['meta']=np.array(json.dumps(meta))
    with (HERE/f'{d}-atlas.npz').open('xb') as f:
        np.savez(f,**out)

@torch.inference_mode()
def infer(d,seeds=range(8,13)):
    # Use recorded validation logits only after replaying the off model.
    path = B/'branch-check-l10'/d/f'{d}.npz'
    recorded = np.load(path)
    val = np.load(P/d/'val_signals.npy',mmap_mode='r')
    train = np.load(P/d/'train_signals.npy',mmap_mode='r')
    def unique(arr):
        lookup={}
        index=np.array([lookup.setdefault(hashlib.sha256(np.ascontiguousarray(row)).digest(),i)
                        for i,row in enumerate(arr)])
        return np.unique(index,return_inverse=True)
    ux,iv=unique(val)
    tx,it=unique(train)
    print(d,'unique val/train',len(ux),len(tx),flush=True)
    for s in seeds:
        assert s in range(8,13)
        if (HERE/f"{d}-train-{s}.npz").exists():
            continue
        folder = B/'separate'/f'couplet-separate-{d}-off'/f'seed{s}'
        model_file = folder/'terminal.pt'
        state = torch.load(model_file,map_location='cpu',weights_only=False)
        assert state['config']['seed']==s and state['config']['name']==folder.parent.name
        net = build_model(state['config'],tuple(val.shape[1:]))
        net.load_state_dict(state['model'],strict=True)
        net.cpu().eval()
        def forward(arr,rows):
            return np.concatenate([net(torch.tensor(np.array(arr[rows[i:i+96]]),dtype=torch.float32,
                        device='cpu')).float().cpu().numpy() for i in range(0,len(rows),96)])
        z = forward(val,ux)[iv.ravel()]
        diff = float(np.abs(z-recorded[f'off{s}']).max())
        assert np.array_equal(z.argmax(1),recorded[f'off{s}'].argmax(1)) and diff<1e-4
        tr = forward(train,tx)[it.ravel()]
        assert np.isfinite(tr).all()
        with (HERE/f'{d}-train-{s}.npz').open('xb') as f:
            np.savez(f,z=tr,max_val_error=diff,checkpoint=ap.vf.sha(model_file),job=os.getenv('SLURM_JOB_ID'))
        del net
        print(d,s,'frozen forward verified',len(tr),diff,flush=True)

if __name__=='__main__':
    mode,d=sys.argv[1:3]
    assert d in DS
    if mode=='atlas' and not (HERE/f'{d}-atlas.npz').exists():
        atlas(d)
    if mode=='infer':
        assert d in MAIN
        infer(d)
