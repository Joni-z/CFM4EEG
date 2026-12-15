# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2026-12-15。

## 截止时间

| 事项 | 时间 |
|---|---|
| ICML 2027 摘要 | 2027-01-14 AOE |
| ICML 2027 全文 | 2027-01-22 AOE |

## 现在的结论（按目标）

框架在 2026-12-15 改为“形态先于嵌套”，模型改称 Couplet（[D-078](4-decisions.md)）；目标按 [1 背景与目标](1-motivation.md) 第 8 节重排。早期卡片和记录里的 CfFT 即 Couplet 的核心。

| 目标 | 站得住的 | 还没做的 |
|---|---|---|
| G1 测量 | TUEV 上耦合是形态不是嵌套：δ→β 耦合单元 0.1% 在嵌套行，病理单元 83.5% 不属于三行（[机制图](../experiments/audits/tuev-mechanism-grid-20261214.md)）；耦合集中在周期性放电（GPED 4.37 倍、PLED 1.89 倍），非脑来源接近背景（[来源图](../experiments/audits/tuev-source-attribution-20261213.md)） | 睡眠数据上的同一张机制图（预期有嵌套） |
| G2 任务 | 耦合带类别层面的标签信息：PAC 单独 κ 0.344，加到功率上 +0.102（[特征增量](../experiments/audits/pac-power-increment-20261123.md)）；旋转减不旋转 TUEV +0.0682 / +0.0143、TUSZ +0.0054、ISRUC +0.0100、IIIC −0.0266、CHB-MIT −0.0599 / −0.0266（[旋转对照](../experiments/audits/identity-controls-20261203.md)）；不旋转在 TUEV 也有 0.6991 | 无 |
| G3 模型 | Couplet 核心：TUEV κ 0.7134、ISRUC 0.7680，1.2M 参数、不预训练；保留相位有证据（只用强度 0.6618、用本频段相位 0.6005，对 0.7134；冻结附加试验里只有强度的对齐标量等于功率对照，0.6758 对 0.6759，[报告](../experiments/audits/frozen-addon-20261215.md)） | 两个形态算子（A9）已做分级检验，都不进主模型：一致性算子合成检验不过，重复算子的信息冻结模型已有（[报告](../experiments/audits/morphology-operators-20261215.md)，[3 实验 H3](3-experiments.md#h3)） |
| G4 基础模型 | 旋转把 PAC 写进 token，其他特征不降（[feature profile](../experiments/audits/feature-profile-tuev-20261213.md)，H1 两个 seed 成立；H2 只有 seed 0 复杂度一项差 0.004 未过）；模型依赖每段自己的耦合（同类内替换 κ 0.685→0.245 / 0.713→0.253）；发布权重的 tokenizer 读出见 [3 实验 A3](3-experiments.md#a3) | LaBraM、CBraMod 的机制 × 来源探测 |

第二步“耦合选择”的结果不变，退到附录：T2（5 s 第二窗口 + 宽频对齐标量）TUEV κ 0.702 对同环境对照 0.671，差 +0.032 [+0.001, +0.065]（单次，[报告](../experiments/audits/coupling-selection-20261214.md)）。冻结附加试验没有复现这个提升：5 s 窗口 κ +0.018 [−0.001, +0.041]，只有 PLED 上与对照分辨得出；两个部件都不进主模型。

## 论文（2026-12-15）

- 新标题：*Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*；模型名 Couplet。
- 正由论文流程 worker 按新框架重写（工作目录 `papers/icml2027-v4/`），完成后发布到 `papers/icml2027/` 并同步 Overleaf。重写发布之前，`papers/icml2027/main.tex` 仍是上一版（提交 `0980cf1`，标题和模型名还是 CfFT）。
- 新稿的安排：T2 和其他耦合选择臂只在附录；冻结附加试验不进论文；两个形态算子和两个分析的结果位置留占位符；正文加一张“嵌套对形态”的示意图。
- 算子演示图已在论文里。
- 还缺：作者、单位、通讯邮箱。

## 正在进行

| 事项 | 负责 | 状态 |
|---|---|---|
| 论文按“形态先于嵌套”重写 | 论文流程 worker | 进行中（2026-12-15 开始） |

现在没有训练或分析任务在跑。最近完成的：两个形态算子的分级检验（2026-12-15，Torch `l40s_public`，3.63 GPU 小时，[报告](../experiments/audits/morphology-operators-20261215.md)，卡片 [3 实验 H3](3-experiments.md#h3)，台账 1786→1788 条；未读测试集，不提出从头训练）；冻结附加试验（2026-12-15，Torch `l40s_public`，7.5 GPU 小时，[报告](../experiments/audits/frozen-addon-20261215.md)，卡片 [3 实验 H2](3-experiments.md#h2)，台账 1777→1786 条）；第二步耦合选择（2026-12-14，33.85 GPU 小时，[报告](../experiments/audits/coupling-selection-20261214.md)，台账 1770→1777 条）。

## 下一步（按优先级）

方案先冻结再跑（D-067），一次只加一个算子（D-068）。第 1、2 项已做完分级检验（[H3](3-experiments.md#h3)），结果是两个算子都不训练；其余还没开始。

1. **多频段相位一致性算子（已停）。** [2 方法与数据](2-method-data.md) A9.1 的 `|κ_j|` 在合成信号上分不开尖锐瞬态和嵌套耦合（AUC 0.44），放弃。
2. **重复算子（已停）。** A9.2 合成检验通过，但冻结模型已含这部分信息；IIIC 冻结附加训练验证 κ 未达到参照。默认关闭的实现留在 `paclock_bench`。
3. **睡眠对照。** 在睡眠数据上跑同一张机制图，看慢波–纺锤波嵌套是否出现。CPU 即可。
4. **探测预训练基础模型。** 在 LaBraM、CBraMod 的冻结表示里按机制 × 来源做读出。
5. **论文收尾。** 四项结果填进占位符；目标 1 月 7 日前定稿摘要。

## 等你决定

- arXiv 版本的作者、单位、通讯邮箱和 AI Use Statement 措辞。
- 睡眠对照用哪个数据集（ISRUC 已有缓存；Sleep-EDF 只在窗口扫描里用过）。
- 论文里给两个形态算子留的结果占位符怎么处理（两个算子都没有通过分级检验）。
- 是否告知 Demodulation 工作区：第二步和冻结附加试验在共享代码 `paclock_bench/` 里加了默认关闭的选项；重复算子的写入（`repetition`，默认关闭）也加在了那里。

## 算力与环境

- **Torch：** `torch_pr_637_tandon_priority` 的 GPU 组额度常被占满（`QOSGrpGRES`）；`torch_pr_637_general` 的 `l40s_public` 这次很快开始。按需申请：1 卡、4 CPU、按冒烟测试定内存和时限。登录会过期，遇到 `Permission denied` 请用户重新登录，不要反复重试。
- **145：** 0–3 号卡由课程守护进程占用，外部进程 30 秒后被终止；4–7 号卡目前被其他用户占满。按用户要求暂时不用 145。
- **lenovo：** RTX 4060 8 GB 空闲，但经 Tailscale 中转的传输不到 0.3 MB/s，且没有 Python 环境；要用需先在本机放好数据。
