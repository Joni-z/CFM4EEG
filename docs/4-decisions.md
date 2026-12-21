# 4. 决策记录与放弃的思路

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页回答“为什么现在这样做、为什么不那样做”。想重做一件已经放弃的事之前，先看对应条目的“重开条件”：没有那样的新证据，就不重开。最后更新：2026-12-19。

## 怎么读

- **状态**包括 `有效`（现在照此执行）、`被取代`（注明后续决定）、`已放弃`（不再做）、`待结果`（已决定做，结果未出）和 `提案`（供讨论，尚未决定执行）。
- **数字**全部照抄所链接的记录，没有重算。同一个量在两处记录里不一致时两处都写出并标 ⚠️。
- **推断**：记录里找不到明确决定、由前后文推出的内容，标“推断”。
- **对话出处**写成“用户，日期，会话”。会话文件在本机 `~/.claude/projects/` 下，不在仓库里：

| 简称 | 文件 | 时间 |
|---|---|---|
| S-1105 | `-Users-mr-z/60dab9b5….jsonl` | 2026-11-05 |
| S-PAC | `-Users-mr-z/cb081da2….jsonl`、`e68b2a77….jsonl`（“PAC”会话） | 2026-11-22 至 11-24 |
| S-CFM | `-Users-mr-z-CFM4EEG/df6e2584….jsonl`（“CFM”会话） | 2026-11-24 至 12-01 |
| S-OP | `-Users-mr-z-Projects-CFM4EEG/189bfd68….jsonl`，12-13 之后续在 `9a0b95c9….jsonl`（`1ae89d91….jsonl` 是同一段的另一份分叉） | 2026-12-02 至 12-15 |

- 提交号指向 GitHub `Joni-z/CFM4EEG`（2026-12-02 之前的历史与拆分前的根仓库相同）。`.local/…` 路径只在本机。

---

## 1. 时间线

| 阶段 | 时间 | 做了什么 | 留下的结论 | 出处 |
|---|---|---|---|---|
| P0 基线与选型 | 2026-08-12 至 08-30 | PACLock / CroFreMo 时期：基线大表、语料收敛到 12 个临床数据集、第一次冻结架构 | 不放大模型、mean head；fusegate 被否 | [`15748ca`][c-15748ca] · [`1a0f4f3`][c-1a0f4f3] · [`e196293`][c-e196293] |
| P1 预训练线 | 08-24 至 09-10 | 自监督预训练、宿主重预训练 | 预训练不再做 | [`139ffc5`][c-139ffc5] · [`84fe86f`][c-84fe86f] · [`229eea7`][c-229eea7] |
| P2 8 频带 Duplex / fusion 与换头 | 09-02 至 09-10 | Duplex、fuse、hybrid 等注入变体；CF1 把前端接进 CBraMod / LaBraM / REVE；CF2“axis-free”编码器（两轴编码器的来源） | 这批变体后来都不是主模型 | [`0ec5818`][c-0ec5818] · [`daa1598`][c-daa1598] · [`4c6b417`][c-4c6b417] · [two-axis.md][two-axis] |
| P3 重新设计 | 09-12 至 09-18 | 按全部 TUEV 运行的因子分析重设计：16 频带 + 旋转；发现 TUEV 头条数字选中了第 0 个 epoch 的 checkpoint；项目改名 CFM4EEG；09-17 训练出现在的主模型 `range_twoaxis_measured_20260917` | 16 频带、旋转、正则化配方 | [`e33763e`][c-e33763e] · [`b4d9791`][c-b4d9791] · [`26e2423`][c-26e2423] · [`afdc5e3`][c-afdc5e3] · [`8f00224`][c-8f00224] |
| P4 重建与 CFC 算子 | 10-21 至 10-30 | 在 145 上重建、基线用原生代码复现；Gaussian copula 试点；谐波回归 CFC 算子及其接入 tokenizer 的两个试点 | 算子保留为测量工具和消融；两个试点终止 | [`9d50820`][c-9d50820] · [`5d5839c`][c-5d5839c] · [`0a3a078`][c-0a3a078] · [MODEL.md](MODEL.md) |
| P5 PAC readout 与归因危机 | 11-02 至 11-08 | token 里 PAC 的读出实验、候选 C–F；11-05 用户指出“算子好像没有在测量 pac”、不旋转 + 三轴也很强；11-06 起另开 waveform + envelope（Demodulation）线；CHB-MIT 分数审计 | 两条线分开；CHB-MIT 两套测试集不能混 | S-1105 · [PAC_PROBE.md](PAC_PROBE.md) · [CHBMIT_SCORE_AUDIT.md](CHBMIT_SCORE_AUDIT.md) |
| P6 PAC 对照实验 | 11-10 至 11-23 | 真实 EEG 的 PAC readout（含其他模型 40 格）、Erase、PAC-only Closure、特征增量、AAC 对照、主 checkpoint 确认；定下 motivation 链 | 本线只用两轴；TUEV 报 0.7134；弃用自然网格 | [audits/README][audits] · S-PAC |
| P7 AAC 四数据集与搬迁 | 11-24 至 12-01 | AAC 扩到 TUSZ、IIIC、ISRUC、CHB-MIT；checkout 搬到 `Projects/CFM4EEG` | PAC 在 5 个数据集里 4 个高于 AAC | [cfft-aac-control][aac] · [`a17ea85`][c-a17ea85] |
| P8 拆分与 ICML 目标 | 12-02 | 仓库拆成 `cfm-operator` 与 `demodulation`；三轴数字移出 PAC 稿；目标定为 ICML 2027；逻辑链审计 | 见 D-031、D-071 | [`d1d2034`][c-d1d2034] · [`3b4c92c`][c-3b4c92c] · [logic-chain-audit][logic] |
| P9 补对照与重新定位 | 12-02 至 12-07 | 5 s 窗口、三个不旋转对照、两轴 CHB-MIT readout、注入方式对照、原文基线数字 | 0.25 s 为主模型；定位改为“小而不弱 + PAC 可读 + 临床收益看任务” | [pac-window-5s][w5s] · [identity-controls][idc] · [injection-controls][inj] · [published-baselines][pub] |
| P10 特征先验研究 | 12-08 至 12-09 | 六类特征先预测、后注入小编码器验证；第 1 步完成并冻结预测，第 2 步提交 51 个任务 | 12-09 暂停，48 个任务撤掉 | [feature-priors-step1][fp1] · [`012f72c`][c-012f72c] |
| P11 回到 PAC 线 | 12-09 至 12-10 | 引用、数字、证明三项审计；稿件合成单一 `main.tex` 并同步 Overleaf；intro 加入 CFC prior | 见 D-073、D-065 | [`ae2a90c`][c-ae2a90c] · [`e1be485`][c-e1be485] · [`f29546e`][c-f29546e] |
| P12 PAC 成因：机制 × 来源 | 12-13 | 文献核实 PAC 的三类成因；提出机制（节律嵌套 / 波形 / 瞬态）× 来源（病理 / 正常 / 非脑）框架；特征全谱 readout | 三类不能混为一谈 | [pac-origins][origins] · [feature-profile][fprof] |
| P13 来源归因与机制格 | 12-13 至 12-14 | TUEV 来源归因、机制格、同类内替换 | 周期性放电的 δ→β PAC 较高，满足持续嵌套规则的单元少。检出范围见 [D-086](#d086) | [source-attribution][srcattr] · [mechanism-grid][mgrid] |
| P14 第二步：耦合选择 | 12-13 至 12-14 | 7 个训练臂（TUEV 4、TUSZ 3），方案先冻结 | TUEV 上没有伤害，T2 +0.032 不能归因；TUSZ 伪迹增强损失干净 PR-AUC 0.090（D-014）；此后一次只改一个部件（D-068） | [coupling-selection-plan][csplan] · [coupling-selection][csres] |
| P15 冻结附加试验与重新定框架 | 12-15 | T2 的两个部件冻结 T0 后逐个验证；论文和项目改为“形态先于嵌套”，模型改名 Couplet | T2 的 +0.032 未复现；只有强度的对齐标量等于功率对照；下一步是两个保留相位的形态算子和两个分析（D-078） | [frozen-addon][addon] · [1 背景与目标](1-motivation.md) |
| P16 形态算子检验与框架定稿 | 12-15 | 两个形态算子的分级检验；研究框架定稿（五环节、四个贡献）和用户的写作裁决 | 两个算子都不进模型；标题和框架保留；S1–S3 以后补（D-079） | [morphology-operators][morphops] · [1 背景与目标](1-motivation.md) |
| P17 v6 临床信号与表示 | 12-15 | 同窗配对、六任务图谱、睡眠检验、无监督分组和重复标注敏感性 | 放电富集在 IIIC 也可见。早期读出改善，类内持续性与召回差的关系未确定（D-086） | [J1–J4](3-experiments.md#j1) |
| P18 波形与空间对照 | 12-15 至 12-16 | 按空间分组比较放电与节律性 δ 活动，检查信号、token 和六分类错误 | 波形探针领先，最终输出落后。误判主要流向 Other/SZ，保留原训练目标（D-087） | [K1](3-experiments.md#k1) |
| P19 论文 v7 | 12-16 | 依照 D-087 将 IIIC 验证对照写入正文和附录 C，补入线性读出的公式与五张数据图 | 在相同标签上比较早期表示与最终决策。本轮未改变模型或增加实验 | [读图与复核](../papers/icml2027/README.md) |
| P20 论文 v8 | 12-16 | 以同一例 TUEV 尖波重画首图和方法图，把 IIIC 对照移至第 6 节 | 区分单个频带对的矩角、多个低频带合成的逐坐标旋转和全测试集的读出结果。沿用 D-087，未增加实验 | [首图](../papers/icml2027/figures/v8_couplet.pdf) · [读图与复核](../papers/icml2027/README.md) |
| P21 论文 v8.3 | 12-16 | 每项对比选一次训练，配对对照固定同一 seed。首图直接比较旋转前端与无旋转对照 | 发表值沿用各篇原始统计量。保留全部台账和预注册分析 | [D-088](#d088) |
| P22 下一阶段研究问题 | 12-16 | 让机制和来源分析提出可检验的模型改动，按问题选择 CFC 类型 | 确立研究要求，尚未选择新算子或启动实验 | [D-089](#d089) |
| P23 片段中心化检验 | 12-16 | IIIC 与 TUEV 先检验信号增量，再查冻结前端、token 和振幅对照 | 固定频带结果未迁移到指定学习频带对，保留局部矩 | [D-090](#d090) · [L1](3-experiments.md#l1) |
| P24 CFC 结构与下游任务 | 12-19 | 复核指标与来源，规划跨任务比较和模型改动 | 先校验结构量，候选数据与方法待验证。没有启动新实验 | [D-091](#d091) · [计划](5-progress.md#next-research) |
| P25 结构校准与任务选择 | 12-19 | 复核四项读数，在六库加入等维、时间、导联对照，另做 Siena 迁移 | 结构补充整窗 MI。同维包络也能改善预测。暂不按强度比筛库 | [D-092](#d092) · [L2](3-experiments.md#l2) |

---

## 2. 决策

### 2.1 模型与算子设计

**D-001 不放大模型，分类头用 mean pooling**（2026-08-25）· 有效
- 备选：更大的宽度 / 深度；其他分类头。
- 依据：[`15748ca`][c-15748ca] 记录“not scaling”和“the mean head”在临床语料下被复核并保留。
- 重开条件：在本线的两轴模型和现行配方上，同数据集、同 seed 的放大对照在至少两个临床数据集上更高。

**D-002 不做预训练，模型从头训练**（2026-09-01 定论，09-10 停止）· 有效
- 备选：自监督预训练（v2 / v3 目标、ptS 配方）；用我们的 tokenizer 重新预训练 CBraMod。
- 依据：[`139ffc5`][c-139ffc5]“No further pretraining experiments”；[`84fe86f`][c-84fe86f] ptS 行 3 胜 9 负；[`229eea7`][c-229eea7]“re-pretraining line fully stopped on instruction”。论文定位也写“不预训练”（D-072）。
- 重开条件：有新的预训练目标，并且在冻结 probe 之外的 finetune 上也赢从头训练；或投稿方向改为基础模型。

**D-003 16 个频带**（2026-09-12 至 09-14）· 有效
- 备选：8 频带（早期 Duplex 系列）、24 频带。
- 依据：[`e33763e`][c-e33763e] 因子分析后的设计含 16 bands；[`26e2423`][c-26e2423] 记录把 TUEV 验证峰值从第 0 个 epoch 移开的是 `n_bands=16`，24 频带又回到第 0 个 epoch。08-25 时 16 频带的收益还在 seed 波动之内（[`15748ca`][c-15748ca]）。
- 重开条件：现行配方下的同配置频带数对照（现有证据来自 9 月的旧配方）。

**D-004 主模型：两轴 CfFT，measured 全旋转，0.25 s 局部矩**（2026-09-17 训练；2026-12-03 确认为论文主模型）· 有效；12-15 起论文和文档里改称 Couplet（D-078）
- 内容：`tokenizer_mode: pac_interaction`、`pac_token_mode: measured`、`pac_patch_len: 50`；TUEV 上 1,224,486 参数（[MODEL.md](MODEL.md)）。
- 备选：CFC 谐波回归算子（D-005）、5 s 窗口（D-020）、AAC（D-011）、加法注入（D-012）。
- 依据：“我们还是用那个0.25s的”（用户，2026-12-03，S-OP）。
- 重开条件：见各备选条目。

**D-005 谐波回归 CFC 算子不作主模型，只作测量工具和一行消融**（2026-10 底试点终止；2026-12-03 随 D-004 确定）· 有效
- 备选与结果（TUEV，145，seed 0，对照 0.6932）：H1 reference 0.7040；H1/H2 rotation adapter 0.6126；direct（Candidate C）0.6601；residual 没有最终分数（[injection-ablation-audit][injaud]）。
- 依据：rotation-adapter 和 residual 两个试点在 [MODEL.md](MODEL.md) 标为 discontinued；H1 reference 与对照只差 +0.0108，单次训练。
- 重开条件：H1 reference 在第二个数据集或第二个 seed 上重复出优势。现有 CHB-MIT 记录是自然网格协议（D-041 已弃用），不能当证据。

**D-006 Z 称为“局部相位–幅度统计量”，不主张准确测量了 PAC**（2026-12-02 至 12-03）· 有效
- 依据：0.25 s 的 Z 区分合成的持续耦合与独立包络起伏，AUC 为 0.525 / 0.662 / 0.723（δ–β / θ–γ / α–γ），5 s 为 0.909 / 0.981 / 0.994（[pac-window-5s][w5s]）。用户问“我们现在能不能形成一个完整的故事”（2026-12-03，S-OP）后，主张收窄为“token 带上更多 PAC 信息”。
- 重开条件：换成长窗或多窗算子，并在合成测量上通过，才可以写“测量 PAC”。

### 2.2 耦合怎么进入 token

**D-010 旋转规则用 measured（用跨频 Z 的强度和方向对齐后旋转）**（2026-09 训练；2026-11-13 readout；2026-12-04 审计）· 有效
- 备选与结果（TUEV，9 月 MI210，seed 2）：measured 0.7134；identity（不旋转）0.6991；magnitude（只用强度、去掉边的角度）0.6618；own（用本频带相位）0.6005（[injection-ablation-audit][injaud]）。
- 重开条件：magnitude 或 own 在其他数据集上高于 measured。目前这两臂只有 TUEV seed 2。

**D-011 耦合量用 PAC，不用 AAC**（2026-11-22 提出对照；11-23、11-24 完成）· 有效，IIIC 是反例
- 依据：TUEV 同机同配方 PAC 0.6736、AAC 0.6421；四个数据集的配对里 TUSZ、ISRUC、CHB-MIT 上 PAC 更高，IIIC 上 AAC 更高（0.4665 对 0.4852）（[cfft-aac-control][aac]）。特征层面 Power + PAC 0.476、Power + AAC 0.453；只比 θ–γ 一组时 0.456 对 0.449（[pac-power-increment][ppi]）。机制上的理由：旋转需要角度，AAC 是实数相关，没有角度（S-OP，2026-12-04）。
- 用户要求：AAC 算子要和 PAC 对齐设计，否则差距说不清来自设计还是来自量本身（S-PAC，2026-11-22）。
- 重开条件：换成不需要角度的注入方式（例如 D-012 的加法）时，PAC 与 AAC 要在那种方式下重新比；现有结论只对旋转成立。

**D-012 加法注入（`relation_injection: add`）记为设计研究里的一行，不替换主模型**（2026-12-05 实现，12-07 出结果）· 有效，扩展未批
- 结果（TUEV，Torch A100，seed 2，各一次）：不旋转 0.6607；AAC 旋转 0.6420；PAC 旋转 0.6735；PAC 系数线性加到 token 0.7040（[injection-controls][inj]）。⚠️ 论文 `main.tex` 写的是 0.7041 / 0.6736 / 0.6608，[tuev-main-checkpoint][mainck] 和 [cfft-aac-control][aac] 把同一个 PAC 重训写成 0.6736，末位舍入不同。
- 论文措辞：直接加有利于预测，旋转有利于让 PAC 可读（S-OP，2026-12-09）。
- 未批：2026-12-07 提议把加法扩到 TUSZ、IIIC、ISRUC、CHB-MIT 并据此定主线，用户没有批准，转向了 D-074。
- 重开条件：需要“显式 PAC 提升临床分数”这条主张时，先做这四个数据集的加法对照；当时提的判断规则是 4 个里至少 3 个高于不注入。

**D-013 9 月的 fusion / hybrid / Duplex 等变体只作“试过的设计”，不作本线证据**（2026-12-04 审计；12-07 用户再次确认查过）· 有效
- 依据：这些变体多数是三轴编码器；两轴的几个频带数、配方或机器不同，不能和主模型直接比（[injection-ablation-audit][injaud]，[injection-inventory][injinv]）。用户：“我们要补一些把pac信息和aac信息注入到token里面的方法的ablation……这部分是要放进去的”（2026-12-04，S-OP）。
- 各变体的分数见第 3 节。
- 重开条件：在主模型的 16 频带两轴配方下重新实现某个变体并同机对照。

**D-014 第二步“耦合选择”：让训练区分不同机制和来源的耦合**（2026-12-13 提出并暂停，同日晚重启；12-14 方案冻结，同日出结果）· 有效：结果已出，没有哪个臂进入主模型；T2 的增益按 D-068 不能归因；12-15 起 T2 只在论文附录报告（D-078）
- 内容：TUEV 上 T0 对照、T1 频段对门控、T2 按机制分开（0.25 s + 5 s 双窗 + 宽带对齐通道）、T3 来源监督门控；TUSZ 上 S0 对照、S1 伪迹增强、S2 迁移门控。预测和评估方法事先写定（[coupling-selection-plan][csplan]，[`6a05738`][c-6a05738]）。
- 过程：“第二步可以多做尝试 写到文章或者附录里面”，随后“第二步等第一步结束了再说吧”；第一步出结果后“你继续推,然后在torch上面挂上实验”（用户，2026-12-13，S-OP）。
- 结果（每臂 seed 2 一次训练，Torch L40S；差值后是配对块 bootstrap 95% 区间；[coupling-selection][csres]，[`c006e31`][c-c006e31]，卡片 [3 实验 H1](3-experiments.md#h1)）：
  - TUEV κ：T0 0.6706；T2 0.7022（+0.0316，0.0009 至 0.0653）；T1 0.6669（−0.0037，−0.0328 至 0.0278）；T3 0.6839（+0.0133，−0.0172 至 0.0469）。预测 1（不比 T0 低超过 0.01）三个臂都成立，只有 T2 的区间分辨得出。
  - TUSZ 干净 PR-AUC：S0 0.6787；S1 0.5885（−0.0902，−0.1446 至 −0.0416）；S2 0.6556（−0.0231，−0.0435 至 −0.0030）。预测 3（不低超过 0.01）两个臂都不成立，S2 未分辨。
  - TUSZ 伪迹注入造成的 PR-AUC 下降：S0 0.0256；S1 0.0094（−0.0162，−0.0249 至 −0.0083）；S2 0.0221（−0.0034，−0.0079 至 0.0011）。预测 2（下降变小）成立，S2 未分辨。
- 结论：TUEV 上给模型区分手段没有伤害。T2 高 0.032，但它同时改了两个部件，不能归因，也不能说机制被分开了（D-068）。T1、T3 与参照的差在区间内。TUSZ 上 S1 换来的鲁棒性（0.016）远小于它在干净数据上的损失（0.090），注入后的测试集上也低于 S0（0.5791 对 0.6532）；S2 两个方向都变化很小。S1 和门控三臂移到第 3 节。
- 重开条件：T2 的两个部件按 D-068 逐个验证之后，才可以把其中任何一个写成机制分离的证据或放进主模型。S1：参照模型在某个任务上因伪迹有明显损失（这里只有 0.026），或有不含背景 EEG 的伪迹来源。

### 2.3 估计窗口

**D-020 主模型窗口 0.25 s；5 s 只作消融**（2026-12-02 批准实验，12-03 决定）· 有效
- 备选：5 s（`pac_patch_len: 1000`）；早先的 1 s / 多窗变体在三轴或旧配方上。
- 依据：5 s 让合成测量准很多（D-006），但 TUEV κ 0.6932 对 0.6964、balanced accuracy 0.6124 对 0.5885；CHB-MIT PR-AUC 0.6047 对 0.5829（[pac-window-5s][w5s]，各一次训练，seed 0，145）。
- 说明：D-014 的 T2 臂把 5 s 作为第二个窗口加回来，目的是区分持续与瞬态耦合，不是替换 0.25 s。T2 的 κ 0.7022 对参照 0.6706，但同时还加了宽带对齐，不能归到 5 s 窗口（D-068）。
- 重开条件：长窗在以持续耦合为主的任务（例如睡眠）上有临床增益。目前没有 ISRUC 的长窗结果（[pac-origins][origins]）。

### 2.4 编码器的轴

**D-030 本线所有实验都接两轴编码器；三轴属于 Demodulation 线，结果不混用**（2026-11-22 首次提出，12-02 定为规则）· 有效
- 内容：`freq_mixer: none`、`space_over_bands: true`（时间轴 + 电极×频带轴）。
- 依据：“我们pac那条线做的用的encoder都是双轴的版本 而demodulation都是三轴的 这两个的结果没发混用”（用户，2026-11-22，S-PAC）；“我们这个cfm operator这条线 所有的实验都是接两轴encoder的 三轴的隔壁线的”（用户，2026-12-02，S-OP）。
- 理由：“两轴不旋转足够差能和加入pac的版本拉开差距 而三轴只接一个最基本的waveform+envelope效果就很好了”（用户，2026-12-07，S-OP）。数据只部分支持：TUEV 上不旋转明显更低，IIIC 和 CHB-MIT 上不旋转更高（[identity-controls][idc]）。
- 重开条件：用户改变两条线的分工。

**D-031 PAC 稿里的 12 个三轴数字换成两轴结果或删除；摘要里的 CHB-MIT 0.727 撤掉**（2026-12-02）· 有效
- 依据：用户对该提议回复“同意”（2026-12-02，S-OP）；[`3b4c92c`][c-3b4c92c]；清单在 [three-axis-numbers.csv](../papers/pac/evidence/three-axis-numbers.csv)。两轴 CHB-MIT 最好是 0.6238（seed 2，[identity-controls][idc]）。
- 注意：`experiments/audits/` 里 11 月的 Erase、Closure 等记录的 CfFT CHB-MIT 行仍是三轴 + 自然网格，原样保留，不能引用（[audits/README][audits]）。
- 重开条件：无。

**D-032 不跑“CBraMod 用我们的配方”和“我们的模型换 CBraMod 分类头”两个归因实验**（2026-12-07）· 已放弃
- 依据：“这两个都不跑 我只想知道未来的方向”（用户，2026-12-07，S-OP）。
- 背景：CBraMod 的前端接我们的两轴编码器，TUEV κ 0.7381，高于 CfFT 前端同 seed 的 0.6846（[host-transfer-audit][host]，单次）。所以模型强不能归功于 tokenizer。
- 重开条件：论文要写清“小模型为什么够用”，或审稿人要求拆分编码器、分类头、配方的贡献。

### 2.5 数据集与协议

**D-040 语料收敛到临床数据集**（2026-08-25 至 08-30）· 有效
- 依据：[`15748ca`][c-15748ca] 把通用 EEG（BCI、FACED 等）移出选型依据；[`1a0f4f3`][c-1a0f4f3]、[`e196293`][c-e196293] 定 12 个语料，Mumtaz 因已饱和换成 TUAR。
- 重开条件：论文定位改为通用 EEG。

**D-041 CHB-MIT 只用 legacy enriched 协议（测试 17,386 窗口），自然网格（17,224 窗口）弃用**（2026-11-22）· 有效
- 依据：“chbmit那个新的自然网格被抛弃了 我们不用了”（用户，2026-11-22，S-PAC）。两套测试集是不同的任务：两轴 CfFT seed 0 在富集集上 0.6047，同一份预测在自然网格子集上 0.4038（[CHBMIT_SCORE_AUDIT.md](CHBMIT_SCORE_AUDIT.md)）。
- 后果：富集协议没有可比的原文数字，CHB-MIT 只能做同流程内的比较（D-042）。
- 重开条件：需要和别人发表的 CHB-MIT 数字直接比。那时应改用已发表的协议，而不是回到自然网格（Demodulation 线 2026-12-04 的做法，见记忆 `demod-stance-and-decisions`）。

**D-042 论文主表分两层**（2026-12-05 提出，12-06 用户在此基础上定 D-062）· 有效
- 内容：TUEV、TUAB、ISRUC 与原文报告的数字比（我们的预处理与 CBraMod 名义上同一协议）；TUSZ、IIIC、CHB-MIT 只在我们自己的流程内和复现基线比（[published-baselines][pub]，[comparability][comp]）。
- 依据：“我们很难和原文直接对比 因为我们数据集预处理的方法和它们有的也不一样”（用户，2026-12-05，S-OP）；逐项核对后前三个数据集协议可对上，后三个不行。
- 取代：2026-11-24 的“四个主数据集”建议（TUEV、TUSZ、IIIC、ISRUC）。用户当时说“找四个吧”，标准是 PAC 临床先验加数据集认可度（S-PAC），没有找到对那份名单的明确确认。推断。
- 重开条件：TUSZ 或 IIIC 出现可对齐的公开协议。

**D-043 TUEV 用 shared16 队列（16 导联双极，测试 29,421 窗口）**（2026-10-26 前后）· 有效，决定时间为推断
- 依据：[`b671649`][c-b671649] 区分 shared16 与 native23；所有审计都注明 shared16（例如 [tuev-main-checkpoint][mainck]）。
- 重开条件：无。和其他队列的数字比较前先核对窗口数。

### 2.6 基线与比较

**D-050 Torch 上的新训练只和 Torch 上同配置的 PAC 重训比，不和 0.7134 比**（2026-11-23）· 有效
- 依据：同一配置在 Torch A100 上重训是 0.6736；代码和数据已确认相同，差别来自训练过程（[tuev-main-checkpoint][mainck]）。
- 重开条件：无。

**D-051 不处理 AMD 与 NVIDIA 的差别：新实验直接和已有记录配对，不为此重跑；记录里照实写硬件**（2026-11-24，12-03 重申）· 有效
- 依据：“不用管amd和nvidia的区别”（用户，2026-12-03，S-OP）。
- 重开条件：用户改口。跨硬件的差值在审计里已标注（[identity-controls][idc]）。

**D-052 不写“超过所有基线”或 SOTA；基线引原文数字，并附“复现对原文”的对照表**（2026-12-05）· 有效
- 依据：“你不能凭记忆 该查就去查”（用户，2026-12-05，S-OP）；原文数字当天逐表抄录（[published-baselines][pub]）；复现基线偏低的情况见 [comparability][comp]。CfFT 在 TUEV 的 balanced accuracy 和 TUAB 上不占优。
- 重开条件：无。

**D-053 “最强基线”的选法：正式配置、至少 3 个 seed、取均值最高者**（2026-11-24）· 有效
- 依据：[cfft-aac-control][aac] 的说明段；用户要求 AAC 也要和最强基线比（2026-11-24，S-CFM）。
- 重开条件：无。

**D-054 IIIC 上旧的频带混合变体（Quad-Range、Quad16、Duplex-A128）不当作两轴结果报告**（2026-11-25）· 有效
- 依据：它们是另一种编码器；两轴 CfFT 在 IIIC 上是 0.4665（seed 0，[identity-controls][idc]）。
- 重开条件：无。

### 2.7 评估与统计约定

**D-060 TUEV 主模型统一报 seed 2 的 checkpoint：κ 0.7134**（2026-11-23）· 有效
- 依据：“以后我们就用这个0.71的checkpoint代表我们主模型在tuev上面的表现”（用户，2026-11-23，S-PAC）。seed 2 的验证集 κ 也是三个 seed 里最高的；三 seed 均值 0.6988 ± 0.0144（[tuev-main-checkpoint][mainck]）。
- 重开条件：无。

**D-061 单 seed 政策：不补 seed，不把单 seed 列为待办**（2026-09-18 起；11-22、12-02 重申）· 有效
- 依据：“seed的事情你不用管”（用户，2026-12-02，S-OP）；IIIC 补 seed 的提议得到“先不跑”（2026-11-25，S-CFM）；更早的规则在 `~/.claude/projects/-Users-mr-z/memory/paclock-seed-policy.md`。
- 约束：每个数字仍照实标明是单次还是均值。
- 重开条件：用户明确要求多 seed。

**D-062 论文报最好的单次运行，不报多 seed 均值**（2026-12-06）· 有效
- 依据：“先都不考虑多seed 就用单seed的最高值”（用户，2026-12-06，S-OP）。
- 约束：表里标“single run”，附录列出其余 seed，不称为均值（[PLAN.md](../papers/icml2027/PLAN.md) C5）。
- 取代：同日“TUEV 用三 seed 均值 0.699”的提议。
- 重开条件：投稿要求或审稿意见要求均值。

**D-063 Erase 不用来主张“模型在用 PAC”**（2026-12-03，协调者提出，用户未反对）· 有效
- 依据：TUEV 上 CfFT encoder 擦除 PAC 后 κ 0.4629，擦除打乱目标后 0.4711，原始 0.6932（[cfc-erase][erase]）。两者几乎一样，下降不能归因于 PAC。
- 重开条件：有能把 PAC 擦除和打乱目标擦除分开的方法。

**D-064 “真实耦合减打乱耦合”不用于来源归因**（2026-12-13）· 有效
- 依据：按预先写定的规则，六类全部判为“用了 PAC”，规则分不出来源；打乱后 κ 从 0.685 / 0.713 掉到 0.173 / 0.182（[source-attribution][srcattr]）。同类内替换只恢复到 0.245 / 0.253（[mechanism-grid][mgrid]）。换入的耦合是模型训练时没见过的输入。
- 重开条件：有在训练分布内的干预方式。

**D-065 论文里的数字全部写死在单一 `main.tex` 里，不由脚本从别处抓取**（2026-12-10）· 有效
- 依据：“结构单一 所有的数据填到一个latex脚本里面”（用户，2026-12-10，S-OP）；[`e1be485`][c-e1be485]。
- 重开条件：无。

**D-066 反直觉的结果正文可以不展开，但放进附录、中性陈述，不删**（2026-12-04）· 有效
- 依据：用户表示一些反直觉的现象可以不处理（2026-12-04，S-OP）；协调者的处理是“不能删，也不能写反”，用户没有反对。包括 CHB-MIT 上不旋转更高、CBraMod 前端 0.7381、Erase 对照。后半句为推断。
- 重开条件：无。

**D-067 分析类实验先冻结方案再看测试数据**（2026-12-08 起）· 有效，属协调者的做法，用户批准了各次设计
- 实例：[feature-priors-predictions][fpp]（[`012f72c`][c-012f72c]）、[feature-profile 预注册][fpre]、[source-attribution-plan][saplan]、[mechanism-grid-plan][mgplan]、[coupling-selection-plan][csplan]。
- 重开条件：无。

**D-068 机制分离的验证规则：一次只改一个部件，每个部件过三项检查才可以说分开了机制**（2026-12-14）· 有效
- 起因：D-014 的 T2 同时改了两样东西：5 s 第二 PAC 窗口（经一个初值为“只通过 0.25 s 窗口”的投影混合）和宽带对齐标量。它的 +0.032 κ（0.0009 至 0.0653，单次训练）不能归到其中任何一个，也不是机制被分开的证据（[coupling-selection][csres]）。
- 规则（用户决定，2026-12-14，由协调者转达）：
  - 一次改动只加一个部件。每个部件对应一条我们能测的机制轴：持续性（持续对瞬态）、宽带对齐。
  - 声称“分开了机制”之前，该部件要过三项检查：（1）在合成信号上它只对自己的机制有响应；（2）在训练好的模型里对该部件做干预，只影响它的机制（双重分离）；（3）下游增益符合事先写下的预测模式。
- 约束：三项没有全过之前，只报分数，不写机制解释。T2 的现有结果按此处理。
- 重开条件：不适用（方法规则）。

### 2.8 研究方向与叙事

**D-070 Motivation 链：CFC 被依赖最重而编码最弱 → 现有 tokenizer 隐式处理 → 显式编码 → 选 PAC**（2026-11-22 至 11-23）· 被取代：12-13 起由 D-075 补充，12-15 起并入 D-078 的框架（前两环保留为问题陈述）
- 依据：用户口述的逻辑链和研究问题“explicitly encode……能不能提升这个模型在跨频段学习里面的表现”（2026-11-22，S-PAC）；Tang et al.（arXiv:2605.11410v2）的核对见 [logic-chain-audit][logic]。
- 重开条件：Tang 的结论被更新或被反驳。

**D-071 两条线分开：本工作区只做 CFM operator；仓库拆成两个；论文目标 ICML 2027**（2026-12-02）· 有效
- 依据：“以后我们这里只关注cfm operator这条线 demodulation交给另一个工作区”；“我们论文是要aim icml”（用户，2026-12-02，S-OP）。拆分记录在 `.local/workspace/maintenance/repo-split-20261202/`；[`d1d2034`][c-d1d2034]。远端：本线 `Joni-z/CFM4EEG`，另一条线 `Joni-z/Demodulation`。
- 截止：摘要 2027-01-14，全文 2027-01-22（AOE）。
- 重开条件：用户改变分工或投稿目标。

**D-072 论文定位：小而不弱；旋转让 PAC 可读；临床收益取决于任务和编码器；注入方式的设计研究**（2026-12-05 提出，12-06 用户在此基础上继续）· 被取代：12-13 起叙事由 D-075 调整，12-15 起由 D-078 取代（四点改作支撑证据）
- 不写：“超过所有基线”“PAC 提升临床表现”（[PLAN.md](../papers/icml2027/PLAN.md)）。
- 依据：“pac这条线必须推下去 推出来一篇文章”（用户，2026-12-05，S-OP）。旋转减不旋转：TUEV +0.0682 / +0.0143，TUSZ +0.0054，ISRUC +0.0100，IIIC −0.0266，CHB-MIT −0.0599 / −0.0266（[identity-controls][idc]）。
- 重开条件：D-012 的扩展或 D-014 给出跨数据集一致的临床增益，才可以写“显式耦合提升预测”。

**D-073 回到 PAC 线，先把稿子审计到可以挂 arXiv**（2026-12-09）· 有效；是否已挂出未核实
- 依据：“我现在一周就要把这个paper挂出来……就回到pac那条线吧”（用户，2026-12-09，S-OP）；三项审计和修订见 [fix-log][fixlog]、[`ae2a90c`][c-ae2a90c]。
- 未核实：仓库里没有 arXiv 编号；[5 进度](5-progress.md) 仍把作者信息列为待定。
- 重开条件：不适用。

**D-074 特征先验研究（六类特征先预测、后注入验证）暂停**（2026-12-08 启动，12-09 暂停）· 已放弃（暂停）
- 启动理由：“你不觉得我们这个东西太窄了吗”；编码器本身强，会掩盖 tokenizer 的效果（用户，2026-12-08，S-OP）。
- 做到哪：第 1 步完成，四个数据集的预测都是时频类最优（[feature-priors-step1][fp1]）；第 2 步提交 51 个任务，完成 3 个，其余 48 个按“撤掉吧”（用户，2026-12-09，S-OP）撤销。完成的 3 个没有导入台账。
- 留下的东西：63 个特征的实现被 [feature-profile][fprof] 复用；六类增量表进了论文附录（[`51b8e3d`][c-51b8e3d]）。跨频类在 TUEV 上相对细频谱基线几乎不加分（−0.0069），在 IIIC 上 +0.0567（[feature-priors-step1][fp1]）。
- 重开条件：论文主线改成“哪种先验对哪个任务有用”，并且有时间跑完 51 个任务。重开时预测文件不能改（SHA-256 记录在 [feature-priors-step1][fp1]）。

**D-075 PAC 按“机制 × 来源”拆开讲，不混为一谈**（2026-12-13）· 有效；定位一句 12-15 起由 D-078 取代（“跨频相位结构”改为“形态先于嵌套”），机制 × 来源的表保留
- 内容：机制三行（节律嵌套、非正弦波形、尖锐瞬态），来源三列（病理、正常脑活动、非脑）。定位从“生理耦合先验”改为“跨频相位结构”（[pac-origins][origins]）。
- 依据：“如果我们把这三个混为一谈 是没法自圆其说的 这样的novelty太窄 我们说不清楚的”（用户，2026-12-13，S-OP）。协调者原先建议不在这篇论文里做，被用户否定。
- 重开条件：无。

**D-076 第一步先做评估层面的拆分（来源归因 + 机制格），第二步再改模型**（2026-12-13）· 有效，第一步已完成
- 依据：“可以 先做第一步”（用户，2026-12-13，S-OP）。
- 结果：原始 EEG 里 δ→β 的 PAC 相对背景 GPED 4.37 倍、PLED 1.89 倍，EYEM 1.15、ARTF 0.98（[source-attribution][srcattr]）；δ→β 的耦合单元只有 0.1% 落在节律嵌套行，69.5% 不属于三行中的任何一行（[mechanism-grid][mgrid]）。
- 约束：不声称测到的是节律嵌套耦合。
- 重开条件：不适用。

**D-077 不写“永远去掉非脑那一列”，写“按任务处理”**（2026-12-13）· 有效，推断
- 依据：TUEV 里眼动和伪迹本身是要识别的类别；纯病理任务上才可能是捷径（协调者的回答，用户随后在此基础上推进，S-OP 2026-12-13）。方案里 TUEV 臂不压制任何来源，TUSZ 臂才做伪迹鲁棒性（[coupling-selection-plan][csplan]）。
- D-014 的 TUSZ 结果（2026-12-14）：参照模型在伪迹注入下只损失 0.026 PR-AUC；伪迹增强把它减到 0.009，但干净 PR-AUC 低 0.090；冻结的来源门变化很小（[coupling-selection][csres]）。没有支持在 TUSZ 上压制非脑耦合，“按任务处理”的写法不变。
- 重开条件：有任务上参照模型因非脑耦合有明显损失。

**D-078 论文和项目改为“形态先于嵌套”的框架；模型改名 Couplet；下一步是两个形态算子和两个分析**（2026-12-15）· 有效（标题、框架方向、改名、T2 和冻结附加试验的处理）；“下一步实验”和框架的重开条件 12-15 起由 D-079 取代

> 下列框架记录当时的设想。有关信号成因和模型使用方式的解释以 [D-086](#d086) 为准。9 月已训练主模型（D-004），12 月的分析用于解释和检验设计，见[设计证据](1-motivation.md#design-evidence)。

- 框架：神经科学把非正弦波形造成的 PAC 当作假耦合（Kramer, Tort and Kopell 2008；Aru et al. 2015；Cole and Voytek 2017）。在临床头皮 EEG 里，这种形态驱动的耦合就是诊断信号：尖锐、常周期性重复的放电处的跨频段相位对齐。只保留各频段功率的 tokenizer 把它丢了。重点从“一个新 tokenizer”移到机制探索，给 EEG 基础模型领域关于 CFC 和跨频段关系的结论，最后给出由此推出的模型。叙事见 [1 背景与目标](1-motivation.md)。
- 标题：*Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*。
- 改名：模型在论文和项目文档里由 CfFT 改称 **Couplet**。代码标识符、配置、运行名、台账和 `paclock_bench` 包名不改；已写成的审计和实验卡片不改，其中的 CfFT 即 Couplet 的核心（对应关系见 [2 方法与数据](2-method-data.md) A1）。
- T2 移到论文附录：T2（5 s 第二窗口 + 宽带对齐标量）退出摘要和正文，和其他耦合选择臂一起只在附录报告（D-014）。
- 冻结附加试验不进论文：记录留在仓库（[frozen-addon][addon]，卡片 [3 实验 H2](3-experiments.md#h2)）。它支持“保留相位”：只有强度的宽带对齐标量和它的功率对照相同（κ 0.6758 对 0.6759）；5 s 窗口 κ 比 T0 高 0.018（−0.001 至 +0.041），没有分辨出来。T2 的 +0.032 没有复现，两个部件都不进主模型。
- 下一步实验（写成时都未开始；被 D-079 取代：两个算子已做完分级检验，不进模型；睡眠对照改为 S2，基础模型探测改为可选的 S4）：
  - 两个形态算子：多频段相位一致性，作为复数形状码写进 token，不压成只有强度的标量；重复算子，把一个 patch 的跨频相位模式和前后几秒内相邻 patch 的比较，针对 GPED、PLED 这类周期性放电。定义见 [2 方法与数据](2-method-data.md) A9。一次只加一个，对照是相位打乱版，在 TUEV、IIIC、TUSZ 上测（沿用 D-068、D-067）。
  - 两个分析：在睡眠数据上跑同一张机制图（预期有慢波–纺锤波嵌套）；在预训练基础模型（LaBraM、CBraMod）里按机制 × 来源做读出。
- 依据：用户决定，2026-12-15，由协调者在任务说明里转达，没有核对会话原文。数据上的依据：18 维 PAC 单独 κ 0.344，加到功率上 +0.102，高于 AAC（[特征增量][ppi]）；δ→β PAC 相对背景 GPED 4.37 倍、PLED 1.89 倍，EYEM 1.15、ARTF 0.98（[source-attribution][srcattr]）；δ→β 耦合单元 0.1% 在嵌套行，病理单元 83.5% 不属于三行（[mechanism-grid][mgrid]）。
- 取代：D-072 的论文定位（“小而不弱”等四点改为支撑证据，不再是主线）；D-070 的 motivation 链和 D-075 的“跨频相位结构”定位并入本条的框架（机制 × 来源的表保留）。D-004、D-006、D-010、D-011、D-020 的内容不变，只是模型改称 Couplet。
- 不写：tokenizer 分开了机制或来源；旋转普遍提升临床预测；模型把耦合当作诊断信息用（超出依赖测试所显示的部分）。
- 重开条件：
  - 框架：睡眠或其他数据集的机制图显示临床标签主要靠嵌套型耦合；或两个形态算子都不高于自己的相位打乱对照，这时回到 D-072 的定位。（后半句已由 D-079 处理：算子未通过，标题和框架保留，不回到 D-072。）
  - 改名：用户另定名字。
  - T2 回到正文：按 D-068 逐个验证后有部件通过三项检查。
  - 冻结附加试验进论文：需要它来支撑“保留相位”的论证时。

**D-079 研究框架定稿：五环节主线、四个贡献；用户 12-15 的写作裁决；两个形态算子退出模型；D-078 的重开条件了结**（2026-12-15）· 有效。S1–S3 已完成，检测率与重复描述量的最新解释见 D-086。
- 框架：主线五个环节，① 存在与分布、② 拆解（来源 × 机制 × 耦合类型）、③ 表示、④ 设计、⑤ 模型与基准；四个贡献，测量、表示、设计、使用。全文见 [1 背景与目标](1-motivation.md)。定稿以后补充分析和改稿只往里填内容，不改主线；框架之外的新想法先记在本页，不直接进论文。
- 用户裁决（覆盖框架里与之冲突的写法）：
  - 窗口：0.25 s 是消融选出来的。写“消融选出 0.25 s；更长的窗口测量更准，但不提升分类”（TUEV：5 s 0.6964 对 0.6932；1 s 0.7062 对 0.7134）。正文不讨论持续时间和窗口长度的关系。
  - 来源：叙事里不提伪迹增强。只用一句话：“不按来源筛选耦合；学到的来源门控和频段对门控没有带来增益”（T1、T3）。不写“各来源特征相同”。
  - 基础模型：只用相对的说法。预训练 LaBraM、CBraMod 的 tokenizer 读得更差（0.083 / 0.151），Couplet 读得更好（0.391–0.444），编码器到深层才提高；不写“读不出”“不会读”。
  - 反直觉结果不进正文叙述，只在附录完整表格里如实列出、不加评论：不旋转 0.6991；加法注入 0.7041 高于旋转；CBraMod 前端 0.7381；IIIC 和 CHB-MIT 上旋转为负；只用强度时可读性更高、分数却更低；TUEV 的平衡准确率和 TUAB。正文仍然不能出现与记录矛盾的句子，例如不能说“旋转是最好的注入方式”。
  - 其余：标题保留 *Morphology over Nesting*；6 个主数据集（TUEV、TUAB、TUSZ、IIIC、CHB-MIT 富集协议、ISRUC）；主模型用旋转；现在就用现有证据把论文全部写完，正文不留 pending；作者暂时匿名。
- 形态算子退出模型：两个算子都没有通过分级检验（[报告][morphops]，卡片 [3 实验 H3](3-experiments.md#h3)）。
  - 一致性算子：合成检验 AUC 0.443 和 0.531，判据 0.90，没有通过。原因是慢频段滤波器重叠。复数形状码没有单独测过。只在附录写诊断。
  - 重复算子通过合成检验（0.950、0.980）。相对冻结表示加相位打乱描述量，TUEV −0.0064（−0.0418 至 +0.0074），IIIC +0.0015（+0.0002 至 +0.0035）。IIIC 冻结附加训练验证 κ 最好 0.5386，参照 0.5388。原先关于编码器已学会重复的解释已由 [D-086](#d086) 修正。
  - Couplet 即原来的核心（[2 方法与数据](2-method-data.md) A2–A3），没有别的部件。默认关闭的重复写入留在 `paclock_bench`。
- D-078 关于两个形态算子的重开条件已处理。用户看过结果后决定保留“形态先于嵌套”的标题和框架。重复描述量单独读出 GPED、PLED、LPD、GPD 的 AUC 为 0.84、0.88、0.80、0.91。此前对嵌套比例的上界解释已由 [D-086](#d086) 取代。
- 当时安排的 S1 六任务图谱、S2 ISRUC 睡眠对照和 S3 无监督聚类均已完成。基础模型的机制与来源分层探测为可选的 S4。
- 依据：用户决定，2026-12-15，由协调者在任务说明里转达，没有核对会话原文。框架和证据图在本机 `.local/workspace/maintenance/research-framework-20261215/`（`framework.md` 第 11 节是裁决，`evidence-map.md` 是数字出处）。
- 取代：D-078 的“下一步实验”和框架重开条件的后半句；D-072 的“小而不弱”四点继续作为支撑证据。D-004、D-020 的内容不变。
- 重开条件：
  - 框架和标题的重开条件为 S2 或其他数据集的机制图显示临床标签主要靠嵌套型耦合。S2 的检出率受事件稀疏度影响，不能据此推断睡眠中的生理占比（D-086）。
  - 算子进模型：带算子从头训练在 TUEV 或 IIIC 上高于同环境参照和相位打乱对照；或一致性在更长窗口、不重叠频带上重新定义后通过合成检验。
  - 写作裁决、数据集数量、注入形式、作者：用户另定。

<a id="d086"></a>
**D-086 补充分析完成，限定形态与嵌套的解释范围**（2026-12-15）· 研究记录

- 用户授权在十小时预算内调度 worker 完成论文补充分析。沿用 D-079 的标题、模型、四个贡献和五个环节。P0 与 S1–S3 的对应方案及结果见 [J1–J4](3-experiments.md#j1)。训练线性探针和无监督聚类，没有新增神经网络训练。以下为依据新结果作出的论文解释。
- [S1](../experiments/audits/v6-atlas.md) 显示 TUEV 和 IIIC 的周期性放电均有 δ→β 富集。保留原始标注计分，同时报告 TUEV 按波形等权时相对背景从 3.117 倍变为 1.999 倍。整窗 PAC 的探针增量与局部旋转的分类收益使用不同对照。
- [S2](../experiments/audits/v6-sleep.md) 检出连续和反复调制的能力高于稀疏调制。D-079 对睡眠结果的预想不能用来推算真实嵌套的比例。论文给出相应门限下的候选比例、合成检出率和阶段对比。标题中的形态优先指保留波形相关相位关系的设计动机。[S3](../experiments/audits/v6-cluster.md) 的分组限于描述测得的特征。
- [P0](../experiments/audits/v6-bridge.md) 的四个类内斜率区间都跨零。[波形等权复核](../experiments/audits/v6-readout-sensitivity.md)显示 token 读出改善，分类 κ 区间跨零。正文将信号、读出和分类分开。没有引入新的形态算子。
- **修正 D-079 对重复算子的解释。** H3 的 −0.0064、+0.0015 是相对打乱描述量的差。相对仅用冻结表示的差为 −0.0036、+0.0012，两个区间都跨零，见[原报告 G1](../experiments/audits/morphology-operators-20261215.md)。不能据此证明编码器已经学会全部重复信息。

<a id="d087"></a>

**D-087 用 IIIC 区分波形类别和空间分布，判断是否值得修改训练目标**（2026-12-15 至 16）· 保留原训练目标

- **由来。** [来源分析](3-experiments.md#g1)找到了放电与背景之间的差异。[J1](3-experiments.md#j1) 尚不能确定同一放电类内耦合越持续，旋转带来的召回增量是否越大。[J2 的四类结果](3-experiments.md#iiic-patterns)提示可以换一个角度来检验。当两类事件都重复出现时，旋转是否有助于区分周期性放电与节律性 δ 活动？
- **判别方法。** 固定偏侧或广泛这一项标签属性，分别比较 LPD 与 LRDA、GPD 与 GRDA。再固定波形类别，比较 LPD 与 GPD、LRDA 与 GRDA。两种方向都检查，避免把空间差异当成形态优势。保留 D-068 对生理机制解释的限制。
- **保留当前结构。** 如果 token 读出和六分类输出在两组形态比较中均有优势，记录哪些误判减少了。如果只看到整窗 MI 的增量，先查它与局部表示之间的差异。如果区间过宽或两组方向相反，结论暂时未定。这三种情况都不足以支持新增辅助头。
- **考虑原型的条件。** 若控制频谱和左右功率后，两组早期 token 的读出优势同向、平均差的配对区间高于零，同权重旋转前后检查也支持该方向，但六分类输出未保留优势，且同分布两种形态互误是主要错误，才考虑训练期形态辅助头。它只用现有四类标签，推理时移除。该提案与 H1 的来源门控、H3 的手工重复描述量分别检验不同问题。
- **进入主模型的证据要求。** 建议后续用相同硬件和配方，交叉比较旋转开关与辅助头开关。两种前端同样受益时只支持辅助监督。还需检查六分类 κ 和空间区分是否受损。当前仍按 D-004、D-079 和 D-086 执行。比较方法和原型条件已在[首次回放前固定](../experiments/audits/iiic-shape-plan-20261215.md)。
- **12 月 16 日判定。** [K1](3-experiments.md#k1) 的波形 token 探针优势为 +0.0603，同权重检查为 +0.0585，最终分数为 −0.0158。[重抽探针训练样本](../experiments/audits/iiic-shape/stats-appendix.md#refits)后，读出差的 95% 区间为 [+0.0363, +0.0907]。读出和输出条件均满足。按四个重点真类等权，旋转模型只错波形的比例为 5.57%，低于只错空间的 7.62% 和判成 Other/SZ 的 23.08%。误判条件未满足，暂不实现或训练辅助头。保留 v6 及现有训练目标。
- **重开条件。** 在可比训练条件下再次观察到早期波形读出优势、最终排序无优势，且同分布波形互误占主要错误时再评估。当前优先查明偏侧两类被判为 Other、SZ 和广泛型的差异能否在匹配训练中重现。

<a id="d088"></a>

**D-088 每项比较只展示一次训练**（2026-12-16）· 有效

- 用户要求正文和附录统一单 seed，有多次运行时取高分。论文将高分具体定为合格运行中既有验证指标最高，测试指标随选定的运行一并报告。此展示规则在实验后确定。
- 先在各臂共有的 seed 中选旋转模型，再固定该 seed 查对照。若实验只保存了一组配对，沿用该组。不同研究的固定检查点各自保留。其他论文的汇总值按原文标明。
- [选择索引](../papers/icml2027/evidence/single-runs.csv)记录候选 ID、验证指标和测试值。[复核脚本](../papers/icml2027/evidence/single_runs.py)核对表格，保留原始台账。TUEV 主模型用 seed 2，富集 CHB-MIT 主模型用 seed 0。复现对比中 REVE 在这两项的入选运行高于 Couplet。
- [完整特征审计](../experiments/audits/feature-profile-tuev-20261213.md)仍保留全部训练结果。单次比较里的区间描述重采样窗口或块的变动，训练间差异查原始审计。若更换候选范围、配对条件或报告方式，重新核对图表和结论。

<a id="d089"></a>

**D-089 机制与来源研究须直接指导方法设计，按问题选择跨频关系**（2026-12-16，用户在项目讨论中明确）· 研究方向有效，方法待验证

- **目的。** 把 PAC 作为一组通用特征做读出或增量比较，只回答了起点问题。下一阶段要说明哪些事件具有哪种跨频结构，现有方法如何处理它，因而应改变哪个计算，以及改动应在哪些条件下奏效。允许研究其他 CFC，各自要有可检验的作用。
- **证据要求。** 先写出支持和推翻假设的结果。用来源标签选比较组，用机制假设选干预和对照。分别报告信号关联、表示和任务收益。受控改变模型计算可检验它对模型行为的影响，不能据此推断脑内生理因果。
- **当前依据。** [G2](3-experiments.md#g2)、[J4](3-experiments.md#j4) 提供时间结构线索，[J2](3-experiments.md#iiic-patterns) 和 [K1](3-experiments.md#k1) 给出控制空间分布的波形问题。[H1](3-experiments.md#h1) 到 [H3](3-experiments.md#h3) 未确立可加入主模型的新部件。通用的逐层读出与分类校准可辅助定位问题。
- **方法选择条件。** [片段中心化对照](1-motivation.md#cfc-hypothesis)是候选。若简单包络、等维 AAC 或破坏配对的对照就能解释增量，放弃其相位特异性解释。选择方法前应重新检查预测是否成立、任务代价和替代解释。现阶段沿用 D-004、D-087。D-079 和 D-088 对已有稿件的约定不变。

<a id="d090"></a>

**D-090 保留 0.25 秒片段内中心化，暂缓把整窗均值引入旋转**（2026-12-16，执行 D-089 首轮筛查）· 有效

- **决策依据。** [L1](3-experiments.md#l1) 先检验快波增强的片段与慢波相位的配对。固定频带下，真实相位相对打乱提高 IIIC 平均波形 AUROC 0.0098，相对等维 AAC 的差为 +0.0011 [−0.0046, 0.0074]。换成指定的学习频带对，相位相对打乱为 −0.0003。两处均未达到[事前条件](../experiments/audits/cfc-centering-plan-20261216.md#estimation-and-decision-before-new-training)。TUEV 的三项比较方向不一。
- **范围。** 保留现有局部矩和两轴编码器。没有实施整窗均值的端到端旋转或评估新模型的六分类效果。[滤波器互换、token 增量和分类分数](../experiments/audits/cfc-centering/analysis-report.md#post-hoc-iiic-diagnostics)以及 [AAC 对照](../experiments/audits/cfc-centering-aac-20261216.md)是事后分析。它们可以提出新假设，不能改变首轮判据。未改变 D-087 的形态辅助头决定。
- **重开条件。** 若要重提这一相位改动，先明确适用的慢波滤波方式，在独立数据上用事先固定的比较复核两个波形组、相位与 AAC 的差异和向模型前端的迁移。通过后再固定配对训练方案。其他跨频关系按 D-089 另立假设，明确在哪些事件、哪些对照下应该产生什么差异。

<a id="d091"></a>

**D-091 从结构测量走到下游方法**（2026-12-19，用户在项目讨论中提出）· 方向有效，前三步执行见 [D-092](#d092)，模型改动仍为提案

- **顺序。** 先核对 PAC 的四个结构量，再检验哪些结构值得在其他 CFC 和不同任务中保留。选库同时考虑已有基准、标签、患者独立性及开发集表现。该阶段只汇报计划。后续执行见 [D-092](#d092)。
- **依据。** [G2](3-experiments.md#g2) 的合成召回取决于 MI 门槛，[J4](3-experiments.md#j4) 的聚类没有检验四项特征在 [J2](3-experiments.md#j2) 频谱和 MI 之外的增量。[L1](3-experiments.md#l1) 的同导联同步 AAC 仍是候选，移入本轮对照。保留 D-087、D-089 和 D-090 的方法边界。
- **取舍与重开条件。** 比值用于提出库内预测。若它能在未参与选规则的患者或队列中预报同一任务、同一频带的增量，再讨论用它筛库。若具体结构在有效的同维对照和冻结表示之上仍有增量，再对原 Couplet 做单处配对改动。若效果能由频谱、单带包络、缺失或打乱顺序解释，收回对应的结构解释，保留原模型。

<a id="d092"></a>

**D-092 完成前三步，保留原 Couplet**（2026-12-19，用户授权“前三步直接拿去干”）· 执行范围有效，后续优先级为建议

- **结果。** [L2](3-experiments.md#l2) 复核了四个连续描述量、AAC 和相位锁定。N 对双峰调制会漏检，R 对连续增强也会响应。六库验证点估计均支持 PBHR 补充频谱和 MI，尚无相对同维单带包络的明确优势。
- **选库。** 强度比描述标签差异。六库中按它预测同一频带、同一标签对的验证增量，秩相关为 −0.029。保留六库与全部对照。建议以 TUSZ 研究发作时间结构，Siena 作跨中心复核，TUEV、IIIC 继续解释放电。HMS 独立性待查。未更改正式基准。
- **方法条件。** TUSZ 七个间隔保留位置相对同窗乱序有小幅验证增量，单个峰未带来稳定改善。下一步建议在相同维数、相同滞后和相同归一化下对照纯 β 包络，再查冻结 token 之外的增量。若仅包络足够，收回跨频解释。若独立患者复核支持该结构，再讨论时间注意力。第四步、论文和正式训练均未启动。

<a id="d093"></a>

**D-093 先把跨频关系本身研究清楚，再从中挑方法要用的部分**（2026-12-21，用户提出）· 有效，实验进行中

- **要求。** 用户把范围从 PAC 扩到 PAC、AAC、PPC、PFC 及跨导联关系，要求先形成一套评测框架并做完。预测价值的结果“不一定都要体现在下游的 method 里面”，最后可能只用其中一两种关系的几个特征。具体研究与 worker 一起做。
- **做法。** [图谱方案](../experiments/audits/cfc-atlas-20261221/plan.md)把每种关系写成慢带属性与快带属性的归一化相关，用同一套换位对照、同一条单带基线、同一把以 bit 计的量尺比较。旧的 P、R 推广到所有关系，B、H 只对 PAC 有定义，不再作为通用维度。
- **与旧决策的关系。** 接替 [D-092](#d092) 建议的“先比较七个滞后”，该比较并入 E4，包络滞后曲线已放进基线。D-004、D-087、D-090 对现有 Couplet 的约定不变，本轮不训练新网络。
- **重开条件。** 若合成校准显示某类读数无法区分自己的机制，该类结论降级，不据此选方法。

### 2.9 算力与基础设施

**D-080 145 只用 GPU 4–7，不终止任何任务**（长期规则；2026-12-13 查明原因）· 有效
- 2026-12-15 用户在本轮允许使用 4–7 号卡，要求 145 上最多 200 GB。本轮仅做只读容量检查，新增数据量和作业数均为零。Torch 按现有调度方式使用 CPU。
- 依据：[AGENTS.md](../AGENTS.md)；“我们在145上只被允许使用4-7”（用户，2026-11-22，S-PAC）。2026-12-13 用户要求用 0–3，结果 `kiwi-gpu-guard` 在 30 秒后杀掉白名单之外账号的进程，不可用也不绕过（记忆 `145-gpu-guard`）。同日用户说 145 先不动，等别人跑完。
- 重开条件：账号被加入白名单。

**D-081 按需申请算力**（2026-12-13）· 有效
- 依据：“我需要你按需申请 不要一次性要那么多 根本用不完”（用户，2026-12-13，S-OP）。做法：最小够用的 GPU 型号、尽量少的卡、时限约为预计的 2–3 倍，提交前用 `sbatch --test-only` 比较最早开始时间（[coupling-selection-plan][csplan]）。
- 重开条件：无。

**D-082 多 Agent 协作统一走 Orca orchestration**（2026-12-02）· 有效
- 依据：记忆 `orca-dispatch-rule`（来源是转达用户规则的 Orca 邮件）。派重活前查各额度池。
- 重开条件：用户改规则。

**D-083 仓库与文件规则**（2026-12-01 至 12-02）· 有效
- 内容：只在 `/Users/mr.z/Projects/CFM4EEG` 下工作（“你把你自己的路径 完全放到/Users/mr.z/Projects/CFM4EEG里面”，用户，2026-12-01，S-CFM）；根仓库冻结在 `1f1cc1d`；本线新结果放 `.local/workspace/maintenance/op-*`；改两条线共用的代码（如 `paclock_bench`）或共享基线前先通知 Demodulation 协调者；作者和提交者为 `Zhizhe`，不加 co-author，不 force-push（[AGENTS.md](../AGENTS.md)）。
- 重开条件：无。

**D-084 checkpoint 集中放 Hugging Face 归档，不进 Git**（2026-11-23）· 有效
- 依据：“我们应该在huggingface上面集中管理着checkpoint”（用户，2026-11-23，S-PAC）；位置见 [tuev-main-checkpoint][mainck] 和 [checkpoints.csv](../experiments/checkpoints.csv)。
- 重开条件：无。

**D-085 文档只留五个核心文档，其余作原始记录或归档**（2026-12-14）· 有效
- 依据：“我觉得就五个非常关键的主要的文档就可以了”（用户，2026-12-14，S-OP）。
- 重开条件：无。

---

## 3. 放弃的思路

分数都是测试集主指标，TUEV 为 Cohen κ。除注明外为单次训练。“三轴”表示该结果属于另一种编码器，不能和本线主模型比。

| 思路 | 时间 | 结果（出处） | 为什么放弃 | 重开条件 |
|---|---|---|---|---|
| 自监督预训练（ptS 等） | 2026-08 至 09 | ptS 行 3 胜 9 负（[`84fe86f`][c-84fe86f]）；TUEV 上 probe 好但 finetune 用不上，TUSZ 上表征变差（[`139ffc5`][c-139ffc5]） | 定论为不再做 | 见 D-002 |
| 用我们的 tokenizer 重新预训练 CBraMod | 2026-09-10 | TUEV 0.654，对原生 tokenizer 预训练 0.493（[`7a334d8`][c-7a334d8]）；IIIC 0.357 对 0.291（[`d61e173`][c-d61e173]） | 按指示整条停止（[`229eea7`][c-229eea7]）；原因未记录 | 方向改为基础模型 |
| 放大模型 | 2026-08-25 | 放大后变差的九格里，四个临床格全部为负；三个为正的格来自已移出的 BCI / PMI / FACED（[`15748ca`][c-15748ca]） | 临床数据上没有收益 | 见 D-001 |
| fuse / fusegate（把 PAC 交互混进原始频带行） | 2026-08 至 09 | TUEV fuse 0.5493；fusegate 三 seed 均值 0.5591；三轴、8 频带（[injection-ablation-audit][injaud]）。fusegate 在 TUSZ、CHB 上赢，在 TUEV 上低 0.121（[`15748ca`][c-15748ca]） | TUEV 上崩 | 见 D-013 |
| hybrid / hybrid gate（追加 PAC 交互行） | 2026-09 | TUEV 0.6951；hybrid gate 三 seed 均值 0.6729；三轴（[injection-ablation-audit][injaud]） | 编码器不同 | 见 D-013 |
| Duplex（每个频带一行融合 + 一行门控交互） | 2026-09 | TUEV 三 seed 0.7094 / 0.7109 / 0.6484，均值 0.6895；三轴（[injection-ablation-audit][injaud]） | 编码器不同；被 16 频带旋转设计取代（[`e33763e`][c-e33763e]） | 见 D-013 |
| CF2 Duplex v1 / v2（两轴，8 频带；v2 加耦合强度） | 2026-09-06 至 09-08 | TUEV seed 0：0.6478 / 0.6573（[injection-ablation-audit][injaud]）；153 条记录见 [two-axis.md][two-axis]“早期双轴变体” | 频带数、dropout、增强、weight decay 都和主模型不同 | 见 D-013 |
| concat（包络与对齐后的相位拼接再投影） | 2026-09 之前（时间为推断） | 没有 TUEV 结果，只在运动想象和情绪数据上跑过（[injection-ablation-audit][injaud]） | 语料已移出（D-040） | 见 D-013 |
| CBraMod 宿主里追加 PAC 旋转行（`add_cpl`） | 2026-09 | TUEV 三 seed 均值 0.6338（[injection-ablation-audit][injaud]）；净增益只在 TUEV（[`4c6b417`][c-4c6b417]） | 换了宿主编码器，不是本线模型；换头结果只作审计过的附表（[host-transfer-audit][host]） | 无 |
| Gaussian copula 引导的内容融合 | 2026-10-25 | TUEV seed 0：0.6512（[injection-ablation-audit][injaud]；[`9d50820`][c-9d50820]） | 低于主模型；配方和机器不同 | 同配方对照 |
| 几何融合（aligned geometric transport） | 2026-10-16 | TUEV seed 0：0.6969 对 0.6846（+0.0123），多 24,912 个参数（[injection-ablation-audit][injaud]） | 没有参数量匹配的对照，增益在 seed 波动内 | 参数匹配对照 |
| CFC H1/H2 rotation adapter | 2026-10-29 | TUEV 0.6126 对 0.6932（[injection-ablation-audit][injaud]） | 明显更低；试点终止（[MODEL.md](MODEL.md)） | 无 |
| CFC direct（Candidate C） | 2026-11-04 | TUEV 0.6601 对 0.6932（[injection-ablation-audit][injaud]） | 更低 | 无 |
| CFC residual（系数残差加到未旋转载体） | 2026-10-30 | 没有最终分数（[injection-ablation-audit][injaud]） | 试点终止（[MODEL.md](MODEL.md)） | 无 |
| 只用强度的旋转 / 用本频带相位的旋转 | 2026-09 | TUEV seed 2：0.6618 / 0.6005，对 measured 0.7134（[injection-ablation-audit][injaud]） | 更低 | 见 D-010 |
| AAC 代替 PAC | 2026-11-23 至 11-24 | TUEV 0.6421 对 0.6736；IIIC 0.4852 对 0.4665（[cfft-aac-control][aac]） | 5 个数据集里 4 个更低 | 见 D-011 |
| 5 s 窗口作主模型 | 2026-12-02 至 12-03 | TUEV 0.6964 对 0.6932；CHB-MIT 0.5829 对 0.6047（[pac-window-5s][w5s]） | 测量变准，临床分数不涨 | 见 D-020 |
| 用 Erase 证明模型在用 PAC | 2026-11-22 | 0.4629 对打乱目标 0.4711（[cfc-erase][erase]） | 分不开 | 见 D-063 |
| 用“打乱耦合”做来源归因 | 2026-12-13 | 六类全部判为用了 PAC（[source-attribution][srcattr]） | 规则分不出来源 | 见 D-064 |
| 把收益解释为生理的节律嵌套耦合 | 2026-12-13 至 12-14 | δ→β 耦合单元 0.1% 在嵌套行（[mechanism-grid][mgrid]）；0.25 s 算子对持续耦合几乎不敏感（D-006） | 证据指向波形与瞬态型 | 有以嵌套为主的数据集（例如睡眠）上的机制格结果 |
| CHB-MIT 自然网格协议 | 2026-11 | 两轴 CfFT 0.4038（富集 0.6047）（[CHBMIT_SCORE_AUDIT.md](CHBMIT_SCORE_AUDIT.md)） | 用户弃用 | 见 D-041 |
| 在本线引用三轴结果 | 至 2026-12-02 | 12 个数字移出 PAC 稿（[`3b4c92c`][c-3b4c92c]） | 分线 | 见 D-030 |
| 特征先验研究第 2 步 | 2026-12-08 至 12-09 | 51 个任务完成 3 个，未导入（D-074） | 时间；回到 PAC 线 | 见 D-074 |
| 未归一化的 Z 直接线性加到 token | 2026-12-05 | 未开始训练即取消（任务 25725436，[injection-controls][inj]） | 量级约 1e-3，对照不公平；改为归一化系数（D-012） | 无 |
| TUSZ 伪迹增强（训练时以 0.3 概率叠加 TUEV 的 EYEM / ARTF 窗口，D-014 的 S1） | 2026-12-14 | 干净 PR-AUC 0.5885 对 0.6787；注入造成的下降 0.0094 对 0.0256（[coupling-selection][csres]；seed 2） | 损失 0.090，换来的鲁棒性 0.016 | 见 D-014 |
| 耦合门控：可学习的频带对增益（T1）、来源监督门（T3）、迁移到 TUSZ 并冻结（S2） | 2026-12-14 | TUEV κ 0.6669 / 0.6839 对 0.6706；TUSZ PR-AUC 0.6556 对 0.6787（[coupling-selection][csres]；seed 2） | 与参照的差在区间内或为负；学到的增益很小（±0.13 以内） | 见 D-014 |
| 145 的 GPU 0–3 | 2026-12-13 | 进程约 40 秒被杀（记忆 `145-gpu-guard`） | 守护进程 | 见 D-080 |

### 提出过、没有执行的

没有结果，也没有被否定。重提前先看当时为什么没做。

| 提议 | 时间 | 状态 | 出处 |
|---|---|---|---|
| 关掉跨频带注意力（`space_over_bands: false`）再比旋转与不旋转 | 2026-12-05、12-07 | 提了两次，用户没有答复 | S-OP；记忆 `icml2027-draft` |
| 加法注入扩到 TUSZ、IIIC、ISRUC、CHB-MIT | 2026-12-07 | 没有批准 | D-012 |
| CBraMod 前端补两个 seed，确认 0.7381 | 2026-12-05 | 没有答复 | S-OP |
| IIIC 两轴补 seed 1、2 | 2026-11-25 | “先不跑” | D-061 |
| 数据集扩到 10 个（加 Siena、TUSL、MDD、Stress），先冻结预测 | 2026-12-10 | 讨论过，没有决定 | S-OP |
| PPC（相位–相位耦合）的特征层面对照 | 2026-12-10 | 没做 | S-OP |
| 多尺度窗口在 ISRUC 上的长窗结果 | 2026-12-13 | 没做；T2 臂只在 TUEV 上 | [pac-origins][origins] |

---

## 4. 未能核实或不一致的地方

- **D-012 的三个数**：[injection-controls][inj] 写 0.6607 / 0.6735 / 0.7040，论文和另外两份审计写 0.6608 / 0.6736 / 0.7041。应以台账记录的未舍入值为准，统一一种舍入。
- **D-068**：规则由协调者在 2026-12-14 的任务说明里转达，没有核对会话原文。[方案][csplan]把 T2 的改动数作三样（长窗口、投影、对齐输入），本页按两个部件写（投影算在 5 s 窗口里）。
- **D-073**：没有找到 arXiv 已挂出的记录。
- **D-078**：决定由协调者在 2026-12-15 的任务说明里转达，没有核对会话原文。任务说明里“用本频段相位”的差值写作 −0.1128（未舍入的台账分数相减，见 [fix-log][fixlog]），按 [3 实验 F2](3-experiments.md#f2) 的四位小数相减是 −0.1129；任务说明里跨模型 tokenizer 读出写 LaBraM 0.415、TFM-Tokenizer 0.458、Couplet 0.444，分别来自 11-10 的读出记录（`real-eeg-pac-tuev-20261110.json`）、TFM 自己复现的 checkpoint（`real-eeg-pac-tfm-20261115.json`）和 seed 2 的 [C1](3-experiments.md#c1)，而 [3 实验 A3](3-experiments.md#a3) 的发布权重表是 LaBraM 0.083、TFM 0.421、CfFT 0.391（seed 0）。两组都是记录值，checkpoint 不同，引用时写明是哪一组。
- **D-079**：决定由协调者在 2026-12-15 的任务说明里转达，没有核对会话原文。Couplet 的 tokenizer 读出 0.391–0.444 是 seed 0 和 seed 2 两个 checkpoint 的值（[3 实验 A3](3-experiments.md#a3)、[C1](3-experiments.md#c1)）。
- **D-074**：先验研究第 2 步完成的 3 个任务，结果只在 Torch `/scratch/zz5070/CFM4EEG-priors-20261209/train/` 下，没有进台账。
- **D-042 中的 11-24 四数据集名单、D-043 的决定时间、D-066 后半句、D-077**：没有找到用户的明确表态，按前后文推断。
- **9 月的决定（D-001 至 D-003、D-040）**：依据是提交说明，当时的 STATUS / FINDINGS 文档已不在当前目录树里，只能在这些提交的历史版本中看到；没有逐份回读。
- **“重新预训练 CBraMod”为什么停**：提交只写“on instruction”，原因没有记录。
- **2026-11-05 的三轴归因审计**（用户贴入 S-1105 的那份）里的数字属于三轴，没有抄入本页。

<!-- 审计与证据 -->
[audits]: ../experiments/audits/README.md
[two-axis]: ../experiments/two-axis.md
[aac]: ../experiments/audits/cfft-aac-control-20261123.md
[ppi]: ../experiments/audits/pac-power-increment-20261123.md
[mainck]: ../experiments/audits/tuev-main-checkpoint-20261123.md
[erase]: ../experiments/audits/cfc-erase-20261122.md
[w5s]: ../experiments/audits/pac-window-5s-20261203.md
[idc]: ../experiments/audits/identity-controls-20261203.md
[inj]: ../experiments/audits/injection-controls-torch-20261205.md
[fp1]: ../experiments/audits/feature-priors-step1-20261209.md
[fpp]: ../experiments/audits/feature-priors-predictions-20261209.json
[fprof]: ../experiments/audits/feature-profile-tuev-20261213.md
[fpre]: ../experiments/audits/feature-profile-preregistration-20261213.md
[srcattr]: ../experiments/audits/tuev-source-attribution-20261213.md
[saplan]: ../experiments/audits/source-attribution-plan-20261213.md
[mgrid]: ../experiments/audits/tuev-mechanism-grid-20261214.md
[mgplan]: ../experiments/audits/mechanism-grid-plan-20261214.md
[csplan]: ../experiments/audits/coupling-selection-plan-20261214.md
[csres]: ../experiments/audits/coupling-selection-20261214.md
[addon]: ../experiments/audits/frozen-addon-20261215.md
[morphops]: ../experiments/audits/morphology-operators-20261215.md
[injaud]: ../papers/icml2027/evidence/injection-ablation-audit-20261204.md
[injinv]: ../papers/icml2027/evidence/injection-inventory-20261204.csv
[host]: ../papers/icml2027/evidence/host-transfer-audit-20261204.md
[logic]: ../papers/icml2027/evidence/logic-chain-audit-20261202.md
[pub]: ../papers/icml2027/evidence/published-baselines.md
[comp]: ../papers/icml2027/evidence/comparability.md
[origins]: ../papers/icml2027/evidence/pac-origins-20261213.md
[fixlog]: ../papers/icml2027/evidence/fix-log.md

<!-- 提交 -->
[c-15748ca]: https://github.com/Joni-z/CFM4EEG/commit/15748ca
[c-1a0f4f3]: https://github.com/Joni-z/CFM4EEG/commit/1a0f4f3
[c-e196293]: https://github.com/Joni-z/CFM4EEG/commit/e196293
[c-139ffc5]: https://github.com/Joni-z/CFM4EEG/commit/139ffc5
[c-84fe86f]: https://github.com/Joni-z/CFM4EEG/commit/84fe86f
[c-229eea7]: https://github.com/Joni-z/CFM4EEG/commit/229eea7
[c-7a334d8]: https://github.com/Joni-z/CFM4EEG/commit/7a334d8
[c-d61e173]: https://github.com/Joni-z/CFM4EEG/commit/d61e173
[c-0ec5818]: https://github.com/Joni-z/CFM4EEG/commit/0ec5818
[c-daa1598]: https://github.com/Joni-z/CFM4EEG/commit/daa1598
[c-4c6b417]: https://github.com/Joni-z/CFM4EEG/commit/4c6b417
[c-e33763e]: https://github.com/Joni-z/CFM4EEG/commit/e33763e
[c-b4d9791]: https://github.com/Joni-z/CFM4EEG/commit/b4d9791
[c-26e2423]: https://github.com/Joni-z/CFM4EEG/commit/26e2423
[c-afdc5e3]: https://github.com/Joni-z/CFM4EEG/commit/afdc5e3
[c-8f00224]: https://github.com/Joni-z/CFM4EEG/commit/8f00224
[c-b671649]: https://github.com/Joni-z/CFM4EEG/commit/b671649
[c-9d50820]: https://github.com/Joni-z/CFM4EEG/commit/9d50820
[c-5d5839c]: https://github.com/Joni-z/CFM4EEG/commit/5d5839c
[c-0a3a078]: https://github.com/Joni-z/CFM4EEG/commit/0a3a078
[c-a17ea85]: https://github.com/Joni-z/CFM4EEG/commit/a17ea85
[c-d1d2034]: https://github.com/Joni-z/CFM4EEG/commit/d1d2034
[c-3b4c92c]: https://github.com/Joni-z/CFM4EEG/commit/3b4c92c
[c-012f72c]: https://github.com/Joni-z/CFM4EEG/commit/012f72c
[c-51b8e3d]: https://github.com/Joni-z/CFM4EEG/commit/51b8e3d
[c-ae2a90c]: https://github.com/Joni-z/CFM4EEG/commit/ae2a90c
[c-e1be485]: https://github.com/Joni-z/CFM4EEG/commit/e1be485
[c-f29546e]: https://github.com/Joni-z/CFM4EEG/commit/f29546e
[c-6a05738]: https://github.com/Joni-z/CFM4EEG/commit/6a05738
[c-c006e31]: https://github.com/Joni-z/CFM4EEG/commit/c006e31
