# 5. 进度与下一步

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页只写“现在”：做到哪、在跑什么、卡在哪、下一步。每次有新结果或新决定就更新，旧内容移到 [4 决策](4-decisions.md) 或 [3 实验](3-experiments.md)。最后更新：2026-12-14。

## 截止时间

| 事项 | 时间 |
|---|---|
| ICML 2027 摘要 | 2027-01-14 AOE |
| ICML 2027 全文 | 2027-01-22 AOE |

## 现在的结论（按目标）

| 目标 | 站得住的 | 还没站住的 |
|---|---|---|
| G1 表示 | 旋转把 PAC 写进 token，其他特征不降（[feature profile](../experiments/audits/feature-profile-tuev-20261213.md)，H1 两个 seed 成立；H2 只有 seed 0 复杂度一项差 0.004 未过） | token 层的提升主要在背景类和类别之间，类内几乎读不出 PAC；encoder 层反而是不旋转更好读 |
| G2 归因 | 原始 PAC 主要来自病理（[来源图](../experiments/audits/tuev-source-attribution-20261213.md)）；头皮 EEG 几乎没有节律嵌套（[机制图](../experiments/audits/tuev-mechanism-grid-20261214.md)）；模型依赖每段自己的耦合（同类内替换 κ 0.685→0.245 / 0.713→0.253） | 病理 PAC 的 84% 不属于现有三行，第四行（重复尖锐复合波）未定义；“依赖”是否等于“用诊断信息”未证明（替换输入对模型是分布外的） |
| G3 使用 | 按机制分开（短窗 + 长窗 + 瞬态通道）TUEV κ 0.702，同环境对照 0.671（单次，待置信区间） | 伪迹增强在干净 TUSZ 上 PR-AUC 0.589，对照 0.679，违反事先预测；鲁棒性测试未出；旋转本身的临床收益随任务和 seed 变化 |
| G4 小而强 | TUEV κ 0.713、ISRUC 0.768 高于已发表模型 | 不旋转也有 0.699，强度主要来自编码器和配方 |

## 正在进行

| 事项 | 负责 | 状态 |
|---|---|---|
| 第二步：耦合选择（7 个训练实验，Torch `torch_pr_637_general` / `l40s_public`） | worker（Orca `ctx_95a9efa647b4`） | 6 个已完成，TUSZ 迁移门控 S2 在跑；完成后按 [冻结方案](../experiments/audits/coupling-selection-plan-20261214.md) 出带置信区间的报告、录入台账 |
| 文档重建：[2 方法与数据](2-method-data.md)、[3 实验](3-experiments.md)、[4 决策](4-decisions.md) | 三个 worker | 编写中；完成后更新 README、归档旧文档 |

## 下一步（按优先级）

1. **第二步报告出来后定故事。** 如果“按机制分开”在置信区间上仍然领先，它就是论文的方法主线；伪迹增强看鲁棒性测试再定。
2. **补九宫格第四行。** 定义“重复尖锐复合波”的判别指标，在合成数据中加入“重复但形状有变化的放电”来验证，再回填 TUEV。CPU 即可。
3. **补强“模型用的是诊断信息”。** 候选做法：用保持分布的干预（例如在训练中随机替换同类耦合）代替测试时替换；或擦除耦合方向后看类别信息损失。需要先设计、冻结方案。
4. **扩展数据集。** 机制图和来源图目前只在 TUEV 上做；按 [2 方法与数据](2-method-data.md) 的候选清单选出约 10 个数据集，优先选能对应九宫格不同格子的（睡眠偏节律嵌套，癫痫和 TUEV 偏放电形态）。
5. **改论文。** introduction 和方法按 [1 背景与目标](1-motivation.md) 的新框架重写；结果部分加入 feature profile、来源图、机制图和第二步。目标 1 月 7 日前定稿摘要。

## 等你决定

- 算子演示图（`.local/workspace/maintenance/operator-figure-20261213/operator_v4_*.png`）含一段 TUH 原始波形，能否公开放进 Slides 或论文。
- arXiv 版本的作者、单位、通讯邮箱和 AI Use Statement 措辞。
- 是否告知 Demodulation 工作区：第二步在共享代码 `paclock_bench/` 里加了默认关闭的选项。

## 算力与环境

- **Torch：** `torch_pr_637_tandon_priority` 的 GPU 组额度常被占满（`QOSGrpGRES`）；`torch_pr_637_general` 的 `l40s_public` 这次很快开始。按需申请：1 卡、4 CPU、按冒烟测试定内存和时限。登录会过期，遇到 `Permission denied` 请用户重新登录，不要反复重试。
- **145：** 0–3 号卡由课程守护进程占用，外部进程 30 秒后被终止；4–7 号卡目前被其他用户占满。按用户要求暂时不用 145。
- **lenovo：** RTX 4060 8 GB 空闲，但经 Tailscale 中转的传输不到 0.3 MB/s，且没有 Python 环境；要用需先在本机放好数据。
