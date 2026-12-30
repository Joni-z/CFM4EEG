"""Private Torch CPU replay of validation-best checkpoints for the L14 comparison."""
from pathlib import Path
import numpy as np
import torch
import json,sys,hashlib,os
from stats import conf,kappa

here=Path(__file__).resolve().parent
base=Path(os.environ['ARCHIVE']).resolve()/'CFM4EEG-couplet-wave-20261229'
src=base/'src-5c75d92a'
sys.path.insert(0,str(src))
from paclock_bench.models.build import build_model
from paclock_bench.models.couplet import permutation_indices

def sha(f):
    with f.open('rb') as fd:
        return hashlib.file_digest(fd,'sha256').hexdigest()
def same_state(a,b):
    return set(a)==set(b) and all(torch.equal(a[k],b[k]) if torch.is_tensor(a[k]) else a[k]==b[k] for k in a)

@torch.inference_mode()
def run(d):
    assert d in ('tuev','iiic')
    p=base.parent/'CFM4EEG-rebuild-20261021/data/processed'/d
    x=np.load(p/'val_signals.npy',mmap_mode='r')
    y=np.load(p/'val_labels.npy').reshape(-1).astype(int)
    raw=np.load(base/'branch-check-l9'/f'{d}.npz')
    assert np.array_equal(y,raw['y'])
    first=np.load(here/f'{d}-atlas.npz')['first']
    ux,inv=np.unique(first,return_inverse=True)
    batch=[torch.tensor(np.array(x[ux[i:i+96]]),dtype=torch.float32) for i in range(0,len(ux),96)]
    index=[permutation_indices(b) for b in batch]
    meta={}
    out={}
    for arm in ('off','real','perm'):
        for s in range(3,8):
            key=f'{arm}{s}'
            folder=base/'stable'/f'couplet-recipe-{d}-e3-{arm}'/f'seed{s}'
            hist=json.loads((folder/'validation_result.json').read_text())
            assert hist['config']['model']=='wave_patch_twoaxis' and not hist['test_evaluated']
            peak=hist['best_val_index']
            best=torch.load(folder/'best.pt',map_location='cpu',weights_only=False)
            assert best['config']['name']==folder.parent.name and best['config']['seed']==s
            reuse=peak==2 and same_state(best['model'],torch.load(folder/'terminal.pt',map_location='cpu',weights_only=False)['model'])
            if reuse:
                z=raw[key]
            else:
                net=build_model(best['config'],tuple(x.shape[1:]))
                net.load_state_dict(best['model'],strict=True)
                net.cpu().eval()
                z=np.concatenate([net(b,**({'couplet_index':u} if arm=='perm' else {})).float().numpy()
                                  for b,u in zip(batch,index)])[inv.ravel()]
            score=float(kappa(conf(y,z.argmax(1),6)))
            assert np.isfinite(z).all() and abs(score-hist['best_val'])<1e-8,(key,score,hist['best_val'])
            meta[key]=dict(sha256=sha(folder/'best.pt'),epoch=peak+1,terminal_reuse=bool(reuse),
                           validation_kappa=score,job=os.environ['SLURM_JOB_ID'])
            out[key]=z
            print(d,key,peak+1,'verified',score,flush=True)
    with (here/f'{d}-best.npz').open('xb') as f:
        np.savez(f,meta=np.array(json.dumps(meta)),**out)
if __name__=='__main__':
    run(sys.argv[1])
