"""Build aggregate tables and diagnostic figures locally from results.json."""
import os, json
from pathlib import Path

here=Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR']=str(here/'.matplotlib')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

def val(q,n=3):
    return f'{q:+.{n}f}' if q is not None else '—'

def interval(x,n=3):
    return f"{val(x['value'],n)} [{', '.join(val(t,n) for t in x['ci'])}]" if x.get('ci') else val(x['value'],n)

def pct(x):
    return val(x*100,2) if x is not None else '—'

def figures(D,folder):
    folder.mkdir(exist_ok=True)
    for p in ['/System/Library/Fonts/Hiragino Sans GB.ttc','/System/Library/Fonts/STHeiti Medium.ttc',
              '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']:
        if Path(p).is_file():
            fm.fontManager.addfont(p)
            plt.rcParams['font.sans-serif']=[fm.FontProperties(fname=p).get_name(),'DejaVu Sans']
            break
    plt.rcParams.update({'axes.unicode_minus':False,'font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.edgecolor':'#72818e','text.color':'#172939',
                         'axes.labelcolor':'#172939','ytick.color':'#172939','xtick.color':'#172939'})
    for mode in ('rank','bounds'):
        fig,axes=plt.subplots(1,2,figsize=(10.4,4.0),layout='constrained')
        for ax,d in zip(axes,('iiic','tuev')):
            ds=D[d]
            x=np.array(ds['atlas']['perm']['by_class'])
            order=np.argsort(x)
            ix=np.arange(len(order))
            ax.set_axisbelow(True)
            ax.grid(visible=True,axis='x',color='#edf0f3')
            ax.axvline(0,color='#84909a',lw=1)
            ax.set_title(d.upper(),loc='left',weight='bold')
            if mode=='rank':
                ax.set_yticks(ix,[f"{ds['labels'][i]}    {x[i]:+.0f}" for i in order])
                ax.set_xlabel('召回变化（百分点）')
                for b,offset,color,title in [('perm',.13,'#136e82','真减打乱'),('off',-.13,'#c46225','真减不加')]:
                    q=ds['main'][b]['recall']
                    v=np.array(q['value'])[order]*100
                    a,bound=np.array(q['ci'])[:,order]*100
                    ax.hlines(ix+offset,a,bound,lw=1.6,color=color)
                    ax.scatter(v,ix+offset,color=color,s=28,label=title)
            else:
                ax.set_yticks(ix,[ds['labels'][i] for i in order])
                ax.set_xlabel('召回变化（百分点）')
                q=ds['main']['off']
                ax.barh(ix,np.array(q['fixed'])[order]*100,height=.52,color='#136e82',label='改对')
                ax.barh(ix,-np.array(q['hurt'])[order]*100,height=.52,color='#d98243',label='改错')
                ax.scatter(np.array(q['recall']['value'])[order]*100,ix,color='#202d38',s=22,label='净变化',zorder=5)
            ax.tick_params(axis='y',length=0)
            ax.legend(frameon=False,ncol=3,loc='lower center',bbox_to_anchor=(.5,-.31))
        fig.savefig(folder/f'{mode}.png',dpi=180,bbox_inches='tight')
        plt.close(fig)

def write(r):
    D=r['datasets']
    a=here/'analysis-output'
    a.mkdir(exist_ok=True)
    figures(D,a/'figures')
    if 'cross' in r:
        from appendix import create
        create(r)
    pvals=[D[k]['main']['perm']['class_order']['exact_descriptive_p'] for k in ('iiic','tuev')]
    table=['# 评测与模型增益逐类对照','',
           '图谱的真减打乱分数与模型的真减打乱、真减不加分别比较。正值表示真耦合较好。每库种子先配对再等权平均。','',
           '|库和类别|组数|标注数|评测毫比特|等波形毫比特|召回真减乱（百分点）|召回真减无（百分点）|最多改对（对无，百分点）|',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    methods=['# 统计补充','',
             '按事先方案，L10 是主比较。L7、L8 和 L12 各自按验证峰值，L9 与 L10 按末轮。保留各配方所有可配对种子，见下表。',
             'TUEV 有逐窗患者号。IIIC 只能按相同波形首次出现的行号整除 368 分块。区间条件于固定网络、探针、校准及种子，不包括重训方差。图谱毫比特用图谱的小样本聚类 t 区间。其他区间以 10000 次成组配对重抽样的百分位数计算。缺类时该统计量留空，不把缺类记成零。类别置换的双侧概率只作参照。两库主对照以 Holm 调整。类对共用类别和预测，不作独立样本检验。','',
             '同一行只允许在既有两种预测中选。召回上界是参考版错、真版对的比例。κ 的真实边际固定，在当前 κ 为 r 时，每行取“命中 − (1−r) × 预测类真实频率”较大的预测，更新 r 到目标残差为零。由此得到只对这两组预测成立的上界。','']
    for d in ('iiic','tuev'):
        ds=D[d]
        m=ds['main']
        x=ds['atlas']['perm']['by_class']
        for i in np.argsort(x)[::-1]:
            table.append(f"|{d.upper()} {ds['labels'][i]}|{ds['groups_by_class'][i]}|{int(ds['counts'][i])}|{val(x[i],1)}|{val(ds['waveforms']['equal_by_class'][i],1)}|{pct(m['perm']['recall']['value'][i])}|{pct(m['off']['recall']['value'][i])}|{pct(m['off']['fixed'][i])}|")
        methods.extend([f"## {d.upper()}","",
                        "|配方|真减对照|种子|平均 Δκ ± 种子标准差|六类 ρ|",
                        "|---|---|---|---:|---:|"])
        for stage,comp in ds['models'].items():
            for b,z in comp.items():
                methods.append(f"|{stage}|{b}|{','.join(map(str,z['seeds']))}|{z['mean_dk']:+.4f} ± {z['sd_dk']:.4f}|{val(z['rho'])}|")
        for b in ('perm','off'):
            row=m[b]
            q=row['class_order']
            methods.extend(['',f"真减 {b}，κ 差 {interval(row['kappa'],4)}，召回排序 ρ {interval(q['rho'])}（{q['rho']['valid']} 次有效），高低三类平均召回差 {interval(q['high_low'],4)}，去掉已知最高类后 ρ {interval(q['without_known_top'])}。类别对 ρ {interval(ds['pairs']['rho'][b])}。"])
        primary=m['perm']['class_order']
        holm=min(1.,max(2*min(pvals),primary['exact_descriptive_p']))
        if 'holm_descriptive_p' in primary:
            assert np.isclose(primary['holm_descriptive_p'],holm)
        methods.extend(['',f"主对照类别置换双侧参考概率 {primary['exact_descriptive_p']:.3f}，Holm 后 {holm:.3f}。",
                        '',f"换独立打乱后的类别分数排序与原分数 ρ 为 {ds['perm2_order']:.3f}，与模型真减打乱召回差的 ρ 为 {ds['perm2_vs_model']['perm']:.3f}。",
                        '',f"去重按同一完整波形的标注次数倒数加权，不重新拟合。按原始频率给各类加权只改变汇总，仍沿用平衡读出。两者均为诊断。",""])
    table.extend(['','![按评测分排序](figures/rank.png)','',
                  '两库中按评测分排列所有类别，可以直接检查高分类别是否有更大召回增幅。每一行左侧为毫比特，点是种子均值，线是成组区间。少于五组的类别仅作描述。','',
                  '![改判](figures/bounds.png)','',
                  '同一主干下，真耦合造成的新增正确与新增错误分别计算。正段长度给出了逐例择优时的召回增量上限。模型本身不能提前知道哪次改判正确。'])
    methods.extend(['','## 复用的图谱核验及本次边界','',
        '见[图谱方案](../cfc-atlas-20261221/plan.md)的 E0 合成校准、E8 树模型、E9 同人分半和 E10 替代估计，以及[独立复算](../cfc-atlas-20261221/replication.md)的旧四种关系对照。本次只补查 PAC 与 AAC 合用时换打乱种子和校准分半的稳定性。筛除跨患者编号重复波形是后加的 TUEV 诊断。主分析按患者编号成组，10 段重复波形跨编号，原定校准分半没有分开这些重复行。按编号重抽仍可能低估不确定性。未重新计算原报告中含测试集的量。', '',
        '模型和旧结果见[实验卡 L3–L14](../../../docs/3-experiments.md#l3)。L12 的拆对、拆错与不拆对应另一种输入操作，不能与 L10 合并。L14 的选择规则、域迁移和类别构成都改变模型增益，采用单列的事后对照。导联区域没有相应的模型干预，无法判断分区预测。',''])
    for d in ('iiic','tuev'):
        z=D[d]
        p=z['probe']
        a1=z['atlas']['perm']
        methods.extend([f"### {d.upper()} 的主干和评测分",'',
           f"末轮训练日志的主干训练、验证损失分别为 {z['training_log']['train_loss']:.3f}、{z['training_log']['val_loss']:.3f}，标签平滑理论下界 {p['smoothed_lower']:.3f}。固定主干按干净训练窗回放，平滑损失 {p['mean_loss']['train']['smooth_nll']:.3f}。按标注频率加权的评测为 {val(a1['natural'],1)} 毫比特。固定校准逐组删除，类别等权的分数范围为 {val(a1['balanced_jackknife'][0],1)} 至 {val(a1['balanced_jackknife'][1],1)} 毫比特。",'',
           '读出均为平衡逻辑回归，正则化参数固定为 0.01。第一种训练样本是主干已见过的训练窗，第二种在验证组之间互相拟合。两种用途受样本量、类别比例和训练分布的共同影响。以下 κ 的列序为只用主干分数、加真、加乱。',''])
        for mode,desc in [('seen','训练窗拟合'),('held','验证组交叉拟合')]:
            scores='、'.join(f"{p[mode]['kappa'][a0]:.4f}" for a0 in ('off','real','perm'))
            methods.append(f"- {desc}为 {scores}，真减打乱 {interval(p[mode]['perm']['kappa'],4)}。")
        methods.append('')
    from correct import sensitivity, diagnostic, limits
    methods.extend(['## 敏感性和外推限制', '', sensitivity(D['tuev']), '', diagnostic(D['tuev']), '', limits()])
    (a/'analysis-report.md').write_text('\n'.join(table)+'\n')
    (a/'stats-appendix.md').write_text('\n'.join(methods).rstrip()+'\n')
if __name__=='__main__':
    write(json.loads((here/'results.json').read_text()))
