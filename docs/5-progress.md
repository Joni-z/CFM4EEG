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

研究框架在 2026-12-15 定稿（[D-079](4-decisions.md)）：五个环节的主线、四个贡献，全文在 [1 背景与目标](1-motivation.md)。标题保留“形态先于嵌套”，模型叫 Couplet（早期卡片和记录里的 CfFT）。此后补充分析和改稿只往框架里填内容。

| 目标 | 环节 | 已有的 | 以后补 |
|---|---|---|---|
| G1 测量 | ①、② | TUEV：δ→β 耦合单元在嵌套行的比例 q90 门限下 0.1%、q75 下 1.1%，病理单元 83.5% 不属于三行（[机制图](../experiments/audits/tuev-mechanism-grid-20261214.md)）；耦合集中在周期性放电（GPED 4.37 倍、PLED 1.89 倍），非脑来源接近背景（[来源图](../experiments/audits/tuev-source-attribution-20261213.md)）；重复描述量单独读出 GPED、PLED、LPD、GPD 的 AUC 0.84、0.88、0.80、0.91（[报告](../experiments/audits/morphology-operators-20261215.md)） | S1 图谱、S2 睡眠对照、S3 聚类 |
| G2 任务 | ① | PAC 单独 κ 0.344，加到功率上 +0.102（[特征增量](../experiments/audits/pac-power-increment-20261123.md)）；类内读出 ≤0.068，信息在类别之间；价值随任务变化（[旋转对照](../experiments/audits/identity-controls-20261203.md)，[3 实验 F1](3-experiments.md#f1)） | S1 图谱 |
| G3 模型 | ④、⑤ | Couplet：TUEV κ 0.7134、ISRUC 0.7680，1.2M 参数、不预训练。保留相位（只用强度 0.6618、用本频段相位 0.6005，对 0.7134）；0.25 s 由消融选出（5 s 0.6964 对 0.6932；1 s 0.7062 对 0.7134）；来源门控和频段对门控没有增益（[3 实验 H1](3-experiments.md#h1)）。两个形态算子未通过分级检验，不属于模型（[3 实验 H3](3-experiments.md#h3)） | 无 |
| G4 基础模型 | ③ | 旋转把 PAC 写进 token：ΔR² +0.156 / +0.142，其他各族 10 项比较里 9 项没有下降（[feature profile](../experiments/audits/feature-profile-tuev-20261213.md)）；分层对比 LaBraM 0.083→0.283、CBraMod 0.151→0.383、TFM 0.421→0.537、Couplet 0.391→0.589（[3 实验 A3](3-experiments.md#a3)）；模型依赖每段自己的耦合（同类内替换 κ 0.685→0.245 / 0.713→0.253） | 基础模型的机制 × 来源探测（S4，可选） |

耦合选择（T1–T3、S1–S2 臂）和 T2 的结果不变，只在附录：T2 TUEV κ 0.702 对同环境对照 0.671，差 +0.032 [+0.001, +0.065]（单次，[报告](../experiments/audits/coupling-selection-20261214.md)）；冻结附加试验没有复现这个提升（[报告](../experiments/audits/frozen-addon-20261215.md)），不进论文。

## 论文（2026-12-15）

- 标题：*Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*；模型名 Couplet。`papers/icml2027/main.tex` 从提交 `e29d960` 起已是这个标题和模型名。
- 正由论文 worker 按定稿的框架重写：用现有证据全部写完，正文不留 pending；两个形态算子不再写成模型的一部分；写作规则见 [1 背景与目标](1-motivation.md) 第 7 节。
- 作者暂时匿名。

## 正在进行

| 事项 | 负责 | 状态 |
|---|---|---|
| 论文按定稿框架重写 | 论文 worker | 进行中（2026-12-15） |

GPU 上现在没有任何任务在跑，也没有分析任务在跑。最近完成的：两个形态算子的分级检验（2026-12-15，Torch `l40s_public`，3.63 GPU 小时，[报告](../experiments/audits/morphology-operators-20261215.md)，卡片 [3 实验 H3](3-experiments.md#h3)，台账 1786→1788 条；未读测试集）；冻结附加试验（2026-12-15，Torch `l40s_public`，7.5 GPU 小时，[报告](../experiments/audits/frozen-addon-20261215.md)，卡片 [3 实验 H2](3-experiments.md#h2)，台账 1777→1786 条）；第二步耦合选择（2026-12-14，33.85 GPU 小时，[报告](../experiments/audits/coupling-selection-20261214.md)，台账 1770→1777 条）。台账现有 1,788 条。

## 下一步（按优先级）

三项补充分析都在 CPU 上跑，不训练模型，都还没有开始。每项开跑前先写预注册（D-067）。定义和结果写法见 [1 背景与目标](1-motivation.md) 第 9 节。

1. **S1 耦合图谱。** 6 个主数据集，测试集上 PAC 对功率的增量、逐类富集、来源分组。
2. **S2 睡眠对照。** ISRUC：加入慢波→纺锤波频段对，先做合成验证，再跑机制图。
3. **S3 聚类。** 对耦合特征做无监督聚类，把簇对应到类别和来源；先在 TUEV 上做。
4. **论文。** 重写完成后同步 Overleaf；S1–S3 的结果出来后补进第 3 节。目标 1 月 7 日前定稿摘要。

## 等你决定

- arXiv 版本的作者、单位、通讯邮箱（现在按匿名写）。
- 是否告知 Demodulation 工作区：耦合选择、冻结附加试验和重复算子在共享代码 `paclock_bench/` 里加了默认关闭的选项（12-15 之前留下的事项，框架没有涉及）。

## 算力与环境

- **Torch：** `torch_pr_637_tandon_priority` 的 GPU 组额度常被占满（`QOSGrpGRES`）；`torch_pr_637_general` 的 `l40s_public` 这次很快开始。按需申请：1 卡、4 CPU、按冒烟测试定内存和时限。登录会过期，遇到 `Permission denied` 请用户重新登录，不要反复重试。
- **145：** 0–3 号卡由课程守护进程占用，外部进程 30 秒后被终止；4–7 号卡目前被其他用户占满。按用户要求暂时不用 145。
- **lenovo：** RTX 4060 8 GB 空闲，但经 Tailscale 中转的传输不到 0.3 MB/s，且没有 Python 环境；要用需先在本机放好数据。
