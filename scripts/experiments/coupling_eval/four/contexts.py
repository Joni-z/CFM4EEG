"""Post hoc descriptive comparisons, independent of the registered ranking."""
from pathlib import Path
import json
from statistics import mean

from patients import require, sha


def contrast(result):
    diff=result['mean']['real']['kappa']-result['mean']['off']['kappa']
    require(abs(result['pairs']['real-off']['mean']-diff)<1e-10, 'heldout gain')
    require(abs(mean(result['pairs']['real-off']['by_seed'])-diff)<1e-10, 'seed weighting')
    return diff


def context(audits, receipts, strict):
    audits, receipts = Path(audits), Path(receipts)
    hashes={}
    def load(folder,filename):
        p=audits/f'couplet-{folder}-20261231'/filename
        hashes[str(p.relative_to(audits))]=sha(p)
        return json.loads(p.read_text())
    frozen=load('frozen','results.json')['cells']
    adjusted=load('frozen','results-2.json')['cells']
    windows=load('window','results.json')
    check=load('window','second-implementation.json')
    rows={d:{} for d in ['tuev','iiic','isruc','tusz']}
    for d,other in [('tuev','iiic'),('iiic','tuev')]:
        local=check['own_cohort'][d]
        within=mean(local['kappa']['real'])-mean(local['kappa']['off'])
        require(abs(within-local['real_minus_off'])<1e-10,'own gain')
        require(abs(within-(windows['own_validation'][d]['real']-windows['own_validation'][d]['off']))<.00011,
                'published within')
        direction=other+'->'+d
        across=check['directions'][direction]['window_kappa']
        cross=mean(across['real'])-mean(across['off'])
        require(abs(cross-windows[direction]['pairs']['real-off']['mean'])<.00006, 'published transfer')
        rows[d].update(window_validation=within,window_incoming=cross)
        for enc in ('cbramod','labram'):
            key=d+'|'+enc
            v=frozen[key]
            direct=v['mean']['real']['kappa']-v['mean']['E']['kappa']
            require(abs(v['pairs']['real-E']['mean']-direct)<1e-10, 'encoder baseline')
            m=adjusted[key]['M']
            residual=m['kappa']['M+real']-m['kappa']['M']
            require(abs(m['pairs']['M+real-M']['mean']-residual)<1e-10, 'encoder with M')
            rows[d][enc]=direct
            rows[d][enc+'_M']=residual
        own=receipts/f'{d}-source.json'
        require(sha(own)==strict[d]['source'], 'different heldout inputs')
        hashes[own.name]=sha(own)
        rows[d]['heldout_validation']=contrast(json.loads(own.read_text())['oof'])
        transfer=receipts/f'{d}-cross.json'
        if transfer.is_file():
            hashes[transfer.name]=sha(transfer)
            rows[other]['heldout_incoming']=contrast(json.loads(transfer.read_text())['oof'])
        public=audits/'couplet-heldout-20261231'/f'results-{d}.json'
        if public.is_file():
            source=load('heldout',public.name)
            require(source['protocol']['source']==d and source['protocol']['target']==other,'orientation')
            for field,target,mode in [('validation',d,'heldout_validation'),('transfer',other,'heldout_incoming')]:
                value=contrast(source[field])
                require(abs(rows[target].get(mode,value)-value)<1e-10, 'heldout receipt')
                rows[target][mode]=value
    return dict(posthoc=True, cross_by='target', metric='cohen_kappa', rows=rows, sha256=hashes)


def table(result, prediction):
    rows=result['rows']
    def show(d,key):
        return f"{rows[d][key]:+.4f}" if key in rows[d] else ''
    lines=['## 评测分和三种下游表现（事后描述，不参与判定）','',
           '按计分库排。评测分用毫比特，右侧各列为真减不加的 Δκ。库内用六类验证，换库用另一库训练、在本行库的三类上计分。库内和换库各列出联合训练与折外学层。冻结列按 CBraMod、LaBraM 分开，分别看只用编码器和已加单频带统计量 M 两个起点。空白表示没有同口径结果。','',
           '|计分库|评测分|库内联合|库内折外|换库联合|换库折外|CBraMod|LaBraM|CBraMod + M|LaBraM + M|',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for d in prediction['order']:
        x=prediction['data'][d]['x_mbit']['value']
        names=['window_validation','heldout_validation','window_incoming','heldout_incoming',
               'cbramod','labram','cbramod_M','labram_M']
        lines.append(f"|{d.upper()}|{x:+.1f}|"+'|'.join(show(d,k) for k in names)+'|')
    lines+=['','有配对数据的两库中，TUEV 评测分更高，两种冻结编码器上增加耦合的涨幅也都更大。先加 M 后，两库的涨幅都缩小。换成新底子，库内涨幅均不到 0.01，联合训练换库时在 TUEV 上反而下降。这两库的数据说明，观察到的涨幅随编码器和已有输入而变。它们不足以量化编码器缺少的耦合信息，也不能用来预测最终涨幅。','',
            '来源为[联合训练](../couplet-window-20261231/results.json)及[精确均值](../couplet-window-20261231/second-implementation.json)、[折外学层](../couplet-heldout-20261231/plan.md)的验证与迁移汇总、[冻结编码器](../couplet-frozen-20261231/results.json)与[再加 M 的对照](../couplet-frozen-20261231/results-2.json)。冻结读出用训练和验证患者的五折结果。各列计分行和拟合方式不同。','']
    return lines
