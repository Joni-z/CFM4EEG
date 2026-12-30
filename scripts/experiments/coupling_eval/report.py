"""Render the short decision note. Keep all data-dependent values bound to the aggregate."""
from pathlib import Path
from math import ceil,log2
import json,sys
root=Path(__file__).resolve().parent

def fmt(v,n=3):
    return f'{v:+.{n}f}'.replace('-','−')
def pct(v):
    return fmt(100*v,2)
def ci(v,n=3):
    return fmt(v['value'],n)+' ['+', '.join(fmt(q,n) for q in v['ci'])+']'
def limit(v):
    return fmt(ceil(v*10000)/10000,4)
def band(ds):
    values=[a['mbit'] for a in ds['calibration']]
    return f'{fmt(min(values),0)} 到 {fmt(max(values),0)}'
def render(r):
    from correct import sensitivity, diagnostic, limits
    D=r['datasets']
    i,t=D['iiic'],D['tuev']
    a,b=i['main'],t['main']
    xi,xt=i['atlas']['perm'],t['atlas']['perm']
    ri,rt=a['off']['recall']['value'],b['off']['recall']['value']
    p=t['probe']
    q=p['mean_loss']
    h=t['posthoc_drop_shared']
    known=i['pairs']['pairs']['Other-LPD']
    rows=[]
    for d in (i,t):
        m=d['main']
        rows.append(' | '.join(['| IIIC' if d is i else '| TUEV',ci(d['atlas']['perm']['balanced'],0),
                    ci(m['perm']['kappa'],4),ci(m['off']['kappa'],4),
                    ci(m['perm']['class_order']['rho'],2)+' |']))
    tab='\n'.join(rows)
    probe=i['probe']['held']
    assert xi['balanced']['value']>xt['balanced']['value'] and b['perm']['kappa']['value']<0
    assert i['labels'][2]=='LPD' and t['labels'][2]=='PLED' and h['full_classes']
    assert p['held']['balanced_bits']['off']>log2(len(t['labels']))
    assert a['off']['oracle_kappa_gain']<.05 and b['off']['oracle_kappa_gain']<.05
    prospective=''
    if 'tusz' in D and 'isruc' in D:
        u,v=[D[d]['atlas']['perm'] for d in ('tusz','isruc')]
        prospective=f"\n\nTUSZ 为 {ci(u['balanced'],0)} 毫比特，ISRUC 为 {ci(v['balanced'],0)} 毫比特。两库的区间都跨零，本次没有成套模型可估计下游收益。"
    extra=''
    if 'cross' in r:
        peak,last=[r['cross'][name] for name in ('best','terminal')]
        assert not any(v['both_better'] for v in (peak,last))
        last_t=last['targets']['tuev']
        m=last_t['all_target']['all']['off']
        own=last_t['batches']['all']['within']['off']
        z=last_t['batches']['all']['cross']['off']
        z2=last['targets']['iiic']['batches']['all']['cross']['off']
        def shift(d,arm='perm'):
            comp=last['targets'][d]['batches']['all']
            return ' → '.join(fmt(comp[w][arm]['rho']['value'],2) for w in ('within','cross'))
        extra=f'''
## 换库后能预测得更好吗（事后）

L14 原方案用验证峰值，L9 用末轮。比较限定在同一批目标验证窗，只分背景、偏侧和全面放电。末轮对末轮，评测分与真减打乱召回的秩相关从库内到跨库，目标 TUEV 为 {shift('tuev')}，目标 IIIC 为 {shift('iiic')}。两库方向相反，峰值对峰值也没有一致改善。

末轮模型从 IIIC 到 TUEV，真减不加在目标训练加验证为 {fmt(m['delta_k'],3)} κ，只看验证为 {ci(z['delta_k'],3)}。验证上 PLED 召回 {pct(z['delta_r']['value'][1])}、GPED {pct(z['delta_r']['value'][2])} 个百分点。不加版 κ 只从库内 {own['kappa']['value']:.3f} 到跨库 {z['kappa']['value']:.3f}，不足以认定主干依赖本库线索。反向换库时，Other 召回 {pct(z2['delta_r']['value'][0])}、LPD {pct(z2['delta_r']['value'][1])} 个百分点。
'''
    return f"""# 耦合评测能预测模型涨分吗

**还不能普遍预测。** 验证集上，IIIC 的评测分和模型增益都比 TUEV 高。只有两个库，且 TUEV 的评测分连正负都不稳定。按类别看，IIIC 的 LPD 最符合预期，TUEV 没有通过事先的排序标准。

| 验证集 | 评测毫比特 | Δκ 真减打乱 | Δκ 真减不加 | 六类召回增幅的秩相关 |
|---|---:|---:|---:|---:|
{tab}

在单频带特征上加 PAC 和 AAC，按类等权计算真耦合比打乱减少的对数损失。下游用 L10 末轮 {len(i['models']['L10']['perm']['seeds'])} 个配对种子。秩相关比较评测分与真减打乱的召回差。计划要求两库的相关区间下限均为正，且高分三类在两种对照下都涨得更多。方括号为 95% 区间，毫比特用聚类 t 区间，其余按 TUEV 的 {t['groups']} 名患者或 IIIC 的 {i['groups']} 个数据块配对重抽。IIIC 缺逐窗患者号。TUEV 的六类排序仅有 8,513 次重抽包含全部类别，少于 5 人的类别及相关排序只供描述。

**IIIC 最值得看 LPD 与 Other。** LPD 评测 {fmt(xi['by_class'][2],0)} 毫比特，召回比不加高 {100*ri[2]:.2f} 个百分点。Other 高 {100*ri[0]:.2f} 个百分点。但评测分最低的 LRDA 也提高了 {100*ri[4]:.2f} 个百分点。六类置换的双侧参考概率为 0.242。去掉 LPD，秩相关降至 {ci(a['perm']['class_order']['without_known_top'],2)}。全部 {len(i['pairs']['pairs'])} 个类别对的相关为 {ci(i['pairs']['rho']['perm'],2)}，其中 Other 和 LPD 两类间的平均召回比打乱高 {100*known['perm']['value']:.2f} 个百分点。类别对共享样本。

## TUEV 的高分为什么没有兑现

**原先的高分和现在的评测范围不同。** [图谱第 2 节](../cfc-atlas-20261221/analysis-report.md)合并验证与测试，使用四种关系。这里只重算验证集。用 {len(t['calibration'])} 种校准分组，TUEV 为 {band(t)} 毫比特，IIIC 为 {band(i)}。改用第二份打乱，两库分别为 {fmt(t['atlas']['perm2']['balanced']['value'],0)} 和 {fmt(i['atlas']['perm2']['balanced']['value'],0)}。旧的 LPD 观察和 TUEV 无提升均已公开，本次是回顾性核对。

**少数患者影响分数。** GPED 仅 {t['groups_by_class'][1]} 人，PLED 仅 {t['groups_by_class'][2]} 人。{t['n']:,} 条标注只有 {t['waveforms']['unique']:,} 段不同波形。每段波形权重相等时，PLED 从 {fmt(xt['by_class'][2],0)} 升至 {fmt(t['waveforms']['equal_by_class'][2],0)} 毫比特。按原标注计，PLED 召回相对不加下降了 {abs(100*rt[2]):.2f} 个百分点。事后剔除在不同患者编号下重复出现的 {h['excluded']} 行，真减打乱的 Δκ 仍为 {fmt(h['perm']['delta_kappa'],4)}。{sensitivity(t)}把指标换成平衡准确率，原样本上真减打乱为 {pct(b['perm']['balanced_accuracy']['value'])} 个百分点。

**加上耦合后很少改判。** TUEV 主干在训练集和验证集上的 PLED 错误率分别为 {100*q['train']['by_class_error'][2]:.1f}% 和 {100*q['val']['by_class_error'][2]:.1f}%。加耦合仅改变 {100*b['off']['changed']:.2f}% 的预测，IIIC 为 {100*a['off']['changed']:.2f}%。这与训练剩余误差太少相容，也可能受类别分布或读出方式影响。固定主干后，在训练窗拟合的读出真减打乱为 {ci(p['seen']['perm']['kappa'],4)} κ。{diagnostic(t)}三者损失都高于均匀猜测的 {log2(len(t['labels'])):.2f} 比特，无法判断主干是否已编码相同信息。
{extra}
## 建议

优先在 IIIC 检验 LPD 与 Other。如果每窗只在真耦合和不加的两种预测中挑选，即使预先知道答案，平均 κ 增幅也最多为 IIIC {limit(a['off']['oracle_kappa_gain'])}、TUEV {limit(b['off']['oracle_kappa_gain'])}，都不到 0.05。这个界限不适用于新读出或新模型。

IIIC 上，按验证块交叉拟合的新读出比打乱高 {ci(probe['perm']['kappa'],3)} κ，提示这批验证块中主干分数之外仍有可用信息。{limits()}建议先用主干没见过的训练患者来学耦合分支，再检验整窗 PAC、AAC 在分类前调节频带权重能否超过这一读出。保留不加和打乱对照。{prospective}

[逐类数据和图](analysis-report.md) · [各配方、区间和限制](stats-appendix.md) · [换库对照](cross.md) · [复算说明](README.md)
"""
if __name__=='__main__':
    r=json.loads((root/'results.json').read_text())
    assert set(r['datasets'])=={'tuev','iiic','tusz','isruc'}
    assert r['ranking_pass'] is False and all(r['dataset_order_match'].values())
    report=render(r)
    if '--check' in sys.argv:
        assert (root/'analysis-output/report.md').read_text()==report
        print('report matches aggregate',len(report),'characters')
    else:
        with (root/'analysis-output/report.md').open('x') as f:
            f.write(report)
