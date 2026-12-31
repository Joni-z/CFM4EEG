# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2026-12-31。

## 现状

**两条线同时在推（12-31 用户定，[D-097](4-decisions.md#d097)）。** 评测线：查评测分能不能预测下游的涨幅。下游线：新底子在 TUEV 测试集上已高于最强基线（平均 0.715 对 0.685），换数据集也很强，IIIC → TUEV 三类 κ 0.794。耦合这边，主判定没过：把整段耦合加到这个底子的分类分数上，同库和 IIIC → TUEV 都不涨（[L20](3-experiments.md#l20)）。旧底子上换库的大涨幅（[L14](3-experiments.md#l14)）没有在新底子上重现。

**12-31 早上的结论。** TUEV 库内加耦合没有增益，直接训练和在留出患者上学都是（[L18](3-experiments.md#l18)）。在留出患者上学好的耦合，从 TUEV 换到 IIIC 三个种子都涨，0.03 到 0.05，没到门槛。单频带对照：在冻结的 CBraMod、LaBraM 上，单频带涨得和耦合一样多，耦合在其上再多 0.02 到 0.04（[L16](3-experiments.md#l16)）；在我们自己的底子上换库，不受幅度影响的单频带不涨，带幅度的涨得和耦合一样多，两样叠起来最高。

| 步骤 | 状态 | 结论 | 出处 |
|---|---|---|---|
| 哪些跨频关系有用 | 完成 | 21 个队列上只留 PAC 和 AAC。用处最大的是偏侧周期放电，睡眠里 AAC 有小幅增量。TUEV 上训练的读出，搬到 IIIC 仍有增益 | [L3](3-experiments.md#l3) · [报告](../experiments/audits/cfc-atlas-20261221/analysis-report.md) · [D-094](4-decisions.md#d094) |
| 预训练模型有没有学到 | 完成 | 没有。冻结的 CBraMod 与 LaBraM 补上耦合后，四个库、八项比较都有增益 | [L3](3-experiments.md#l3) |
| 我们自己的模型有没有学到 | 完成 | 没有。Couplet 的旋转和旧的直接加训完后，补上耦合仍能提高读出 | [L4](3-experiments.md#l4) · [筛查](../experiments/audits/coupling-method-20261222/screens.md) |
| 耦合怎么写进网络 | 设计完成 | 六种写法，主方案是直接加（A）和接大模型（B）。系数在整窗上算，保留强度，PAC 加 AAC 一起用 | [写法](../experiments/audits/coupling-method-20261222/designs.md) · [D-095](4-decisions.md#d095) |
| 换位置：补到分类分数 | 检查完成 | 不训练网络，四个旧模型补上真耦合后 κ 都是最高 | [L5](3-experiments.md#l5) |
| 主干强了还有没有用 | 检查完成 | 13 个模型里 8 个明确有用，含三轴和最强的主干；最强的主干上两种算法不一致 | [L6](3-experiments.md#l6) |
| 新分词器：训练前的检查 | 完成 | TUEV 290 位患者，拆对比拆错 +46，在整窗耦合之上仍有 +21 毫比特，区间都大于零 | [L11](3-experiments.md#l11) · [D-096](4-decisions.md#d096) |
| 新分词器：TUEV 训练 | 完成 | 拆对比拆错高 0.044，五个 seed 里四个更高；和不拆分不开。验证集 | [L12](3-experiments.md#l12) |
| 新分词器：TUEV 测试 | 完成 | 高于 REVE；拆对、拆错、不拆三者分不开 | [L13](3-experiments.md#l13) |
| 换数据集认放电 | 完成 | 真耦合在两个方向、五个 seed 上全部更高；IIIC → TUEV 涨得多，TUEV → IIIC 涨得少 | [L14](3-experiments.md#l14) |
| 评测分能不能预测下游涨幅 | 第一部分完成 | 还不能普遍预测。IIIC 大体对得上，偏侧周期放电评测最高、召回涨得最多，但按 545 位患者算，六类排序的区间跨零，两两类别比较仍为正；TUEV 验证集关键类只有 2 到 4 位患者，分不清。第二部分换到 232 位训练患者上测 | [L15](3-experiments.md#l15) |
| 冻结的预训练编码器加耦合 | 完成 | 按规则没过，八格对七格；单频带统计量涨得一样多；整套单频带之上，耦合在放电两库再多 0.02 到 0.04，在 IIIC 落在偏侧周期放电上 | [L16](3-experiments.md#l16) |
| 新底子在 IIIC、ISRUC、TUSZ 上 | 完成，验证 | IIIC 0.566、ISRUC 0.764，都高于旋转；TUSZ 0.342，和旋转 0.344 分不开 | [L19](3-experiments.md#l19) |
| 整段耦合接到新底子上 | 完成 | 未达预设标准。IIIC → TUEV 不加 0.794、加耦合 0.775；同库也不涨 | [L20](3-experiments.md#l20) |
| 代码与配置 | 完成 | 部件默认关闭，全套测试通过 | `configs/couplet/`，旧写法在 `configs/coupling/`、`configs/host/` |
| 训练 | 第一阶段完成 | 真耦合减不加：IIIC +0.017，五个 seed 全部更高；TUEV −0.001。验证 κ，测试集未开 | [L7](3-experiments.md#l7) · [L8](3-experiments.md#l8) · [L9](3-experiments.md#l9) · [L10](3-experiments.md#l10) |

<a id="next-research"></a>
## 下一步

**正在跑（12-31）。**

| 内容 | 次数 | 规则 |
|---|---:|---|
| 耦合在编码器没见过的训练患者上学；TUEV 完成（[L18](3-experiments.md#l18)），IIIC 在跑 | 24 | [方案](../experiments/audits/couplet-heldout-20261231/plan.md) |
| 底子不靠验证集挑轮次，平均权重；TUEV 完成，没到 0.05（[L17](3-experiments.md#l17)），IIIC 在跑 | 30 以内，Torch | [方案](../experiments/audits/couplet-trunk-20261231/plan.md) |
| 底子先学预测末秒脑电再分类，TUEV、ISRUC | 6，Torch，排在平均权重之后 | [方案](../experiments/audits/couplet-forecast-20261231/plan.md) |
| 左右对应的耦合特征换库是否更好；TUEV 完成，比现版好，没到门槛，IIIC 等分数 | 不训练主干 | [方案](../experiments/audits/coupling-leftright-20261231/plan.md) |
| REVE 进同一个换数据集场景，TUEV、IIIC | 6，Torch，低优先级 | [方案](../experiments/audits/cross-baselines-20261231/plan.md) |
| 换库的涨幅是不是耦合带来的：和单频带特征比；TUEV 完成，IIIC 等分数 | 不训练主干 | [方案](../experiments/audits/couplet-singleband-20261231/plan.md) |
| 评测分在训练患者上能否预测纠错；TUEV 完成，证据不足，IIIC 等分数 | 不训练 | [方案](../experiments/audits/coupling-evaluation-20261231/plan-2.md) |
| 新底子换数据集为什么强：分词器还是训练长度，用现成的 25 个模型打分 | 不训练 | [方案](../experiments/audits/couplet-transfer-20261231/plan.md) |
| 新底子自己在不在用跨频的时间对应：把频带互相错开，看掉不掉分 | 不训练 | [方案](../experiments/audits/couplet-alignment-20261231/plan.md) |
| 四个库的评测分能否排对下游增益 | 不训练主干 | [方案](../experiments/audits/coupling-evaluation-20261231/plan-3.md) |

下面是上一轮的安排，已停。

**主干用最基础的分词器（12-29 用户定）。** 每个导联每 0.25 s 一段，过一个线性层，接我们的两轴编码器。除了耦合都是标准部件，涨了就能归到耦合上。单次比较不作数：同一个 TUEV 模型重训的 κ 相差可到 0.08，见 [L6](3-experiments.md#l6)。

| 步骤 | 次数 | 得到什么 |
|---|---:|---|
| 1a. TUEV：不加、真耦合、打乱，各三次 | 9，完成 | 按规则通过 |
| 1b. IIIC：同样三个版本，各三次 | 9，完成 | 按规则通过，幅度小 |
| 1c. 解决过拟合：先用“不加”版挑训练长度，再用新 seed 比最后一轮 | 18 次短训练，再加 30 次短训练，完成 | IIIC 过，TUEV 没过，见 [L9](3-experiments.md#l9) |
| 1d. 主干和耦合各学各的，新 seed 8–12，最后一次改动 | 30 次短训练，完成 | IIIC 过，增益升到 0.017；TUEV 没过。已停，见 [L10](3-experiments.md#l10) |
| 2. 把同一个部件接到 CBraMod，并补 ISRUC、TUSZ、CHB-MIT、TUAB | 等用户定 | 证明能接强模型，补齐六个数据集 |

耦合的写法不变：72 列整窗 PAC 和 AAC 经零初始化的线性层加到分类分数，在增强之前的波形上测，见 [L5](3-experiments.md#l5)。判断规则在开跑前写定，见[方案](../experiments/audits/coupling-method-20261222/basic-trunk-plan.md)。

`configs/couplet/wave-tuev-*.yaml` 是这一轮的配置。同目录其余 11 个是旧主干的，暂不使用。

不再训练的：其他写法的比较、LaBraM，以及 HMC、Sleep-EDF、CAP、vEpiSet。新库的图谱结果照用。

## 论文

[Couplet v8.3](../papers/icml2027/README.md) 正文 8 页，全文 38 页，主模型和数字没有变。L1–L4 的结果都还没写进论文。

2026-12-28 用户定：不必赶 1 月 14 日，研究按正常节奏推进。下表只作参考，会议日期不变。

| 事项 | 时间 |
|---|---|
| 确定摘要（建议） | 2027-01-07 前 |
| ICML 2027 摘要 | 2027-01-14 AOE |
| 冻结全文（建议） | 2027-01-18 前 |
| ICML 2027 全文 | 2027-01-22 AOE |

投稿前由作者确认名单、单位、顺序、通讯邮箱、贡献和 AI 披露，并核对会议要求、作者账户和互审安排。当前 PDF 是匿名预印本，未向 arXiv 或会议投稿。双盲稿用会议投稿选项，署名预印本另行构建。

## 运行约束

- Torch 沿用 Slurm 调度，按需申请。原始数组和逐窗输出留在非公开目录。
- 145 只用空闲的 GPU 4–7，不终止任何任务，数据总量不超过 200 GB（[D-080](4-decisions.md)）。
- [台账](../experiments/README.md)为 1,798 条。12 月 29 日与 AMD 上的原始文件[对账](../experiments/audits/amd-recovery-20261229.md)：完成的结果没有遗漏，补录了 10 个中断训练（只有验证曲线）。12 月 15 日以后没有正式训练，探针和筛查结果单列在 [experiments/audits](../experiments/audits/README.md)。

## 更早的结果在哪

| 内容 | 位置 |
|---|---|
| PAC 的四个结构量、六库对照、Siena 迁移 | [L2](3-experiments.md#l2) · [D-092](4-decisions.md#d092) |
| 片段中心化、AAC 的时间与导联对照 | [L1](3-experiments.md#l1) · [D-090](4-decisions.md#d090) |
| IIIC 波形读出与六分类误判 | [K1](3-experiments.md#k1) · [D-087](4-decisions.md#d087) |
| 图谱、睡眠对照、TUEV 配对分析 | [J1–J4](3-experiments.md#j1) |
| 提出过、没有执行的设想 | [4 决策](4-decisions.md#not-run) |
