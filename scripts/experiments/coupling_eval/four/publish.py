"""Build the aggregate handoff and verify the IIIC ranking against the original receiver."""
import argparse
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from scipy.stats import spearmanr

from patients import require, save
from aggregate import build
from contexts import context
from render_four import render as render_four

sys.path.insert(0,str(Path(__file__).parent/'strict_check'))
from endpoint import render as render_training
from ranking import decide


def training(root, dest, prediction):
    path=root/'iiic-ranks.json'
    r=json.loads(path.read_text())
    original=(root/'iiic-ranks.md').read_text()
    require(original==render_training(r), 'rank report mismatch')
    require(r['dataset']=='iiic' and r['n']==73637 and r['units']==r['components']==862 and
            r['matches_source_report'] and not r['all_supported'] and not r['practical_gate'], 'IIIC provenance')
    require(r['n_draws']==10000 and min(r['class_groups'])>=5,'sparse groups')
    np.testing.assert_allclose(r['class']['x_mbit'],prediction['data']['iiic']['by_class_mbit'],atol=1e-9)
    for k in ('class','pair','unit'):
        x=r[k]
        require(decide(x['perm'],x['off'],False,False,10000)==x['decision'], 'decision drift')
        require(x['decision']==('supported' if k=='unit' else 'nonpositive'), 'unexpected direction')
        for a in ('perm','off'):
            if k!='unit':
                v=spearmanr(x['x_mbit'],x[a]['y']).statistic
                require(abs(v-x[a]['rho']['value'])<1e-10, 'rank mismatch')
            require(x[a]['chance']['n']==(10000 if k=='unit' else 720), 'wrong null')
    for a in ('perm','off'):
        v=np.subtract(r['kappa']['real'],r['kappa'][a])
        np.testing.assert_allclose(v, r['delta_kappa'][a]['per_seed'],atol=1e-10)
    text=original.replace('三层排序未全部通过。','''2026-12-31 · 规则 [plan-2.md](plan-2.md) 和[患者修订](plan-2-patients.md) · 汇总 [iiic-training.json](iiic-training.json)。下游分数来自 [couplet-heldout](../couplet-heldout-20261231/plan.md) 的严格折外。

**三层排序未全部通过。** 只有患者层达到预设条件。真减打乱 ρ 为 +0.070，高于随机参照 95% 分位 +0.050，区间下限为 +0.002。真减不加 ρ 为 +0.060，点值为正。类别与类对的方向均不支持。患者层的弱相关没有转化为达到门槛的整体 κ 改善。''').replace('862 个原始单位','862 位患者').replace('平均 κ 为','平均 κ 差为').replace('原单位重抽','患者重抽')
    shutil.copyfile(path,dest/'iiic-training.json')
    (dest/'iiic-training.md').write_text(text)
    return r


def main(root, audits, receipts, dest):
    p=json.loads((root/'prediction-3.json').read_text())
    r=build(root)
    r['posthoc']=context(audits,receipts,r['strict'])
    dest.mkdir(parents=True,exist_ok=False)
    i=training(root,dest,p)
    for a in ('perm','off'):
        s=json.loads((receipts/'iiic-source.json').read_text())['strict']['pairs']['real-'+a]
        np.testing.assert_allclose(s['by_seed'],i['delta_kappa'][a]['per_seed'],atol=1e-10)
        np.testing.assert_allclose(s['ci'],i['delta_kappa'][a]['ci'],atol=1e-10)
    save(dest/'four-cohort.json',r)
    (dest/'four-cohort.md').write_text(render_four(r,p))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ['root','audits','receipts','dest']:
        parser.add_argument(arg,type=Path)
    main(**vars(parser.parse_args()))
