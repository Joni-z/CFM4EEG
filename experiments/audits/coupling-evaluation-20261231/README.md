# 评测分能否预测下游增益

> **IIIC 修订**　本文保留原 43 块口径供复核。请引用[545 位患者的新旧区间和互不重叠的读出](patients.md)。六类 ρ 的新区间跨零，重新分半拟合的读出真减打乱为 +0.0273 κ。

[报告](report.md) · [原方案](plan.md) · [逐类数据和图](analysis-report.md) · [统计补充](stats-appendix.md) · [换库追加方案](cross-plan.md) · [换库结果](cross.md) · [汇总](results.json) · [代码](../../../scripts/experiments/coupling_eval/)

汇总只保留四库验证统计和 L14 的三类汇总。毫比特与比例分开，召回差在 JSON 中为比例，在逐类表中为百分点。先用未舍入值计算，再保留毫比特两位和比例四位。逐例择优的 κ 增量上界向上取整到万分位。报告直接用未舍入结果。公开文件没有逐窗分数，不能据此重做患者重抽样。

## 公开核验

在仓库根目录用 Python 3.12、NumPy 和 SciPy 运行。第一条用小例子穷举核对 κ 上界和重抽样。第二条核对汇总中的类别排序、配对差及跨库差。

```sh
python -B scripts/experiments/coupling_eval/check_stats.py
python -B scripts/experiments/coupling_eval/check_public.py
```

## 有原始资料时复算

在独立空目录运行下列脚本。需要已有训练、验证的特征、权重、日志和预测，PyTorch、Matplotlib 及中文字体。ARCHIVE 指向原有档案的共同父目录，含 CFM4EEG-{cfc-atlas-20261221（src-9）、v6-atlas-20261215、structure-20261219、rebuild-20261021、couplet-wave-20261229（src-dac981eb、src-5c75d92a、branch-check-l9、branch-check-l10）、split-20261230}。WAVE_RUNS 指向 L7 的 runs，SPLIT 指向 L12 的 split-20261230 镜像，CROSS_ROOT 指向有 cross-20261230 和 data/processed 的 L14 上级目录。路径只读。原分析在 Torch CPU 上完成，主作业 28654493，跨库峰值和末轮为 28655398、28656445。只在已有授权的环境处理私有输入。

```sh
set -eu
umask 077
export REPO="$PWD" ARCHIVE WAVE_RUNS SPLIT CROSS_ROOT
: "${ARCHIVE:?}" "${WAVE_RUNS:?}" "${SPLIT:?}" "${CROSS_ROOT:?}"
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 SLURM_JOB_ID="${SLURM_JOB_ID:-local}"
A="$REPO/experiments/audits/coupling-evaluation-20261231"
work=$(mktemp -d)
cp scripts/experiments/coupling_eval/*.py "$A/plan.md" "$A/cross-plan.md" "$work/"
cd "$work"
python records.py
for d in tuev iiic isruc tusz; do python prepare.py atlas "$d"; done
for d in tuev iiic; do python prepare.py infer "$d"; python best.py "$d"; done
python analyze.py
for mode in best terminal; do
  python transfer.py "$mode" "$CROSS_ROOT" >"cross-$mode.npz"
  python cross.py "$mode"
done
python combine.py aggregate-*.json paired-best-*.json paired-terminal-*.json
python verify.py
python bundle.py
python report.py
python report.py --check
python public.py results.json >rounded.json
diff -u "$A/results.json" rounded.json
```

records.py 汇总 91 个模型、800 轮验证记录。prepare.py 只显式构造训练和验证划分，用冻结图谱代码读列、拟合和校准。best.py 复核峰值选择，transfer.py 只取跨库验证行的类别和训练加验证的汇总。完整中间结果保留在私有目录。代码里的报告模板对应本次结果，重算差异先核对数据版本及数值环境。
