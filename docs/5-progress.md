# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2026-12-22。

## 现状

**[跨频关系图谱](3-experiments.md#l3)完成。** 有用的是 PAC 和 AAC，用处最大的是偏侧周期放电，睡眠里 AAC 有约 1% 的增量，五个库里三个成立，Dreem 上为零。CBraMod 与 LaBraM 的冻结表示读不出耦合，补上后在四个库都有增益。TUEV 与 IIIC 之间可以互相带过去。按人诊断没有增量。[报告](../experiments/audits/cfc-atlas-20261221/analysis-report.md) · [决策](4-decisions.md#d094)

**在做：耦合怎么进方法。** [六种写法](../experiments/audits/coupling-method-20261222/designs.md)已定，部件已写好并通过测试，默认关闭。[决策](4-decisions.md#d095)

1. 两项不训练网络的[筛查](../experiments/audits/coupling-method-20261222/screens.md)完成。旋转和旧的直接加都没有把耦合送进网络。选定整窗、保留强度、PAC 加 AAC。[L4](3-experiments.md#l4)
2. HMC、Sleep-EDF、CAP、vEpiSet 已能用现有训练脚本训练，配置在 `configs/model/{hmc,sleepedf,cap,vepiset}-scratch.yaml`，默认不评估测试集。vEpiSet 的验证集只有 6 名患者、74 个放电窗口，选模型时会不稳。同一部件也已接到 CBraMod 与 LaBraM，只多 22,400 个参数，刚接上时与官方分类器输出逐位相同，配置在 `configs/host/`。GPU 冒烟测试通过，显存约 1.4 GB，12 次训练约 12–25 GPU 小时。
3. 第一批训练 20 次，60–120 GPU 小时，配置在 `configs/coupling/`，可与大模型的 12 次同时跑，都等用户同意。论文和 PPT 不动。

以下为 12 月 20 日之前的状态。


**[前三步已完成](3-experiments.md#l2)，第四步尚未启动。** 六库加四项结构量后的验证分数都提高，单带包络对照仍能解释相当一部分收益。优先检验发作检测中的时间间隔。Couplet、论文和 PPT 保持原样。

[结果和图](../experiments/audits/cfc-structure-20261219/analysis-report.md) · [完整对照](../experiments/audits/cfc-structure-20261219/stats-appendix.md) · [来源与选库](2-method-data.md#cohort-selection) · [决策记录](4-decisions.md#d092)

<a id="next-research"></a>
## 三步结果与下一步

### 1. 四个指标能认出什么

[12 月 20 日的证明和反例](../experiments/audits/pbhr-geometry-20261220/proof.md)说明四项在两条合成信号附近局部互不冗余。即使整张 PAC 分箱图、功率谱和片段包络均值固定，也能单独改变其中任一项。保持四项不变仍可改变 1 秒处的相似度。下游是否值得保留各间隔，要再与同维包络曲线比较。

[10,752 条合成校准](../experiments/audits/cfc-structure-20261219/calibration.md)支持把 P、B、H、R 作为连续描述量。旧 N 规则只检出 7/256 个对称双峰调制，不能据此估计真实嵌套比例。R 在连续增强中也会升高，解释为滞后相似性。同步 AAC 和 2∶1 相位锁定还会响应单尖峰或单源谐波。

<a id="structure-probes"></a>
### 2. 哪些结构在下游有增量

- **TUSZ。** 加 P、B、H、R 后验证 PR-AUC 从 0.1203 到 0.1428，相对同维细分功率高 0.0153，相对单带包络高 0.0040，后一项区间跨零。完整组相对删 R 组为 −0.0004。把七个间隔分别保留相对同窗乱序高 0.00335，患者区间 [0.00067, 0.00785]，测试差的区间跨零。
- **IIIC 和 TUEV。** 结构使验证 κ 分别提高 0.0260 和 0.0263。IIIC 的单带包络达到更高的验证分数。TUEV 患者区间跨零。IIIC 偏侧组同步 AAC 的验证增量在错时、镜像对照下仍存在，测试区间跨零。
- **[Siena 迁移](../experiments/audits/cfc-structure-20261219/cohort.md)。** 仅用 TUSZ 训练，14 名患者可核查记录上的 PR-AUC 从 0.0424 升到 0.0688。相对同维包络的差值区间跨零，AUROC 没有明确改善。

### 3. 如何选任务

训练集 δ→β MI 强度比偏离 1 的程度与同一对 MI 在验证集上的 AUROC 增量，六库秩相关为 −0.029。保留比值作描述。建议主查 TUSZ、Siena 的发作检测，保留 IIIC、TUEV 检验放电形态。ISRUC、TUAB 用于检验适用范围。CHB-MIT 去掉加密采样后仍有 MI 增量，但验证和测试各只有两名患者。HMS 与 IIIC 的独立性尚未确认。六库原测试集此前已使用，所有结果均作探索。

<a id="couplet-proposal"></a>
### 4. 结构怎样改变 Couplet

**待检验的是时间间隔的价值能否超过单带包络。** 先固定 0.5–2 秒的七个间隔和输入维数，比较复相位曲线、β 包络曲线及打乱间隔的版本。再分别加入原冻结 token，检查同样的差异是否保留。先看 TUSZ，再按事先固定的方向在独立患者上验证，避免重用已查看的测试集作选择。若包络曲线已足够，暂缓跨频注意力。以下结构只作为保留的候选。

若曲线有额外价值，保留 0.25 s 局部旋转，先只改第一层时间注意力。对导联 c 上的片段 p、q，在 softmax 前加 `λ · d_c(|p−q|)`。d 是该间隔的相似度减同窗乱序期望，2–8 片以外设零。λ 从零开始学习。原 [H3](3-experiments.md#h3) 把手工特征加回 token，本方案改变两个片段间的注意力分数。对照原模型、固定距离偏置、乱序间隔及仅包络偏置。若仅峰值有用，暂缓间隔偏置。

若独立复核只支持同导联同步 AAC，单独测试在联合注意力中按目标导联的同步程度调整分数，保留错时和镜像对照。两类改动分开验证。若仅 P、B 或 H 有增量，先复核相应混淆，再按有效结构另提方法。

**进入模型的条件。** 先在未用于选方案的患者上复核信号与冻结表示增量。预先固定主任务、最小有用增量和对照，按患者配对重采样。再用相同初始化、硬件、训练配方和选模规则做配对训练。以完整任务主指标判定，辅看空间误判、Other/SZ 去向和计算代价。只改善线性读出或与等维对照表现相近时，保留原模型。

## 已有方法证据

**[L1](3-experiments.md#l1) 已完成，保留 Couplet 的 0.25 秒局部矩。** Torch 的 50 个 CPU 任务均已结束。只用了 IIIC、TUEV 的训练与验证划分，没有启动新网络训练。论文未改。

1. **快波增强的片段是否落在特定慢波相位？** [原计划](../experiments/audits/cfc-centering-plan-20261216.md)先检验片段均值和慢波相位的配对。IIIC 固定频带相对打乱提高波形 AUROC 0.0098，但换成指定的一对模型滤波器后为 −0.0003。TUEV 三项对照方向不同。[D-090](4-decisions.md#d090) 暂缓把整窗均值引入旋转。
2. **快慢包络的起伏是否需要同时出现在同一导联？** [事后诊断](../experiments/audits/cfc-centering/analysis-report.md#does-amplitude-coupling-depend-on-timing-and-lead)保留现有 token，同时控制单条包络统计。偏侧组内区分放电和节律性 δ 活动时，同导联同时刻的 AAC 比错开时间高 0.00309，比换到对侧高 0.00247。广泛组两项区间均跨零。两组差异还没有直接检验。这些数字描述线性读出，尚无新模型的六分类结果。

L1 的 AAC 取同导联慢、快包络的片段均值序列，按整窗标准化，逐片段相乘后沿时间求平均再取绝对值。它与 [F3](3-experiments.md#f3) 直接替换旋转参考的实验不同。复核时分别看 LPD 与 LRDA、GPD 与 GRDA，再检验两组增量之差。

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

[L2 运行核验](../experiments/audits/cfc-structure-20261219/reproduction.md)已完成。六库 410 个分块、340 组拟合，24 项旧基准完全复现，3,972 项计分与差值通过独立复算。Torch 本轮作业均已结束。TUEV、TUSZ、ISRUC、TUAB 和 CHB-MIT 恢复验证与测试患者归属。IIIC 仍按块计算区间。

[L1 完整记录](../experiments/audits/cfc-centering/analysis-report.md#reproduction-and-checks)包含任务号、输入摘要、复核与复现方法。222 次线性探针拟合均已完成，合计分配 3,714 CPU 秒（含数据处理与复核）。v6 补充分析已结束。Torch 的图谱和独立复核、同块补充、睡眠与合成对照均在 CPU 上完成。TUEV 的逐类分析、分组、读出复核和整稿使用本地 CPU。没有新训练的神经网络。台账仍为 1,788 条，审计结果单列在 [experiments/audits](../experiments/audits/README.md)。

- Torch 沿用原有 Slurm 调度。图谱沿用四套已验证缓存，补算富集 CHB-MIT 与旧版 TUAB。原始数组和逐窗输出留在非公开目录。
- 145 只允许使用空闲的 GPU 4–7，不终止任何现有任务。项目已有数据与新增数据的峰值总量不得超过 200 GB。v6、K1、L1 和 L2 均未在 145 写入数据或提交任务。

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
