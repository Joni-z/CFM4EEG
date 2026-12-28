# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2026-12-28。

## 现状

**训练前的工作做完了，正式训练还没开始，等用户同意。** 目前没有在跑的训练。

| 步骤 | 状态 | 结论 | 出处 |
|---|---|---|---|
| 哪些跨频关系有用 | 完成 | 21 个队列上只留 PAC 和 AAC。用处最大的是偏侧周期放电，睡眠里 AAC 有小幅增量。TUEV 上训练的读出，搬到 IIIC 仍有增益 | [L3](3-experiments.md#l3) · [报告](../experiments/audits/cfc-atlas-20261221/analysis-report.md) · [D-094](4-decisions.md#d094) |
| 预训练模型有没有学到 | 完成 | 没有。冻结的 CBraMod 与 LaBraM 补上耦合后，四个库、八项比较都有增益 | [L3](3-experiments.md#l3) |
| 我们自己的模型有没有学到 | 完成 | 没有。Couplet 的旋转和旧的直接加训完后，补上耦合仍能提高读出 | [L4](3-experiments.md#l4) · [筛查](../experiments/audits/coupling-method-20261222/screens.md) |
| 耦合怎么写进网络 | 设计完成 | 六种写法，主方案是直接加（A）和接大模型（B）。系数在整窗上算，保留强度，PAC 加 AAC 一起用 | [写法](../experiments/audits/coupling-method-20261222/designs.md) · [D-095](4-decisions.md#d095) |
| 代码与配置 | 完成 | 部件默认关闭，测试通过。HMC、Sleep-EDF、CAP、vEpiSet 已能训练。接大模型的 GPU 冒烟测试通过，显存约 1.4 GB | `configs/coupling/` · `configs/host/` · `configs/model/` |
| 训练 | 未开始 | | 见下 |

<a id="next-research"></a>
## 下一步

**先定两件事**

1. 新输入是替换 Couplet 的旋转，还是作为它的扩展。这会影响 ICML 稿的主模型。
2. 是否开始第一批训练。

**训练分三批**

| 批次 | 内容 | 目的 | 估计 |
|---|---|---|---:|
| 一 | TUEV、IIIC、HMC 上比较各种写法 | 选定写法 | 20 次，60–120 GPU 小时 |
| 二 | 选定的写法、不注入、打乱版跑完其余七库 | 主表 | 21 次，90–180 GPU 小时 |
| 三 | 同一部件接 CBraMod、LaBraM | 证明能接大模型 | 12 次，12–25 GPU 小时 |

第三批的设置已由筛查定下，可以和第一批同时跑。选写法只看验证集，所有新配置都是 `evaluate_test: false`。直接加要在至少两个库上同时高于不注入和打乱版，才换掉旋转。

**数据集。** 放电 TUEV、IIIC、vEpiSet，发作 TUSZ、CHB-MIT（Siena 外部测试），睡眠 ISRUC、HMC、Sleep-EDF、CAP，异常筛查 TUAB。

**训练前的收尾**

- vEpiSet 重新划分验证集，现在只有 6 名患者、74 个放电窗口。
- HMC、Sleep-EDF 的主表改用已发表的划分。
- 补一个脚本，从存好的 checkpoint 给测试集打一次分。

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
- [台账](../experiments/README.md)为 1,788 条。12 月 15 日以后没有正式训练，探针和筛查结果单列在 [experiments/audits](../experiments/audits/README.md)。

## 更早的结果在哪

| 内容 | 位置 |
|---|---|
| PAC 的四个结构量、六库对照、Siena 迁移 | [L2](3-experiments.md#l2) · [D-092](4-decisions.md#d092) |
| 片段中心化、AAC 的时间与导联对照 | [L1](3-experiments.md#l1) · [D-090](4-decisions.md#d090) |
| IIIC 波形读出与六分类误判 | [K1](3-experiments.md#k1) · [D-087](4-decisions.md#d087) |
| 图谱、睡眠对照、TUEV 配对分析 | [J1–J4](3-experiments.md#j1) |
| 提出过、没有执行的设想 | [4 决策](4-decisions.md#not-run) |
