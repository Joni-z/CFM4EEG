---
type: results-report
date: 2026-12-15
experiment_line: Couplet
round: 6
purpose: round-review
status: active
source_artifacts:
  - ../../experiments/audits/v6-bridge.json
  - ../../experiments/audits/v6-atlas.json
  - ../../experiments/audits/v6-sleep.json
  - ../../experiments/audits/v6-cluster.json
linked_experiments: [J1, J2, J3, J4]
linked_results:
  - ../../experiments/audits/v6-support.json
  - ../../experiments/audits/v6-atlas-coblock.json
  - ../../experiments/audits/v6-readout-sensitivity.json
---

# Couplet 第六轮研究报告

## 1. 本轮判断

保留 0.25 s 局部相位旋转。现有证据最支持它改善 token 里的 PAC 读出。周期性放电中有更强的耦合，模型从旋转得到的召回变化却没有随持续性稳定增加。以每个波形相同总权重计算，两个读出增量仍为正，两个分类差区间都跨零。

## 2. 问题

不同数据集是否都有额外的耦合信息？单一波形也能产生的相位结构是否值得保留？当分类器使用显式相位之后，持续性更高的周期性放电是否更容易识别？

## 3. 方案与执行

[固定方案和实验卡片](../../docs/3-experiments.md#j1)记录四条分析的分母、运行标识和筛选条件。沿用原有模型和测试集，保留已知结果的事后性质。Torch 运行 123 个 CPU 作业单元，含 118 个图谱单元、一个波形分块补充、四个睡眠相关单元，全部正常结束。按实际运行时间和分配核数统计，合计 2.195 个 CPU 核时。余下分析在本地 CPU 完成。145 仅查容量，没有上传、分配 GPU 或停止任何作业。

## 4. 从信号到表示

- [六任务分析](../../experiments/audits/v6-atlas.md)中，TUEV 和 IIIC 的周期性放电 δ→β MI 中位数分别是各自参照组的 3.117 和 1.682 倍。加入整窗 PAC 的测试 κ 增量为 +0.0680 和 +0.0514。相比之下，TUEV 验证效果为 −0.0088。
- [TUEV 探针](../../experiments/audits/feature-profile-tuev-20261213.md)测量的是固定 token 里线性可读的 PAC。两组训练对照的截断平均 ΔR² 为 +0.156、+0.142。对每个波形给相同总权重后为 +0.114、+0.098。探索性的编码器峰值对照未保留这一优势。
- [同窗配对](../../experiments/audits/v6-bridge.md)中，过门限的 GPED 标注上两组旋转模型都降低探针误差，但召回率差为 +22.28 和 −11.10 个百分点。按类控制五个频带能量和慢波周期后，四个主斜率区间均跨零。

## 5. 检测和分组

[短窗规则](../../experiments/audits/v6-support.md)在 TUEV 的 52,202 个高耦合标注–通道单元里检出 72 个持续嵌套候选，涉及七个不同波形。[睡眠检验](../../experiments/audits/v6-sleep.md)中，30 s 规则在八次调制的合成评估里检出 598/600，在两次调制时检出 17/600。ISRUC 的睡眠期与清醒期差异未确定。[无监督三组](../../experiments/audits/v6-cluster.md)把 89.1% 的未归类病理单元归到持续性、重复性均较高的两组。该比例使用去重权重。

## 6. 重复波形的影响

[审计](../../experiments/audits/v6-support.md)确认 29,421 个 TUEV 标注只有 3,243 种不同波形。按波形等权，放电与背景的 MI 比从 3.117 降到 1.999。[两组模型的 κ 差](../../experiments/audits/v6-readout-sensitivity.md)改为 +0.0405、+0.0209。保留冲突标签且将相同信号放入同一重采样区块后，分类收益的不确定性比原估计大。

## 7. 图表

[图 1](../icml2027/figures/v6_atlas.pdf)回答哪些任务的线性探针得到增量。[图 7](../icml2027/figures/v6_bridge.pdf)在相同窗口上并列信号、读出、召回和调整斜率。[图 16](../icml2027/figures/v6_profiles.pdf)展示无标签分组。[图 17](../icml2027/figures/v6_sleep.pdf)把合成检出率与真实睡眠候选率分开。

## 8. 证据边界

没有共同的逐行患者索引。分块估计无法覆盖跨患者或跨训练的方差。富集 CHB-MIT 的结果只对应两位测试受试者。TUAB 使用旧版划分。检测候选数不能估计生理嵌套的总体比例。无监督分组对载波缺失、特征和门限敏感。

## 9. 设计含义

保留可供模型使用的局部相位参照，供时间注意力跨片段比较。无需根据来源或持续性强制筛选窗口。当前实验支持给出设计选择和对应消融。固定某些频段对是否更好、预训练后能否迁移仍需独立证据。两个形态算子继续作为诊断留在模型之外。

## 10. 交付和后续

见[交付记录](PAPER_WRITING_REPORT.md)和[统计说明](stats-appendix.md)。本轮不再新增训练或为获得显著性改变筛选标准。下一步是确认作者信息、核对披露和准备正式提交材料。若后续要检验分类增益的可重复性，优先考虑有逐行患者标识、能按受试者汇总的独立评估。
