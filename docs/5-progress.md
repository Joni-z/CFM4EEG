# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2027-01-02。

## 现状

**一句话（01-02 晚）：** 用户还在想后面怎么做，现在没有训练在跑，也不改论文。已经定的只有论文要回答的问题：头皮脑电里的跨频耦合，有多少是耦合自己的（[D-100](4-decisions.md#d100)）。

**到目前为止的答案**

- **评测。** 耦合在周期放电上有自己的信息，量不大。TUEV 偏侧放电最稳；IIIC 换一批患者没有复现（[L3](3-experiments.md#l3)、[L24](3-experiments.md#l24)）。
- **方法。** 普通 Transformer 上试了三种把耦合放进 token 的做法：直接写数、旋转、MOSAIC 式分布。没有一种给出耦合自己 0.05 以上的涨幅（[L23](3-experiments.md#l23)、[L25](3-experiments.md#l25)、[L26](3-experiments.md#l26)）。分词器本身有用，涨幅主要来自单频带起伏。
- **旧底子。** 正常训练后会用频带之间的时间对应，但 IIIC 上从头训练时拿掉它，分数不掉（[L27](3-experiments.md#l27)）。

**整个项目的逻辑**

1. **评测。** 21 个队列上比较四种跨频关系，只有 PAC 和 AAC 有用，用处最大的是周期放电（[L3](3-experiments.md#l3)）。TUEV 偏侧放电上，波形形状解释约三成，剩下的仍为正；IIIC 换一批患者没有复现（[L24](3-experiments.md#l24)）。
2. **缺口。** 冻结的 CBraMod、LaBraM 没有把耦合读出来，补上有增益，但大半是单频带强弱。扣掉它，耦合在放电两库再多 0.02 到 0.04 κ（[L16](3-experiments.md#l16)）。
3. **方法。** 按评测结论写分词器，接同一个普通 Transformer。第一版是整窗上测、保留强度、PAC 加 AAC 的耦合 token（[A10](2-method-data.md#a10)）。最终用哪种，待用户定。
4. **验证。** 只换分词器，同库和换库都看。对照要有三种：不加、打乱、只用单频带。少了最后一种会把单频带的功劳算给耦合。

**旧底子留下的结果**

- TUEV 测试三次平均 0.713，REVE 0.685（[L13](3-experiments.md#l13)）；IIIC 验证 0.566（[L19](3-experiments.md#l19)）；IIIC → TUEV 0.794（[L21](3-experiments.md#l21)）。作参照，不再往上加东西。
- 外加耦合都没到 0.05（[L18](3-experiments.md#l18)、[L20](3-experiments.md#l20)）。评测分排不出四个库的下游涨幅（[L15](3-experiments.md#l15)）。

| 步骤 | 状态 | 结论 | 出处 |
|---|---|---|---|
| 哪些跨频关系有用 | 完成 | 21 个队列上只留 PAC 和 AAC。用处最大的是偏侧周期放电，睡眠里 AAC 有小幅增量。TUEV 上训练的读出，搬到 IIIC 仍有增益 | [L3](3-experiments.md#l3) · [报告](../experiments/audits/cfc-atlas-20261221/analysis-report.md) · [D-094](4-decisions.md#d094) |
| 预训练模型有没有学到 | 完成 | 学得不全。冻结的 CBraMod 与 LaBraM 补上耦合后，四个库、八项比较都有增益；单频带统计量涨得一样多，扣掉它耦合再多 0.02 到 0.04 κ（放电两库） | [L3](3-experiments.md#l3) · [L16](3-experiments.md#l16) |
| 旧模型有没有学到 | 完成 | 没有。Couplet 的旋转和旧的直接加训完后，补上耦合仍能提高读出 | [L4](3-experiments.md#l4) · [筛查](../experiments/audits/coupling-method-20261222/screens.md) |
| 耦合怎么写进网络（旧方案） | 完成，已换方案 | 六种写法，当时的主方案是直接加（A）和接大模型（B）。留下来的是测法：整窗上算，保留强度，PAC 加 AAC 一起用 | [写法](../experiments/audits/coupling-method-20261222/designs.md) · [D-095](4-decisions.md#d095) |
| 换位置：补到分类分数 | 检查完成 | 不训练网络，四个旧模型补上真耦合后 κ 都是最高 | [L5](3-experiments.md#l5) |
| 主干强了还有没有用 | 检查完成 | 13 个模型里 8 个明确有用，含三轴和最强的主干；最强的主干上两种算法不一致 | [L6](3-experiments.md#l6) |
| 新分词器：训练前的检查 | 完成 | TUEV 290 位患者，拆对比拆错 +46，在整窗耦合之上仍有 +21 毫比特，区间都大于零 | [L11](3-experiments.md#l11) · [D-096](4-decisions.md#d096) |
| 新分词器：TUEV 训练 | 完成 | 拆对比拆错高 0.044，五个 seed 里四个更高；和不拆分不开。验证集 | [L12](3-experiments.md#l12) |
| 新分词器：TUEV 测试 | 完成 | 高于 REVE；拆对、拆错、不拆三者分不开 | [L13](3-experiments.md#l13) |
| 旧底子加耦合，换数据集认放电 | 完成 | 真耦合在两个方向、五个 seed 上全部更高；IIIC → TUEV 涨得多，TUEV → IIIC 涨得少 | [L14](3-experiments.md#l14) |
| 评测分能不能预测下游涨幅 | 完成 | 不能。四个数据集的次序对了 5/6 对，ISRUC 和 TUSZ 排反，换别的分法只对 1–3 对。类别层面，IIIC 旧模型上大体对得上，新底子上 862 位训练患者不支持。新底子自己的涨幅都不到 0.01，没有高低可排 | [L15](3-experiments.md#l15) |
| 耦合在没见过的患者上学 | 完成 | 没过。两库库内不涨，TUEV → IIIC +0.034，IIIC → TUEV +0.011；左右对应的写法也没过；单频带对照说明这点涨幅不能算在耦合头上 | [L18](3-experiments.md#l18) |
| 冻结的预训练编码器加耦合 | 完成 | 按规则没过，八格对七格；单频带统计量涨得一样多；整套单频带之上，耦合在放电两库再多 0.02 到 0.04，在 IIIC 落在偏侧周期放电上 | [L16](3-experiments.md#l16) |
| 新底子在 IIIC、ISRUC、TUSZ 上 | 完成，验证 | IIIC 0.566、ISRUC 0.764，都高于旋转；TUSZ 0.342，和旋转 0.344 分不开 | [L19](3-experiments.md#l19) |
| 整段耦合接到新底子上 | 完成 | 未达预设标准。IIIC → TUEV 不加 0.794、加耦合 0.775；同库也不涨 | [L20](3-experiments.md#l20) |
| 底子能不能不靠验证集挑轮次 | 完成 | 不换。固定第 3 轮的平均权重，折外 TUEV 高 0.022，IIIC 低 0.031 | [L17](3-experiments.md#l17) |
| 旧底子用不用跨频带的时间对应 | 完成 | 在用，别的模型是否也这样没有测完。把频带互相错开，四个场景 κ 掉 0.08 到 0.18，几乎全掉在周期放电上 | [L22](3-experiments.md#l22) |
| 从头训练时就错开频带 | IIIC 完成，TUEV 没有训完 | IIIC 上照样做到差不多，只低 0.005 [−0.006, +0.017] | [L27](3-experiments.md#l27) |
| 旧底子先学预测末秒脑电再分类 | 完成 | 没过。TUEV 低 0.015，ISRUC 持平 | [L28](3-experiments.md#l28) |
| 耦合 token 接普通 Transformer | 完成 | 四个场景都比不加高 0.05 以上；先放单频带起伏后，真耦合和打乱分不开。选 PAC 和 AAC 这一条得到训练证实 | [L23](3-experiments.md#l23) |
| 剩下的耦合是不是波形形状 | 完成 | TUEV 偏侧放电上约三成是，剩下的仍为正；IIIC 训练患者上看不出增量 | [L24](3-experiments.md#l24) |
| 旋转接普通 Transformer | 完成 | 没过。真转的 κ 不比乱转高，PAC 读出最多差 0.005 | [L25](3-experiments.md#l25) |
| MOSAIC 式 token 放到我们的数据 | 第一步完成，不做第二步 | 没过。TUEV 上赢了打乱，没赢只用幅度的；换库低 0.187 | [L26](3-experiments.md#l26) |
| 新底子换库为什么强 | 完成 | IIIC → TUEV 来自按频带切的分词器，比线性切块高 0.155；旧的多频带模型也强。反方向不成立 | [L21](3-experiments.md#l21) |
| 代码与配置 | 完成 | 部件默认关闭，全套测试通过 | `configs/couplet/`，旧写法在 `configs/coupling/`、`configs/host/` |
| 基础主干上的训练 | 完成 | 真耦合减不加：IIIC +0.017，五个 seed 全部更高；TUEV −0.001。验证 κ，测试集未开 | [L7](3-experiments.md#l7) · [L8](3-experiments.md#l8) · [L9](3-experiments.md#l9) · [L10](3-experiments.md#l10) |

<a id="next-research"></a>
## 下一步

**等用户定方向。** 01-02 用户说先把文档维护好，后面怎么做还没想好。定下来之前：不开新训练，不改论文的主张和稿子，不开测试集。

**没有收完、先不补的**

| 内容 | 停在哪 | 影响 |
|---|---|---|
| 从头训练时就错开频带，TUEV 四折 | 145 的 7 号卡故障后停下。第 0、2 折两个版本都训完，第 1 折缺错开版，第 3 折没有 | TUEV 不下判断，IIIC 已有结果（[L27](3-experiments.md#l27)） |
| 别的模型错开频带会不会也掉 | 停下，没有收完 | [L22](3-experiments.md#l22) 只能说我们的底子，不能说是它的特点。[规则](../experiments/audits/couplet-alignment-20261231/plan-control.md) |
| 耦合 token：raw 底子在 TUEV 上的单频带对照 | Torch 缺输入文件，没有跑成 | 不影响判定，同一格的另外两种底子都有。[补充报告](../experiments/audits/coupling-token-20261231/report-2.md) |
| REVE 换数据集 | 没有跑，已撤下 | 用户 12-31 定：不做 REVE 对比。[规则](../experiments/audits/cross-baselines-20261231/plan.md) |

此前几轮训练安排都已停，结果见 [L7–L10](3-experiments.md#l7)，取舍见 [D-095](4-decisions.md#d095)。

## 论文

[Couplet v8.3](../papers/icml2027/README.md) 正文 8 页，全文 38 页，主模型和数字没有变。L1–L28 的结果都还没写进论文。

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
- 145 只用空闲的 GPU 4–7，不终止任何任务。我们的数据总量不超过 150 GB（用户，12-31），01-02 实测 143 GB（[D-080](4-decisions.md)）。
- 数据集只放 145 和 Torch，Mac mini 上不放，只带回汇总（用户，01-02）。本机原有的约 44.6 GB 已清掉（[记录](../experiments/storage/README.md)）。
- [台账](../experiments/README.md)为 1,982 条，已收 12 月 31 日上午前完成的全部训练，新增 184 条（[索引](../experiments/two-axis.md#couplet)）。12 月 29 日与 AMD 上的原始文件[对账](../experiments/audits/amd-recovery-20261229.md)：完成的结果没有遗漏，补录了 10 个中断训练（只有验证曲线）。之后完成的训练还没有进台账：旧底子上的 12 次（[L27](3-experiments.md#l27)、[L28](3-experiments.md#l28) 各六次）和没有收齐的 TUEV 错开折，以及普通 Transformer 上的分词器训练（L23、L25、L26）。数字以各自的报告为准。

## 更早的结果在哪

| 内容 | 位置 |
|---|---|
| PAC 的四个结构量、六库对照、Siena 迁移 | [L2](3-experiments.md#l2) · [D-092](4-decisions.md#d092) |
| 片段中心化、AAC 的时间与导联对照 | [L1](3-experiments.md#l1) · [D-090](4-decisions.md#d090) |
| IIIC 波形读出与六分类误判 | [K1](3-experiments.md#k1) · [D-087](4-decisions.md#d087) |
| 图谱、睡眠对照、TUEV 配对分析 | [J1–J4](3-experiments.md#j1) |
| 提出过、没有执行的设想 | [4 决策](4-decisions.md#not-run) |
