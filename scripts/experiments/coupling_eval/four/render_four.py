"""Render the four-cohort report from verified aggregate JSON."""
import json
from pathlib import Path
from itertools import combinations
from contexts import table

ORDER = ('tuev','iiic','isruc','tusz')
CONTROLS = ['perm','off']


def point(row, width=1):
    return f"{row['value']:+.{width}f} [{row['ci'][0]:+.{width}f}, {row['ci'][1]:+.{width}f}]"


def signed(v, width=1):
    return f'{v:+.{width}f}'


def score_table(r):
    rows = []
    for d in ORDER:
        data = r['data'][d]
        t=data['draws'][0]
        scores=[point(t['vs_'+a]['mbit']) for a in CONTROLS]
        native=[point(t['vs_'+a]['native'],4) for a in CONTROLS]
        rows.append('|'+d.upper()+'|'+str(data['units'])+'|'+'|'.join(scores+native)+'|')
    return rows


def count(r):
    return f"{r['correct']}/{len(r['differences'])}"


def details(r,p):
    rows=['## 六对次序', '',
          '从评测高的库减去评测低的库。正值表示该对次序符合预言。按未舍入值判定。', '',
          '|库对|评测分差|下游真减打乱之差|下游真减不加之差|十次中同向次数，打乱 / 不加|',
          '|---|---:|---:|---:|---:|']
    for i,j in combinations(ORDER,2):
        x=p['data'][i]['x_mbit']['value'] - p['data'][j]['x_mbit']['value']
        diff=[r['ranked'][a]['first']['differences'][i+'-'+j] for a in CONTROLS]
        same=[str(r['ranked'][a]['same_in_ten'][i+'-'+j]) for a in CONTROLS]
        rows.append('|'+i.upper()+' 减 '+j.upper()+'|'+'|'.join(signed(v,3) for v in [x]+diff)+'|'+' / '.join(same)+'|')
    rows.extend(['','|对照|正式|不含 TUEV|三个种子各自|另九次分半各自|原暂排|旧验证排序|',
                 '|---|---:|---:|---|---|---:|---:|'])
    for a,b in zip(CONTROLS, ['打乱','不加']):
        rank=r['ranked'][a]
        per=['、'.join(str(z['correct']) for z in rank[k]) for k in ('by_seed','sensitivity')]
        rows.append('|'+b+'|'+'|'.join([count(rank['first']),count(rank['no_tuev']),*per,
                                    count(rank['provisional']),count(rank['prior'])])+'|')
    rows.extend(['','每个种子或每次分半的分母均为六对。不含 TUEV 的三对只作补充。按第一次分半引用，另外九次不参与选值。','',
                 '## 读出与分半', '',
                 '三列均为逐种子计分再平均，分别列出损失（比特）和原指标。最后一列为跨半相同波形种数、对应行数、其中全零行数。', '',
                 '|库|不加|真|打乱|不同分半数|真减打乱有效重抽|跨半重复|',
                 '|---|---:|---:|---:|---:|---:|---|'])
    for d in ORDER:
        a=r['data'][d]
        first=a['draws'][0]
        t=a['assignments'][0]
        values=[f"{first[b]['loss_mbit']/1000:.4f} / {first[b]['native']:.4f}" for b in ('off','real','perm')]
        valid=first['vs_perm']['mbit']['valid']
        rows.append(f"|{d.upper()}|"+'|'.join(values)+f"|{a['unique']}|{valid:,}/10,000|{t['shared_waveforms']} / {t['shared_rows']} / {t['shared_zero']}|")
    rows.extend(['','TUEV 全面放电只有 2 人、偏侧放电只有 4 人，区间只作描述。IIIC 采用核实的 545 人。ISRUC 只有 10 人，十次分半中只有两种不同的患者划分。保留全部验证窗，所以即使患者不重叠，两半仍可能有完全相同的波形。', '',
                 '## 哪些类别影响了第一次分半（事后）','',
                 '用第一次留下的预测把总分拆回各类。每类贡献等于该类的平均损失减少量除以类别数。以下均为真比打乱，单位毫比特。分解只解释第一次的数值，不能说明为什么模型产生这些差异。','',
                 '- **TUEV** 的全面周期放电（GPED）贡献 +486.5，其他五类合计 −258.3。GPED 只有两人，一人占该类 95.9% 的窗。概率改善没有带来该类召回率提高。三个种子的库级差值分别为 −277.3、+56.7、+905.2。十次分半中只有两次全库为正。','- **IIIC** 的发作贡献 +11.3，LRDA 贡献 −12.1。另四类合计为正。真耦合的损失比打乱略低，比不加略高。','- **ISRUC** 的 REM 和清醒期分别贡献 −28.9、−13.0。**TUSZ** 的发作窗贡献 −12.9，背景窗贡献 +3.9。在两库中，真耦合的损失都高于打乱，ISRUC 多出的损失更大。十次分半中这对库的次序始终与正式预言相反。','',
                 '## TUSZ 的分辨能力','',
                 '53 人有背景窗，37 人有发作窗。共 153,259 个背景窗和 3,136 个发作窗，分别相当于 9.9 和 14.9 位等权患者。表中距离为配对点估计到区间两端的距离。逐一剔除患者只重算指标，未重拟合。', '',
                 '|指标|对照|到下界|到上界|去一人后的范围|有效重抽|','|---|---|---:|---:|---:|---:|'])
    for a,b in zip(CONTROLS,['打乱','不加']):
        for key, name, k in [('mbit','毫比特',1),('native','PR-AUC',4)]:
            item=r['data']['tusz']['draws'][0]['vs_'+a][key]
            lo,hi=item['distances']
            v,u=item['leave_one_out']['limits']
            rows.append(f"|{name}|{b}|{lo:.{k}f}|{hi:.{k}f}|{v:+.{k}f} 到 {u:+.{k}f}|{item['valid']}/{item['draws']}|")
    rows.extend(['','## 原指标门槛',''])
    for d in ORDER:
        t=r['data'][d]['draws'][0]
        msg='两项均达到 +0.05' if t['clears_both'] else '未同时达到 +0.05'
        if not t['clears_both']:
            names=[b for a,b in zip(CONTROLS,['打乱','不加']) if t['vs_'+a]['native']['ci'][1]<.05]
            msg+= '。相对'+'、'.join(names)+'的区间上界低于 +0.05' if names else '。区间未排除达到门槛的改善'
        rows.append(f'- {d.upper()} {msg}。')
    rows.extend(['','TUSZ 相对打乱和不加的 PR-AUC 差值区间上界分别为 +0.0492 和 +0.0471，都很接近 +0.05。区间只反映当前读出下抽到哪些患者的影响，不宜据此排除其他拟合或重训达到门槛。'])
    if r.get('strict') is not None:
        rows.extend(['','## 补充比较','',
                     '另在训练患者上采用严格折外读出。主干未见整个外折，读出在外折内部再分组留出。直接用保存的严格折外分数，正比例系数已折入权重，不重新校准。损失对分数尺度敏感。两者沿用训练评测的分组在外折内配对重抽 10,000 次。只比较这两个库，不与验证分半口径混排。','',
                     '|库|训练患者|真减打乱，毫比特|真减不加，毫比特|','|---|---:|---:|---:|'])
        for d in ORDER[:2]:
            item=r['strict'][d]
            rows.append(f"|{d.upper()}|{item['units']}|{point(item['vs_perm'])}|{point(item['vs_off'])}|")
        rows+=['','评测分预言 TUEV 高于 IIIC。'+'，'.join('真减'+b+'排对' if r['strict']['comparison'][a]['correct'] else '真减'+b+'未排对' for a,b in zip(CONTROLS,['打乱','不加']))+'。']
    rows.extend(['','[TUEV](tuev-training.md) 和 [IIIC](iiic-training.md) 在第二阶段的净纠错排序均未三层全过。IIIC 患者层的 ρ 为 +0.070，达到方案要求。类别和类对的方向均不支持，真减打乱的 κ 差仅 +0.0015。这里的损失差使用同一批预测，衡量真类概率变化。'])
    return rows


def render(r,p):
    assert r['order']==list(ORDER)==p['order']
    verdict={'match':'六对全部排对','miss':'未排对四库','tie':'存在平手，未分出完整次序'}
    first=r['ranked']['perm']['first']
    off=r['ranked']['off']['first']
    low='至少一个库达到两项 +0.05，低收益预言不符' if any(v['clears'] for v in r['low'].values()) else 'TUSZ 和 ISRUC 的原指标都没有相对两个对照同时提高 0.05，符合低收益预言'
    out=['# 评测分能否排对四个库的耦合收益','',
         f"**{verdict[first['status']]}。** 真减打乱排对 {count(first)}，真减不加排对 {count(off)}。两者都把 ISRUC 和 TUSZ 排反了。不含 TUEV 时均为 2/3。换另外九种分半，主指标只对 1–3 对。原暂排在第一次恰好六对全对，正式判据仍用事先提交的训练折外次序。",'',
         f"{low}。其余两库也都未同时达到两项 +0.05。",'',
         '[预先提交的方案](plan-3.md) · [训练患者折外预言](prediction-3.md) · [汇总](four-cohort.json) · [复算](../../../scripts/experiments/coupling_eval/four/README.md)','',
         '正式预言为 TUEV > IIIC > ISRUC > TUSZ。下表按此次序列出第一次患者分半的配对差与 95% 区间。正数表示真耦合更好。原指标在 TUSZ 为梯形 PR-AUC，其他库为 κ。','',
         '|验证库|患者|真减打乱，毫比特|真减不加，毫比特|真减打乱，原指标|真减不加，原指标|',
         '|---|---:|---:|---:|---:|---:|', *score_table(r), '', *details(r,p), '', *table(r['posthoc'],p),
         '## 复核范围','',
         '主干取两轴不拆版 seed 0、1、2 各自首个验证最高点。TUSZ 在固定 20,000 窗上核对选轮，全部 156,395 个验证窗进入读出。12 次回放与原选轮指标逐一相同。三种读出按相同患者分半交叉拟合，均用按类平衡的 L2 逻辑回归，C = 0.01。按类等权对数损失在同一批窗口上比较。打乱用于控制新增列数，不加也重新拟合读出。','',
         '主干选轮和读出拟合用过验证标签。固定分半、拟合和三个种子，按患者配对重抽 10,000 次，PR-AUC 取前 2,000 次。缺类不补零。区间不涵盖换分半、重新拟合、重新选轮或重训。四个库只核对预言，不作显著性检验，不能据此声称在独立患者上的收益。']
    return '\n'.join(out)+'\n'


if __name__ == '__main__':
    with Path('four-cohort.md').open('x') as f:
        f.write(render(json.loads(Path('four-cohort.json').read_text()),json.loads(Path('prediction-3.json').read_text())))
