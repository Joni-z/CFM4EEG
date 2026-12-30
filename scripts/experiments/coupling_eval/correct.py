from pathlib import Path
from report import fmt,ci


def sensitivity(t):
    q=t['posthoc_drop_shared']
    scores=[x['rho']['perm'] for x in t['calibration']]
    return (
        f"TUEV 六类的 ρ 从 {fmt(t['main']['perm']['class_order']['rho']['value'])} "
        f"变为剔除 {q['excluded']} 行后的 {fmt(q['perm']['rho'])}。"
        f"换第二份打乱为 {fmt(t['perm2_vs_model']['perm'])}，"
        f"十种校准分组为 {fmt(min(scores))} 到 {fmt(max(scores))}。"
        "类别排序对重复行和校准分组都不稳定。"
    )


def diagnostic(t):
    p=t['probe']['held']
    z=p['balanced_bits']
    return (
        f"在 TUEV 验证患者间交叉拟合，真、打乱、仅主干的类别平衡损失分别为 "
        f"{z['real']:.2f}、{z['perm']:.2f}、{z['off']:.2f} 比特，"
        f"真减打乱的 κ 差为 {ci(p['perm']['kappa'],4)}。"
    )


def limits():
    return "IIIC 的区间只对固定的两折读出按数据块重抽，不含分折、拟合或主干重训的变动，不能当成新患者上的收益。"
