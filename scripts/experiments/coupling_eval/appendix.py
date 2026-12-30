"""Data tables for the post hoc, selection-matched comparisons."""
from report import fmt,ci,pct,root
import numpy as np

def three(values):
    return ' / '.join(pct(v) for v in values)
def create(r):
    lines=['# 换库后，哪个类别更受益（事后）','',
           '原跨库结果已知后追加。列序固定为背景、偏侧放电、全面放电。TUEV 的 BCKG 和 IIIC 的 Other 定义并不完全相同。两组比较均用同一组目标验证行，按来源库选峰值，另做末轮对末轮。三类重归一化评分只作敏感性检查。','',
           '训练加验证列仅描述原有跨库评估，不能与库内模型的训练数据比较。匹配比较使用验证行。评测分使用目标库标签，跨库网络无需目标标签训练。目标为 IIIC 时跨库波形由原任务半精度存储，库内为原精度。','']
    for key,name in [('best','来源库验证峰值'),('terminal','固定末轮')]:
        obj=r['cross'][key]
        for d in ('iiic','tuev'):
            target=obj['targets'][d]
            mapping='、'.join(target['labels'])
            score='、'.join(fmt(x,1) for x in target['atlas']['value'])
            groups='、'.join(map(str,target['groups']))
            lines.extend([f"## {name}，目标 {d.upper()}",'',
                          f"{target['val_n']:,} 个验证窗。{mapping} 分别有 {groups} 个组。原评测为 {score} 毫比特。召回差单位是百分点。表中秩相关使用原评测。",'',
                          '|种子|真减对照|训练加验证的跨库 Δκ|库内 Δκ|跨库 Δκ|库内召回差|跨库召回差|库内 ρ|跨库 ρ|',
                          '|---|---|---:|---:|---:|---:|---:|---:|---:|'])
            for batch in ('first','repeat','all'):
                m=target['batches'][batch]
                for a,b in [('perm','打乱'),('off','不加')]:
                    w,z=m['within'][a],m['cross'][a]
                    lines.append('|'+ ' | '.join([f"{min(m['seeds'])}–{max(m['seeds'])}",b,
                         fmt(target['all_target'][batch][a]['delta_k'],4),fmt(w['delta_k']['value'],4),fmt(z['delta_k']['value'],4),
                         three(w['delta_r']['value']),three(z['delta_r']['value']),fmt(w['rho']['value'],2),fmt(z['rho']['value'],2)])+'|')
            m=target['batches']['all']
            for a,b in [('perm','打乱'),('off','不加')]:
                w,z,delta=m['within'][a],m['cross'][a],m['cross_minus_within'][a]
                lines.extend(['',f"与{b}比，五个种子的增益在换库后变化 {ci(delta['extra_k'],4)} κ。秩相关的变化为 {ci(delta['rho'],2)}，有效重抽 {delta['rho']['valid']} 次。将评测概率只在三类内重新归一化，ρ 从 {fmt(w['rho_conditional']['value'],2)} 变为 {fmt(z['rho_conditional']['value'],2)}。"])
            lines.extend(['',f"不加版 κ 从 {m['within']['off']['kappa']['value']:.4f} 到 {m['cross']['off']['kappa']['value']:.4f}。真耦合版从 {m['within']['real']['kappa']['value']:.4f} 到 {m['cross']['real']['kappa']['value']:.4f}。打乱版从 {m['within']['perm']['kappa']['value']:.4f} 到 {m['cross']['perm']['kappa']['value']:.4f}。",''])
    lines.extend(['三类只有很少的排列，跨库和库内模型来自不同训练集，区间条件于现有种子和校准。即使换库时不加版更弱，也不能区分数据规模、任务标签、记录条件、主干依赖库特异线索等原因。'])
    (root/'analysis-output/cross.md').write_text('\n'.join(lines)+'\n')
