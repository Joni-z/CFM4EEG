"""Read L14 logits on 145. Stream only argmax for validation and aggregate counts."""
from pathlib import Path
import numpy as np
import hashlib, sys, io, json
base=Path(sys.argv[2])
cross=base/'cross-20261230'
classes={'tuev':[5,2,1],'iiic':[0,2,3]}
out={}
meta={}
mode=sys.argv[1]
assert mode in ('best','terminal')
parts=[('',range(3,6)),('repeat',range(6,8))] if mode=='best' else [('terminal',range(3,8))]
for target,source in (('tuev','iiic'),('iiic','tuev')):
    root=cross/'iiic' if target=='iiic' else base/'data/processed/tuev'
    code=np.full(6,-1)
    code[classes[target]]=np.arange(3)
    labels=[]
    for split in ('train','val'):
        y=code[np.load(root/f'{split}_labels.npy').reshape(-1).astype(int)]
        idx=np.flatnonzero(y>=0)
        if target=='iiic' and split=='val':
            row=np.load(root/'val_rows.npy').reshape(-1)
            assert np.array_equal(row,np.arange(len(y)))
        labels.append(y[idx])
    full=np.concatenate(labels)
    assert len(full)=={'tuev':71164,'iiic':42751}[target]
    digest=lambda v:hashlib.sha256(np.asarray(v,dtype='<i8').tobytes()).hexdigest()
    m=meta[target]=dict(label_hash=digest(labels[1]),index_hash=digest(idx),n=len(full),
                        counts=np.bincount(full).tolist(),files={},matrix={})
    for part,seeds in parts:
        f=cross/part/f'logits-{source}-{target}.npz'
        with f.open('rb') as fd:
            m['files'][str(f.relative_to(cross))]=hashlib.file_digest(fd,'sha256').hexdigest()
        with np.load(f) as raw:
            assert set(raw.files)=={f'{a}{s}' for a in ('off','real','perm') for s in seeds}
            for key in raw.files:
                x=raw[key]
                assert x.shape==(len(full),3) and np.isfinite(x).all()
                pred=x.argmax(1)
                m['matrix'][key]=np.bincount(full*3+pred,minlength=9).reshape(3,3).tolist()
                out[f'{target}_{key}']=pred[len(labels[0]):].astype('u1')
buf=io.BytesIO()
np.savez_compressed(buf,meta=np.array(json.dumps(meta)),**out)
sys.stdout.buffer.write(buf.getvalue())
