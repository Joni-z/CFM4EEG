# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2026-12-16。

## 现状

**[L1](3-experiments.md#l1) 已完成，保留 Couplet 的 0.25 秒局部矩。** Torch 的 50 个 CPU 任务均已结束。只用了 IIIC、TUEV 的训练与验证划分，没有启动新网络训练。论文未改。

[D-089](4-decisions.md#d089) 要求机制和来源研究具体改变方法选择。这次从周期性放电中反复出现的跨频关系出发，检验了两个不同的预测。

1. **快波增强的片段是否落在特定慢波相位？** [原计划](../experiments/audits/cfc-centering-plan-20261216.md)先检验片段均值和慢波相位的配对。IIIC 固定频带相对打乱提高波形 AUROC 0.0098，但换成指定的一对模型滤波器后为 −0.0003。TUEV 三项对照方向不同。[D-090](4-decisions.md#d090) 暂缓把整窗均值引入旋转。
2. **快慢包络的起伏是否需要同时出现在同一导联？** [事后诊断](../experiments/audits/cfc-centering/analysis-report.md#does-amplitude-coupling-depend-on-timing-and-lead)保留现有 token，同时控制单条包络统计。偏侧组内区分放电和节律性 δ 活动时，同导联同时刻的 AAC 比错开时间高 0.00309，比换到对侧高 0.00247。广泛组两项区间均跨零。两组差异还没有直接检验。这些数字描述线性读出，尚无新模型的六分类结果。

<a id="next-research"></a>
## 下一步研究建议

**优先验证同导联的时间配对。** 当前候选方法保留片段内的相位旋转。对每个导联，先分别把慢、快包络的片段均值按整窗标准化，逐片段相乘，沿时间求平均后取绝对值，再做空间汇总。这个计算正好对应本轮检验的 AAC。它保留哪些变化发生在同一时刻、同一导联的信息。[F3](3-experiments.md#f3) 直接替换片段内的旋转参考，两者检验的问题不同。

1. **先做独立复核。** 在没有用于选取这条线索、能核验患者归属的样本上，预先固定滤波器、窗口、对照和主终点。重点比较 LPD 与 LRDA。对广泛组作同样比较，直接检验两组增量之差。同步、错时、镜像三项使用相同的 token、包络统计、维数和读出。另看共同瞬态是否能解释结果。若错时或镜像达到相近表现，收回对应的时间或导联解释。
2. **独立验证后再评估接入方式。** 若信号和冻结表示的增量复现，在空间汇总前比较原模型、同导联同时刻的包络乘积以及等维的错时、镜像对照。保持初始化、训练配方、样本顺序和选模规则相同。分别记录波形排序、空间误判和六分类 κ。单纯探针改善只支持表示结论。

### IIIC 决策诊断

[逐类分数检查](../experiments/audits/cfc-centering/analysis-report.md#k1-decision-scores)已完成。LRDA 与 GRDA 排序 AUROC 从 0.8709 到 0.8712，但 GRDA 压过真实 LRDA 的窗口多了 276 个，反方向少了 229 个。下一步可在同一读出下逐层检查波形和空间信息，分别定位排序损失和类别偏移。原网络训练硬件不同。若需检验复现，再考虑 Torch 同硬件、同初始化、seed 0 的配对训练。形态辅助头仍按 [D-087](4-decisions.md#d087) 的条件评估。这些步骤尚未启动。

## 已有证据

| 问题 | 当前证据 |
|---|---|
| 在哪里测得较强耦合 | [图谱](../experiments/audits/v6-atlas.md)中，周期性放电相对各自参照组的 δ→β MI 在 TUEV 为 3.117 倍、IIIC 为 1.682 倍。TUEV 波形等权后为 1.999 倍 |
| 能否判断嵌套比例 | TUEV q90 的持续嵌套规则检出 72/52,202 个标注–通道，只有 7 个不同波形。[睡眠对照](../experiments/audits/v6-sleep.md)的 30 s 规则在稀疏调制下只检出 17/600。实际生理占比无法确定 |
| 哪部分表示改善 | 论文展示的 TUEV 配对中，token PAC 平均截断 R² 从 0.097 升到 0.239，差值 +0.142。[波形等权](../experiments/audits/v6-readout-sensitivity.md)后为 +0.098。编码器层的探索性结果没有同样的优势 |
| 改善能否转为分类收益 | [配对分析](../experiments/audits/v6-bridge.md)中，所选运行的 κ 差为 +0.0143，按完整波形分块后区间跨零。GPED 和 PLED 的类内持续性斜率方向在完整审计中随种子变化 |
| 模型与消融 | Couplet 为 1.2M 参数，保留 0.25 s 局部相位旋转。TUEV 报 seed 2 的 κ 0.7134，ISRUC 报 seed 0 的 0.7680。两个形态算子未通过分级检验，均不在模型里 |

<a id="iiic-plan"></a>

## IIIC 波形与空间对照

**[K1 分析与复核](3-experiments.md#k1)完成，按 [D-087](4-decisions.md#d087) 保留现有结构。** 旋转让 token 更容易区分周期性放电和节律性 δ 活动，验证集波形 AUROC 平均提高 0.0603。同一份权重的旋转前后差为 +0.0585。原六分类器最终分数差为 −0.0158，主要误判去向是 Other/SZ，暂不做形态辅助头。原验证 κ 0.5388、0.5629 均复现。见[分阶段比较](../experiments/audits/iiic-shape/analysis-report.md)与[完整核验](../experiments/audits/iiic-shape/stats-appendix.md)。

**[训练样本重抽](../experiments/audits/iiic-shape/stats-appendix.md#refits)完成。** 2,000 组、20,000 个探针首次拟合全部收敛。旋转相对恒等对照的波形读出 AUROC 差值中位数为 +0.0610，95% 分块区间为 [+0.0363, +0.0907]。28 个计算任务及 72 个汇总数经独立复算。最后一组于北京时间 07:44 结束，统计复核于 07:49 完成。没有新增神经网络训练或测试集结果。

**偏侧两类的逐窗对照。** [同窗核查](../experiments/audits/iiic-shape/stats-appendix.md#paired)中，只有无旋转模型判对 785 窗，只有旋转模型判对 209 窗。前一组有 421 窗被判成 Other 或 SZ。[误判分解](3-experiments.md#k1-lateral)另列所有偏侧窗口上的净变化。

## 运行与数据

[L1 完整记录](../experiments/audits/cfc-centering/analysis-report.md#reproduction-and-checks)包含任务号、输入摘要、复核与复现方法。222 次线性探针拟合均已完成，合计分配 3,714 CPU 秒（含数据处理与复核）。v6 补充分析已结束。Torch 的图谱和独立复核、同块补充、睡眠与合成对照均在 CPU 上完成。TUEV 的逐类分析、分组、读出复核和整稿使用本地 CPU。没有新训练的神经网络。台账仍为 1,788 条，审计结果单列在 [experiments/audits](../experiments/audits/README.md)。

- Torch 沿用原有 Slurm 调度。图谱沿用四套已验证缓存，补算富集 CHB-MIT 与旧版 TUAB。原始数组和逐窗输出留在非公开目录。
- 145 只允许使用空闲的 GPU 4–7，不终止任何现有任务。项目已有数据与新增数据的峰值总量不得超过 200 GB。v6、K1 和 L1 均未在 145 写入数据或提交任务。

## 论文状态

[Couplet v8.3](../papers/icml2027/README.md) 正文 8 页，全文 38 页，共 22 张图、36 张表。按 [D-088](4-decisions.md#d088) 每项比较展示一个 seed，主表和附录共用[运行索引](../papers/icml2027/evidence/single-runs.csv)。首图右侧直接对比无旋转和旋转模型的读出。保留匿名格式、双轴模型和 [K1](3-experiments.md#k1) 的验证结果。L1 仅记录在研究文档中。

从第 2 页[图 1](../papers/icml2027/figures/v8_couplet.pdf)看一段真实的 TUEV 尖波。第 4 页[图 4](../papers/icml2027/figures/v8_bands.pdf)比较它和背景的局部矩，展示 12 个低频带各占多少权重。第 5 页[图 5](../papers/icml2027/figures/v8_encoding.pdf)展示实际 token 坐标，式 7 解释相位如何改变线性读出。第 6 页[图 6](../papers/icml2027/figures/v8_readout.pdf)比较特征、模型阶段和窗口分组。第 7 页[图 7](../papers/icml2027/figures/v7_overview.pdf)对照 IIIC 波形探针与原六分类器，第 16 页[混淆矩阵](../papers/icml2027/figures/v7_confusion.pdf)和[同窗判断](../papers/icml2027/figures/v7_decisions.pdf)解释误判去向。研究依据见 [D-086](4-decisions.md#d086)、[D-087](4-decisions.md#d087) 和 [J1–J4](3-experiments.md#j1)。

## 截止时间

| 事项 | 时间 |
|---|---|
| ICML 2027 摘要 | 2027-01-14 AOE |
| ICML 2027 全文 | 2027-01-22 AOE |

## 投稿准备

1. 由作者确认作者名单、单位、通讯邮箱、作者顺序、贡献及 AI 披露。当前 PDF 是匿名预印本，未向 arXiv 或会议投稿。
2. 投稿前再核对会议要求、作者账户和互审安排。建议 1 月 7 日前确定摘要，1 月 18 日前冻结全文。正式双盲稿使用会议投稿选项，另行构建署名预印本。
3. 现有研究问题已有可报告结果。S4 基础模型的机制分层探测保持可选。未恢复暂停的 I1 特征先验训练。
