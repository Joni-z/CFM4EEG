# 3. 实验

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页列出 CFM Operator 这条线的全部实验，每个实验写清配置，保证任何一个数字都能查到它是怎么来的。原始审计（`experiments/audits/`）和台账（`experiments/runs.csv`）保持原样，本页是它们的整理入口。原始结果按来源记录，另行汇总的数字注明计算方法。来源之间不一致的地方在 [第 4 节](#inconsistencies) 集中列出。最近一次更新为 2027-01-02，到 [L28](#l28)。
>
> **命名（2026-12-15）：** 模型在论文和项目文档里改称 Couplet（[D-078](4-decisions.md)）。本页卡片、台账和审计里的 CfFT 就是 Couplet 的核心，卡片和数字保持原样。

## 总表

状态：done 已完成并有审计；running 正在跑；paused 暂停；partial 部分完成。

| # | 实验 | 回答的问题 | 数据集 | 主要结果 | 状态 | 卡片 |
|---|---|---|---|---|---|---|
| A1 | 原始 EEG 的 Power / PAC / AAC 特征增量 | 功率之外 PAC 还有信息吗，比 AAC 多吗 | TUEV | Power 0.374 → Power+PAC 0.476（κ）；Power+AAC 0.453 | done | [A1](#a1) |
| A2 | PAC-only Closure | 18 维 PAC 单独能预测多少 | TUEV；CHB-MIT enriched | TUEV κ 0.3437，Closure 49.6%；CHB-MIT enriched PR-AUC 0.18675，Closure 28.9% | done | [A2](#a2) |
| A3 | 不同模型的 PAC 读出 | 从 token 到编码器，PAC 的线性读出如何变化 | TUEV | tokenizer δ–β R²：CBraMod 0.151，LaBraM 0.083，TFM 0.421，CfFT 0.391 | done | [A3](#a3) |
| A4 | Tang 六类特征的验证集增量 | 哪一类手工特征对哪个数据集有用 | TUEV、ISRUC、IIIC、TUSZ | 四个数据集最优都是时频；跨频在 TUEV 为 −0.0069 | done（见 [I1](#i1)） | [I1](#i1) |
| B1 | 已知 PAC 合成测量（0.25 s） | 算子能否恢复设定的耦合 | 合成信号 | 区分耦合 AUC 0.526 / 0.661 / 0.652；整段参照 0.913 / 0.983 / 0.987 | done | [B1](#b1) |
| B2 | 0.25 s 与 5 s 窗口 | 窗口加长能否测得更准，代价多少 | 合成；TUEV；CHB-MIT enriched | 合成 AUC 0.909 / 0.981 / 0.994；TUEV κ 0.6964 对 0.6932；CHB-MIT 0.5829 对 0.6047 | done | [B2](#b2) |
| B3 | 新 CFC 算子和早期合成探针系列 | 算子开发期的验证 | 合成 | 见各自记录 | done（历史） | [B3](#b3) |
| C1 | tokenizer 消融的 PAC 读出 | 旋转是否把 PAC 写进 token | TUEV | δ–β R²：旋转 0.4444，不旋转 0.1539 | done | [C1](#c1) |
| C2 | 固定参考读出（旋转 / 不旋转，seed 0） | 同上，另一组 checkpoint，含 encoder | TUEV | token δ–β 0.391 对 0.118；encoder 0.589 对 0.689 | done | [C2](#c2) |
| C3 | CHB-MIT 双轴读出 | 旋转在 CHB-MIT 上是否也让 PAC 可读 | CHB-MIT enriched | tokenizer δ–β：旋转 0.220 / 0.184，不旋转 0.087 / 0.089 | done | [C3](#c3) |
| C4 | ISRUC 读出 | 睡眠数据上的可读性 | ISRUC | tokenizer 0.228 / 0.153 / 0.140 | done；五特征扩展未核实 | [C4](#c4) |
| C5 | TUEV feature profile | 旋转写入 PAC 的同时是否损失其他特征 | TUEV | H1 两个 seed 成立（Δ +0.156，+0.142）；H2 seed 0 复杂度一项未过 | done | [C5](#c5) |
| D1 | 冻结模型擦除 | 去掉可读的 PAC 后预测是否变化 | TUEV；CHB-MIT enriched | TUEV tokenizer 0.6932 → 0.6924；encoder → 0.4629，打乱对照 0.4711 | done | [D1](#d1) |
| D2 | 打乱耦合（跨窗口） | 模型是否依赖本窗口的耦合 | TUEV | κ 0.685 → 0.173，0.713 → 0.182 | done | [D2](#d2) |
| D3 | 同类内替换耦合 | 依赖的是类别层面的 PAC 还是本窗口的 | TUEV | κ 0.685 → 0.245，0.713 → 0.253 | done | [D3](#d3) |
| E1 | 主模型临床结果 | 主模型在各数据集的分数 | 11 个数据集 | TUEV κ 0.7134（seed 2），三 seed 0.6988 ± 0.0144 | done | [E1](#e1) |
| E2 | 与复现基线比较 | 同一流程内与基线相比如何 | TUEV、TUSZ、IIIC、ISRUC、CHB-MIT | 相对最强基线 +0.0287 / +0.1132 / +0.0303 / +0.0140 / −0.0127 | done | [E2](#e2) |
| E3 | 与原文数字比较 | 与已发表数字相比如何 | TUEV、TUAB、ISRUC | TUEV κ 0.7134 对 CSBrain 0.6833；TUAB AUROC 0.8843 对 REVE 0.9245 | done | [E3](#e3) |
| F1 | 旋转与不旋转 | 旋转本身的临床收益 | 5 个数据集 | TUEV +0.0682 / +0.0143；CHB-MIT −0.0599 / −0.0266 | done | [F1](#f1) |
| F2 | 旋转规则与内容消融（2026-09） | 哪一部分起作用 | TUEV；CHB-MIT enriched | measured 0.7134，weight 0.6618，own 0.6005，envelope 0.7036 | done | [F2](#f2) |
| F3 | AAC 对照 | 必须是 PAC 吗 | 5 个数据集 | TUEV PAC 0.6736 对 AAC 0.6421；IIIC AAC 更高 | done | [F3](#f3) |
| F4 | 注入方式 | 旋转还是直接加到 token | TUEV | 线性加 0.7040；旋转 0.6735；不旋转 0.6607 | done | [F4](#f4) |
| F5 | 算子替换（CFC、显式 PAC、copula、几何融合） | 换一种测量方式是否更好 | TUEV；CHB-MIT natural | CFC reference 0.7040；CFC H1/H2 0.6126；direct 0.6601 | done（历史） | [F5](#f5) |
| F6 | 前端互换和宿主迁移 | CfFT 前端换到别的编码器，或别的前端换进来 | TUEV、IIIC、TUSZ、CHB-MIT | CBraMod 前端 + 双轴编码器 0.7381；BIOT + CfFT 0.6105 ± 0.0371 | done（历史） | [F6](#f6) |
| F7 | 输入增强和波形 patch 对照 | 分数来自前端还是编码器和配方 | TUEV | CfFT 0.6932；波形 patch 0.6378 | done | [F7](#f7) |
| F8 | 早期 Duplex / CF2 变体 | 早期设计探索 | 12 个数据集 | 153 条记录，见汇总表 | done（历史） | [F8](#f8) |
| G1 | TUEV 来源归因 | 哪些类别带 PAC、token 里有、模型用到 | TUEV | GPED 的 δ→β PAC 是背景的 4.37 倍；PAC 区分病理与背景 AUC 0.909 | done | [G1](#g1) |
| G2 | TUEV 机制图 | 哪些耦合单元满足嵌套、波形或瞬态规则 | 合成；TUEV | δ→β 耦合单元 0.1% 满足持续嵌套规则，69.5% 未归类 | done | [G2](#g2) |
| H1 | 耦合选择（第二步） | 训练时能否区别对待不同来源的耦合 | TUEV、TUSZ | TUEV κ：参照 0.6706，双窗 + 宽带对齐 0.7022（不能归因）；TUSZ PR-AUC：参照 0.6787，伪迹增强 0.5885 | done | [H1](#h1) |
| H2 | 冻结附加试验：T2 的两个部件逐个验证 | 5 s 第二窗口和宽带对齐标量哪个有用，是否因为耦合 | TUEV | 冻结 T0 只训练新增参数：A κ 0.6888、A 对照 0.6723、B 0.6758、B 对照 0.6759、A+B 0.6796（T0 0.6706）；没有哪个臂以可分辨的区间超过 T0，T2 的 +0.032 未复现 | done | [H2](#h2) |
| H3 | 两个形态算子的分级检验 | A9 的一致性算子和重复算子是否成立、是否带来新信息 | 合成；TUEV、IIIC | 一致性标量未通过合成检验。重复描述量相对仅用冻结表示的目标类平均 AUC 变化为 TUEV −0.0036、IIIC +0.0012，区间均跨零。IIIC 冻结附加训练未达到参照验证 κ | done | [H3](#h3) |
| I1 | 特征先验研究 | 手工特征先验能否预测哪个数据集受益 | TUEV、ISRUC、IIIC、TUSZ | 第一步完成并冻结预测；第二步结果未入库 | paused | [I1](#i1) |
| J1 | P0 同窗配对 | 持续性和旋转带来的召回差是否相关 | TUEV | 按标注等权时，GPED、PLED 类内斜率都随种子变号，四个区间均跨零 | done | [J1](#j1) |
| J2 | S1 整窗图谱 | 频谱上加入 PAC 有多少增量 | 六项主任务 | 四项测试增量区间高于零，TUEV、IIIC 的周期性放电富集 | done | [J2](#j2) |
| J3 | S2 睡眠对照 | 能否检出稀疏调制 | 合成、ISRUC | 30 s 规则检出八次调制 598/600、两次调制 17/600 | done | [J3](#j3) |
| J4 | S3 无监督分组 | 未归类的病理单元是什么形态 | TUEV | 89.1% 在持续性、重复性较高的 B 或 C，分组对门限敏感 | done | [J4](#j4) |
| K1 | 波形与空间对照 | 旋转让放电更容易与节律性 δ 活动区分吗 | IIIC 验证集 | 波形 AUROC 差在 token 探针为 +0.0603，在最终分数为 −0.0158。主要误判去向为 Other/SZ | done | [K1](#k1) |
| L1 | 片段中心化与跨频关系 | 快波增强的片段落在什么相位，能否帮助区分反复活动 | IIIC、TUEV 验证集 | IIIC 相位相对打乱的波形 AUROC 差在固定频带为 +0.0098，在指定学习频带对为 −0.0003，保留局部矩 | done | [L1](#l1) |
| L2 | 结构量与选库 | P、B、H、R 能补充频谱和 MI 吗 | 六库，另以 Siena 外测 | 六库验证点估计均升，尚无相对同维包络的明确优势。MI 比值预测验证增量的 ρ 为 −0.029 | done | [L2](#l2) |
| L3 | 跨频关系图谱 | 四种关系里哪些有用、用在哪、预训练编码器有没有读出来 | 21 个队列 | 只有 PAC 和 AAC 有用，用处最大的是周期放电。冻结的 CBraMod、LaBraM 补上耦合，八项都有增益 | done | [L3](#l3) |
| L4 | 耦合写进网络的筛查 | 旋转和旧的直接加补上耦合了吗，哪种写法好 | TUEV、IIIC | 都没补上。整窗、保留强度、PAC 加 AAC 最好；0.25 秒的系数和打乱版分不开 | done | [L4](#l4) |
| L5 | 耦合补到分类分数，训练前检查 | 换个位置有没有用 | TUEV、IIIC | 四个旧模型补上真耦合后 κ 都最高，例如 TUEV 不注入 0.660 → 0.710，打乱 0.676 | done | [L5](#l5) |
| L6 | 主干换强 | 13 个强弱不一的模型上耦合还有没有用 | TUEV、IIIC | 8 个真耦合高于打乱版，5 个分不开 | done | [L6](#l6) |
| L7 | 基础模型加耦合，配对训练 | 从头训练时耦合有没有用 | TUEV 验证 | 最高一轮 κ：不加 0.488，真耦合 0.534 | done | [L7](#l7) |
| L8 | 同样的九次，IIIC | 同上 | IIIC 验证 | 不加 0.502，真耦合 0.514，打乱 0.503 | done | [L8](#l8) |
| L9 | 新种子，只看最后一轮 | L7、L8 的涨幅重不重复 | TUEV、IIIC 验证 | 真减不加：TUEV −0.010，IIIC +0.007 | done | [L9](#l9) |
| L10 | 主干和耦合分开学 | 不让耦合影响主干，涨幅稳不稳 | TUEV、IIIC 验证 | IIIC +0.017，五个种子都更高；TUEV −0.001 | done | [L10](#l10) |
| L11 | 快波强弱拆两份，训练前检查 | 逐刻拆开有没有多带信息 | TUEV | 拆对比拆错 +46 [10, 82] 毫比特 | done | [L11](#l11) |
| L12 | 拆分分词器，训练 | 拆对是不是好过拆错、不拆 | TUEV 验证 | 拆对比拆错高 0.044，和不拆分不开 | done | [L12](#l12) |
| L13 | 拆分分词器，测试 | 同上 | TUEV 测试 | 拆对 0.715，拆错 0.712，不拆 0.713；REVE 0.685 | done | [L13](#l13) |
| L14 | 换数据集认放电 | 耦合换库有没有用（旧底子） | TUEV、IIIC | IIIC → TUEV +0.135，TUEV → IIIC 涨 0.03 到 0.04，最后一轮，五个种子 | done | [L14](#l14) |
| L15 | 评测分预测下游涨幅 | 评测分高的地方，下游涨得多吗 | 四个库 | 不能预测。四库次序对 5/6 对，ISRUC 和 TUSZ 排反 | done | [L15](#l15) |
| L16 | 冻结的预训练编码器加耦合 | 别人的模型缺不缺耦合 | TUEV、IIIC、HMC、Sleep-EDF | 没过，八格对七格。单频带统计量涨得一样多，之上耦合在放电两库再多 0.02 到 0.04 | done | [L16](#l16) |
| L17 | 固定第 3 轮并平均权重 | 能不能不靠验证集挑轮次 | TUEV、IIIC | 没过，继续按验证集挑 | done | [L17](#l17) |
| L18 | 耦合在没见过的患者上学 | 换一种学法，外加耦合有没有用 | TUEV、IIIC | 没过。库内不涨，换库最多 +0.034，不能算在耦合头上 | done | [L18](#l18) |
| L19 | 新底子在另外三个库 | 五频带底子能不能用 | IIIC、ISRUC、TUSZ 验证 | IIIC 0.566，ISRUC 0.764，都高于旋转；TUSZ 分不开 | done | [L19](#l19) |
| L20 | 整段耦合接到新底子 | 底子变强后外加耦合还涨不涨 | TUEV、IIIC | 不涨。IIIC → TUEV 不加 0.794，加耦合 0.775 | done | [L20](#l20) |
| L21 | 换库强弱的来源 | 分词器还是训练长度 | TUEV、IIIC | IIIC → TUEV 来自按频带切的分词器，+0.155；反方向不成立 | done | [L21](#l21) |
| L22 | 推理时错开频带 | 底子用不用跨频带的时间对应 | TUEV、IIIC | 在用，四个场景掉 0.08 到 0.18，几乎全在周期放电 | done | [L22](#l22) |
| L23 | 按评测写的耦合 token | 接普通 Transformer 有没有用 | TUEV、IIIC | 分词器有用，涨幅主要来自单频带起伏；之后真减打乱 −0.003 到 +0.028，没到 0.05 | done | [L23](#l23) |
| L24 | 剩下的耦合是不是波形形状 | 形状能解释多少 | TUEV、IIIC 训练患者 | TUEV 偏侧放电约三成，剩下的仍为正；IIIC 没有复现增量 | done | [L24](#l24) |
| L25 | 旋转接普通 Transformer | 真旋转好过乱相旋转吗 | TUEV、IIIC | 没过，四个场景真减乱 −0.015 到 +0.002 | done | [L25](#l25) |
| L26 | MOSAIC 式耦合 token | 同行的做法在我们的数据上行不行 | TUEV 训练，IIIC 换库 | 没过。赢了打乱 0.098，没赢只用幅度的 | done | [L26](#l26) |
| L27 | 从头训练时就错开频带 | 任务需不需要跨频带的时间对应 | IIIC 验证 | 不需要，差 0.005 [−0.006, +0.017]。TUEV 没有训完 | partial | [L27](#l27) |
| L28 | 先预测末秒脑电再分类 | 自监督预训练能不能帮底子 | TUEV、ISRUC 验证 | 没过。TUEV −0.015，ISRUC +0.001 | done | [L28](#l28) |

## 1. 怎么读这一页

### 1.1 台账字段

所有训练和评估记录在 [`experiments/runs.csv`](../experiments/runs.csv)（2026-12-31 时 1,982 条。其中 10 条是从 AMD 补录的中断训练，只有验证曲线，见[对账](../experiments/audits/amd-recovery-20261229.md)；最后 184 条是 L7–L20 的训练，171 条只有验证分，见[列说明](../experiments/receipts/README.md)；说明见 [experiments/README.md](../experiments/README.md)）。分数据集的可读页面在 `experiments/datasets/`，本线记录的生成索引是 [two-axis.md](../experiments/two-axis.md)。

| 字段 | 含义 | 读数字前要看什么 |
|---|---|---|
| `record_id` | 一条记录的 20 位编号 | 本页所有临床分数都给出它；用它在 runs.csv 或数据集页面里查全部字段 |
| `protocol` | 测试集协议 | `shared16_29421`（TUEV）、`legacy_enriched_17386` 和 `natural_grid_17224`（CHB-MIT）、`protocol_not_bound`（台账没有绑定协议名，不代表协议不同） |
| `setting` | scratch / pretrained / checkpoint_loaded | 本线的 CfFT 记录多为 `not_explicitly_recorded`，全部是从头训练，没有预训练 |
| `model_version` | 架构配置的哈希 | 主模型 `cd8ca1e167e682dd`；不同哈希即不同架构。对应内容在 [models.csv](../experiments/models.csv) |
| `recipe_id` | 训练配方的哈希 | 同一配置换 seed、运行名或时限会得到不同的 `recipe_id`，所以它不同不等于配方实质不同；要看 `config_json` |
| `metric_convention` | PR 面积的算法 | `project_trapezoid_PR` 是梯形积分；`native_or_recorded_definition` 是模型原生或记录中的定义 |
| `status` | `completed_record` 等 | `budget_truncated` 表示到时限停止；`completed_record` 只说明有完成记录，不是数值认证 |
| `source_ref` / `checkpoint_ref` | 原始 result.json 和权重的位置 | 历史路径照原样保留，文件可能已移动 |

### 1.2 指标约定

- **TUEV、IIIC、ISRUC**：主指标 Cohen κ（不加权）。同时记录 balanced accuracy 和 weighted F1。
- **TUSZ、CHB-MIT**：主指标 PR-AUC，本项目统一用**梯形积分**。它不是 average precision（AP，阶梯加权）；两者数值不同，台账分两列。CHB-MIT 的 E+W 模型（另一条线）同一组预测 AP 0.7017、梯形 0.6994，说明两者接近但不相等（[CHB-MIT 分数审计](CHBMIT_SCORE_AUDIT.md)）。
- **读出 R²**：冻结模型，岭回归，每个目标的六个通道摘要各自的 R² 截零后取平均。它衡量线性可读性，不衡量模型是否使用。
- **Closure**：(PAC-only − 随机特征均值) / (完整模型 − 随机特征均值)。

### 1.3 CHB-MIT 的两个测试集

| 协议 | 测试窗口 | 阳性 | 说明 |
|---|---:|---:|---|
| `legacy_enriched_17386`（富集） | 17,386 | 276 | 其中 162 个阳性来自发作附近的加密采样 |
| `natural_grid_17224`（自然网格） | 17,224 | 114 | 去掉上面 162 个依赖标签的窗口 |

两者不是同一个测试，分数不能互相比较：同一个双轴 seed 0 checkpoint 在富集集上是 0.6046553742，在自然网格子集上重新计分是 0.4038136797（[CHB-MIT 分数审计](CHBMIT_SCORE_AUDIT.md)）。本线的主结果和对照都用富集协议。数据来自 chb23 和 chb24 两位患者，共 31 条记录；训练 316,205 窗口，验证 21,184 窗口（富集）。

### 1.4 “单 seed” 和 “最好的单 seed”

- 本线绝大多数实验是**每个臂一次训练**。表中没有 ± 的数字都是单次结果。
- 主模型 TUEV 的 0.7134 是同一配置三个 seed 中的 seed 2（三个 seed 为 0.6846 / 0.6985 / 0.7134，均值 ± 样本标准差 0.6988 ± 0.0144）。seed 2 的验证集 κ 也是三者最高，所以这个选择等同于按验证集选 seed（[主 checkpoint 审计](../experiments/audits/tuev-main-checkpoint-20261123.md)）。论文主表用 seed 2 的 0.7134。
- 审计里的置信区间多数来自测试窗口的配对重采样，只反映测试样本的不确定性，不包含训练随机性。
- 历史卡片保留当时的汇总方式。论文按 [D-088](4-decisions.md#d088) 展示单次运行，具体选择见[运行索引](../papers/icml2027/evidence/single-runs.csv)。

### 1.5 硬件

下面只记录事实。同一配置在不同机器上的结果可以不同：TUEV 主配置 seed 2 在 amd 上 κ 0.7134，在 Torch A100 上重训 0.6736（代码和数据已核对相同，见 [E1](#e1)）。

| 名称 | 硬件 | 用于 |
|---|---|---|
| amd | AMD Instinct MI210 | 2026-09 主实验（`*_20260917`） |
| 145 | RTX 6000 Ada（只用 GPU 4–7）；也用 CPU | 2026-10 重建、CHB-MIT 运行、冻结读出和擦除 |
| Torch | A100-SXM4-80GB（`a100_tandon`）、H100、L40S；`cs` 分区 CPU | AAC 对照、不旋转对照、注入对照、耦合选择、特征提取 |
| Mac mini | CPU | 合成测量、来源归因、机制图 |
| lenovo | RTX 4060 | copula 前端试验；一个 CBraMod 擦除评估 |

### 1.6 主模型的配置

各卡片只写与主模型不同的地方。主模型（双轴 CfFT，measured rotation）：

| 项 | 值 |
|---|---|
| 配置文件 | TUEV [tuev-scratch.yaml](../configs/model/tuev-scratch.yaml)；CHB-MIT [chbmit-scratch.yaml](../configs/model/chbmit-scratch.yaml) |
| `model_version` | `cd8ca1e167e682dd` |
| 前端 | 16 个可学习 Sinc 频带（`n_bands: 16`，`filter_range: [0.5, 75.0]`，`kernel_size: 201`）；内容 patch 50 点（0.25 s，`patch_len: 50`）；局部 PAC 矩窗口 50 点（`pac_patch_len: 50`）；`tokenizer_mode: pac_interaction`，`pac_token_mode: measured`，`interaction_mode: rotation`，`waveform_modulation: quadrature` |
| 编码器 | 双轴：时间 / 电极×频带（`space_over_bands: true`，`freq_mixer: none`；`arch: triaxial` 只是实现名）；`d_model: 128`，`depth: 6`，`n_heads: 4`，`dropout: 0.35` |
| 参数量 | TUEV 1,224,486；CHB-MIT 1,223,970（台账 `n_params_M` 1.22397） |
| 训练 | AdamW，lr 1e-4，weight decay 0.05，batch 32，cosine，grad clip 1，20 epoch，验证集最优 checkpoint；增强 `[flip0.5, jitter0.05, mask0.2, channel0.2, frequency0.2]` |
| 损失 | TUEV 交叉熵，label smoothing 0.1；CHB-MIT focal（alpha 0.25，gamma 2），每 200 步验证，patience 20 |
| TUEV 数据 | shared16：16 导联双极，200 Hz，5 s 窗口，µV/100；训练 68,445 / 验证 15,487 / 测试 29,421；manifest SHA-256 `5fd1f6a4162aecc165a53a9de38832f5e9c81e02c2e201704ee41032c184f661` |

配置核对：`tuev-scratch.yaml` 与台账记录 `ad7761798165111082e2`（2026-10 重建，seed 0）的 `config_json` 完全一致；与 2026-09 主实验记录 `55ab79f81fa6a6377b3e` 只差 `name`、`group`、`seed` 和几个运行期开关（`amp`、`checkpoint_selection`、`run_monitor`、`save_checkpoint`、`require_rebuild_ready` 在旧记录里没有这些键），`model_kwargs` 和训练超参数相同。

### 1.7 不属于本线的三轴结果

审计文件保持拆分仓库前的原样，其中一部分行来自三轴模型（[audits/README.md](../experiments/audits/README.md#three-axis-rows-and-links-in-these-records)）：

- [Erase](../experiments/audits/cfc-erase-20261122.md)、[Closure](../experiments/audits/cfc-pac-closure-20261122.md) 和 [checkpoint 比较](../experiments/audits/cfc-stage-comparison-20261116.md) 里的 **CfFT CHB-MIT 行**用的是三轴 checkpoint `66dbc591…`（`chbmit-quad_range_20260916`，seed 0），自然网格。本页不把它们当作本线结果，相应表格里已去掉并注明。双轴模型在 CHB-MIT 上的读出、Closure 和擦除见 [C3](#c3)、[A2](#a2)、[D1](#d1)。
- 同一个 checkpoint 也是 `cfc-released-40-20261115.*`、`cfc-tokenizer-pac-20261116.csv`、`pac-guidance-readout-20261110.json`、`real-eeg-pac-20261110.json`、`real-eeg-pac-chbmit-20261110.json` 里 CfFT CHB-MIT 行的来源。这些文件的 TUEV CfFT 行是双轴。
- checkpoint 比较里的 Demod-WE 行属于 demodulation 仓库。
- [PAC_PROBE.md](PAC_PROBE.md) 的 “Original three-axis rotation (2026-11-05)” 一节和 [AUDIT.md](AUDIT.md) 的 “Legacy content, rotation and encoder attribution” 是三轴模型的探针和对照，本页不收。

## 2. 实验卡片

卡片字段：问题；日期；数据与协议；模型；训练与 seed；硬件与任务号；checkpoint 或台账记录；指标；结果；结论；注意；链接。

### (a) 耦合有没有信息，现有模型里缺不缺

<a id="a1"></a>

#### A1. 原始 EEG 的 Power、PAC、AAC 特征增量

| 项 | 内容 |
|---|---|
| 问题 | 在频带功率之外，PAC 是否还提供额外信息；和 AAC 相比如何 |
| 日期 | 2026-11-23 |
| 数据与协议 | TUEV shared16；训练 68,445 / 验证 15,487 / 测试 29,421 |
| 模型 | 不涉及神经网络。Power 30 维（δ、θ、α、β、低 γ 五个频带的整段 log 功率，对通道取 mean、std、median、q25、q75、max）；PAC 18 维（δ→β、θ→γ、α→γ，各 6 个通道统计量）；AAC 12 维（θ–γ、δ–γ）；随机对照为同维高斯特征，5 个 seed |
| 训练 | 加权交叉熵逻辑回归，L2 1e-4，LBFGS；标准化和权重只在训练集拟合 |
| 硬件 | 145 CPU |
| 指标 | 测试集 Cohen κ；区间为测试窗口配对重采样 1000 次 |
| 来源 | [审计](../experiments/audits/pac-power-increment-20261123.md) · [JSON](../experiments/audits/pac-power-increment-20261123.json) |

| 特征 | 维数 | 测试集 κ | 验证集 κ |
|---|---:|---:|---:|
| Power | 30 | 0.374 | 0.239 |
| PAC | 18 | 0.344 | 0.194 |
| AAC | 12 | 0.229 | 0.112 |
| Power + 18 维高斯 | 48 | 0.374 ± 0.002 | 0.242 |
| Power + AAC | 42 | 0.453 | 0.253 |
| Power + PAC | 48 | 0.476 | 0.267 |
| Power + PAC + AAC | 60 | 0.492 | 0.270 |
| Power + PAC θ–γ（6 维） | 36 | 0.456 | 0.257 |
| Power + AAC θ–γ（6 维） | 36 | 0.449 | 0.254 |

| 比较 | κ 差 | 95% 区间 |
|---|---:|---|
| Power + PAC − Power | +0.102 | [0.097, 0.108] |
| Power + AAC − Power | +0.078 | [0.074, 0.083] |
| (Power + PAC) − (Power + AAC) | +0.024 | [0.019, 0.029] |
| (Power + PAC + AAC) − (Power + PAC) | +0.016 | [0.012, 0.019] |
| θ–γ 配对：PAC − AAC | +0.007 | [0.003, 0.010] |

**结论。** 在 30 维功率上单独加一族特征，PAC 的测试增量高于 AAC。两族合用的点估计最高。给功率和 PAC 再加 AAC，测试 κ 从 0.476 到 0.492，验证 κ 从 0.267 到 0.270。两族使用的频带对和维数不同。这个结果支持继续检验互补性，尚不能判断增量来自新频带对还是耦合类型。[F3](#f3) 另测模型里替换耦合量的效果。

**注意：** TUEV 没有逐窗口的受试者编号，区间按窗口重采样，会低估受试者层面的不确定性。基线只有 30 维功率；换成 Tang 的 96 维频域基线后，跨频一类在 TUEV 验证集上的增量是 −0.0069（见 [I1](#i1)），两个结论的基线、划分（测试 / 验证）和特征集都不同，不矛盾但不能混着引用。

<a id="a2"></a>

#### A2. PAC-only Closure

| 项 | 内容 |
|---|---|
| 问题 | 18 维 PAC 摘要单独能预测多少，相当于完整模型超出随机的多大比例 |
| 日期 | 2026-11-22（TUEV，自然网格 CHB-MIT）；2026-12-04（CHB-MIT enriched，双轴） |
| 数据与协议 | TUEV shared16（29,421）；CHB-MIT enriched（17,386）；旧审计另有 CHB-MIT 自然网格（17,224） |
| 模型 | 加权 L2 逻辑回归；PAC 特征与五组同维高斯特征（seed 4311–4315）用同一套拟合。完整模型分数：TUEV 用 2026-10 重建 seed 0（`ad7761798165111082e2`，κ 0.6932，checkpoint `8da3e24c9eed68d67c8a4cc64ecdfc4cb1ab67cf6d9081cc9a285b79d101048f`）；CHB-MIT enriched 用五个双轴 checkpoint 的训练记录分数 |
| 硬件 | CPU |
| 指标 | TUEV κ；CHB-MIT 梯形 PR-AUC；Closure 定义见 1.2 |
| 来源 | [TUEV 审计](../experiments/audits/cfc-pac-closure-20261122.md) · [CHB-MIT enriched 审计](../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) · [基线 Closure JSON](../experiments/audits/pac-readout-chbmit-twoaxis-20261204-baseline-closure.json) |

TUEV（PAC-only 0.3437，随机均分 −0.0007）：

| 模型 | 完整模型 κ | Closure |
|---|---:|---:|
| CfFT（双轴，seed 0 重建） | 0.6932 | 49.6% |
| TFM | 0.5216 | 65.9% |
| CBraMod | 0.6769 | 50.8% |
| LaBraM | 0.6013 | 57.2% |

CHB-MIT enriched（PAC-only 测试 0.18675，验证 0.03215；高斯均值 0.01704）：

| 模型 | 完整模型 PR-AUC（训练记录） | Closure |
|---|---:|---:|
| Measured s0 | 0.60466 | 28.9% |
| No rotation s0 | 0.66454 | 26.2% |
| 5 s measured s0 | 0.58294 | 30.0% |
| Measured s2 | 0.62376 | 28.0% |
| No rotation s2 | 0.65039 | 26.8% |

**结论：** PAC 单独就有明显高于随机的预测力（TUEV 约为完整模型提升的一半，CHB-MIT enriched 约 26–30%）。

**注意：**
- 这里预先固定三组 PAC，不是原文（Tang 等）以 Probe 和 Erase 确认特征集后的完整版 Closure。
- CHB-MIT enriched 的 PAC 减高斯差 0.16971，按记录配对重采样的 95% 区间 [0.07453, 0.30981]，只描述两位测试患者的记录间变异。验证集 PAC-only 只有 0.03215。
- 旧审计里 CHB-MIT 自然网格的数字（PAC-only 0.1044，随机 0.0072）是特征层面的，可以引用；但它的 “CfFT 完整模型 0.4857、Closure 20.3%” 一行用的是**三轴** checkpoint，不是本线结果。
- 同一 Closure 分子配不同完整模型，比例的差异只来自分母。

<a id="a3"></a>

#### A3. 不同模型的 PAC 读出（发布权重和任务微调权重）

| 项 | 内容 |
|---|---|
| 问题 | 现有模型的 tokenizer 和 encoder 里，PAC / AAC 的线性可读性有多少 |
| 日期 | 2026-11-15（发布权重 40 格）、2026-11-16（tokenizer 表、微调权重） |
| 数据与协议 | TUEV shared16 测试 29,421（CHB-MIT 行见注意） |
| 模型 | TFM、CBraMod、LaBraM 用作者发布的权重；CfFT 用项目固定的从头训练 checkpoint（TUEV：2026-10 重建 seed 0，`8da3e24c…`）。微调表用官方预训练后在目标任务上微调的 CBraMod / LaBraM，seed 0 |
| 读出 | 冻结模型；对非隐藏维取平均；岭回归 α ∈ {0.1, 1, 10, 100}，验证集选 α 和 encoder 层；目标为 18 相位箱 Tort MI（三组 PAC）和两组包络相关（AAC），各 6 个通道摘要 |
| 硬件 | 145 GPU 4–7 |
| 指标 | 测试 R²，逐摘要截零后平均 |
| 来源 | [比较表](../experiments/audits/cfc-stage-comparison-20261116.md) · [encoder CSV](../experiments/audits/cfc-released-40-20261115.csv) · [tokenizer CSV](../experiments/audits/cfc-tokenizer-pac-20261116.csv) · [微调权重](../experiments/audits/finetuned-cfc-readout-20261116.md) · 方法说明 [PAC_PROBE.md](PAC_PROBE.md) |

TUEV，PAC 格为 tokenizer → 验证集选出的 encoder 层，AAC 只有 encoder：

| 模型 | PAC δ–β | PAC θ–γ | PAC α–γ | AAC θ–γ | AAC δ–γ |
|---|---:|---:|---:|---:|---:|
| TFM | 0.421 → 0.537 | 0.292 → 0.333 | 0.333 → 0.342 | 0.531 | 0.527 |
| CBraMod | 0.151 → 0.383 | 0.000 → 0.379 | 0.122 → 0.385 | 0.526 | 0.508 |
| LaBraM | 0.083 → 0.283 | 0.005 → 0.362 | 0.027 → 0.305 | 0.520 | 0.420 |
| CfFT（双轴） | 0.391 → 0.589 | 0.209 → 0.378 | 0.211 → 0.414 | 0.455 | 0.452 |

任务微调的 CBraMod / LaBraM（TUEV）：tokenizer PAC δ–β / θ–γ / α–γ 为 CBraMod 0.007 / 0.000 / 0.101，LaBraM 0.087 / 0.011 / 0.025；encoder_peak 为 CBraMod 0.469 / 0.295 / 0.333，LaBraM 0.312 / 0.206 / 0.226。

**分层比较。** 上表中，CBraMod 和 LaBraM 在 token 层的 δ–β 读出低于这里的 CfFT 重建版，TFM 最高。四个模型在验证集选出的编码器层均有更高的 δ–β 读出，其中 CfFT 最高。结果只描述这些权重和读出端点。

**注意：**
- 原表的 CHB-MIT 部分：CfFT 行是三轴 checkpoint（自然网格），Demod-WE 行属于另一条线，本页不收。基线三行的 CHB-MIT 数字见原审计。
- TFM 的 tokenizer 端点在这里是量化向量；擦除实验（[D1](#d1)）里的 TFM tokenizer 端点是码本查找后的分类器嵌入，两者不是同一位置。
- 另有 TFM 自己复现 checkpoint 的读出（TUEV tokenizer 0.458 / 0.397 / 0.309），见 [PAC_PROBE.md](PAC_PROBE.md) 和 [JSON](../experiments/audits/real-eeg-pac-tfm-20261115.json)。

### (b) 算子能不能测到 PAC

<a id="b1"></a>

#### B1. 已知 PAC 的合成测量（原版 0.25 s）

| 项 | 内容 |
|---|---|
| 问题 | 给定已知耦合的合成信号，原版测量分支（滤波 → Hilbert → 局部矩 Z）能否定位、跟踪强弱、恢复相位、区分有无耦合 |
| 日期 | 2026-11-18 |
| 数据 | 合成信号 34,500 条，200 Hz，5 s；强度 0.2 / 0.4 / 0.6 / 0.8，偏好相位 0 / 90 / 180 / 270°；噪声 clean / 10 dB / 0 dB；负例为恒包络和独立包络起伏 |
| 模型 | TUEV 主 checkpoint（measured，seed 2），SHA-256 `1fb2b132f935d890373f38f47ee2b5e99c796b3d5d9b76773c74b94b3e8b1a3c`。只截取 token 构建之前的 Z，不运行内容投影、旋转、encoder |
| 训练 | 无 |
| 硬件 | Mac mini CPU，4 线程，约 25.8 秒 |
| 指标 | 定位正确率；强弱相关 ρ；每 patch 相位误差；区分耦合与独立包络起伏的 AUC（0.5 为随机） |
| 来源 | [说明](../experiments/audits/pac-measurement/README.md) · [结果与解读](../experiments/audits/pac-measurement/analysis-report.md) · [逐条件 CSV](../experiments/audits/pac-measurement/conditions.csv) · [独立核查](../experiments/audits/pac-measurement/independent-check.json) |

无噪声，保留全部 20 个 patch：

| 频带对 | 定位正确率 | 强弱相关 ρ | 每 patch 相位误差 | 区分耦合 AUC | 整段参照 AUC |
|---|---:|---:|---:|---:|---:|
| delta_beta | 56.9% | 0.791 | 27.37° | 0.526 | 0.913 |
| theta_gamma | 75.3% | 0.968 | 3.22° | 0.661 | 0.983 |
| alpha_gamma | 54.6% | 0.895 | 2.59° | 0.652 | 0.987 |

**结论：** 0.25 s 的局部矩对耦合有响应、能跟踪强弱，但区分耦合与独立包络起伏的能力有限（AUC 0.53–0.66）；同一批滤波输出用整段 5 s 统计可达 0.91–0.99。不能说原版已经可靠地恢复 PAC。

**注意：** “整段参照”是离线核查，不是模型结果。合成测量只说明 Z 对设定耦合的响应，不说明真实 EEG 里的耦合是生理性的。10 dB 和 0 dB 结果见审计。

<a id="b2"></a>

#### B2. 0.25 s 与 5 s 窗口

| 项 | 内容 |
|---|---|
| 问题 | 把局部 PAC 矩的窗口从 0.25 s 加到 5 s，测量是否更准，临床分数和可读性有什么变化 |
| 日期 | 2026-12-02（TUEV），2026-12-03（CHB-MIT） |
| 数据与协议 | TUEV shared16（29,421）；CHB-MIT enriched（17,386） |
| 模型 | [tuev-pac5s.yaml](../configs/model/tuev-pac5s.yaml)：相对 `tuev-scratch.yaml` 只把 `pac_patch_len` 从 50 改为 1000（已逐键核对，另只差 `name` 和 `group`）。内容 token 仍是 0.25 s；同一份 5 s 的 Z 由 20 个 token 共用。参数量 1,224,486。[chbmit-pac5s.yaml](../configs/model/chbmit-pac5s.yaml)：`pac_patch_len` 1000，每段 10 s 有两个 5 s 的 Z |
| 训练与 seed | seed 0，20 epoch，主配方 |
| 硬件 | 145 GPU 4（RTX 6000 Ada） |
| 记录 | TUEV 5 s：`c1c3ed0bc619238e9d4c`，checkpoint `1498ffb00b141d1926e6d7e9e14de709f4074f69ee6dc6dbebcfe63d13993a3f`；对照 `ad7761798165111082e2`（`8da3e24c…`）。CHB-MIT 5 s：`be29fbaac096105d8a99`，checkpoint `84ee8fec90fd466cf134587abac258ce37d124296431809c7ab396dbcf82f4b1`；对照 `48fea7d9a2325051cf61` |
| 来源 | [审计](../experiments/audits/pac-window-5s-20261203.md) · [JSON](../experiments/audits/pac-window-5s-20261203.json) |

| TUEV | 0.25 s（对照） | 5 s |
|---|---:|---:|
| 测试集 κ | 0.6932 | 0.6964 |
| balanced acc | 0.6124 | 0.5885 |
| weighted F1 | 0.8384 | 0.8376 |
| 最佳验证集 κ | 0.5865 | 0.5907 |

合成信号（无噪声），每个模型用自己训练出的滤波器和自己的窗口：

| 频带对 | AUC 0.25 s | AUC 5 s | 相位误差 0.25 s | 相位误差 5 s |
|---|---:|---:|---:|---:|
| δ–β | 0.525 | 0.909 | 27.4° | 1.7° |
| θ–γ | 0.662 | 0.981 | 3.3° | 0.3° |
| α–γ | 0.723 | 0.994 | 2.2° | 0.5° |

TUEV 读出（Tort MI 目标，测试 R²，括号内为验证集）：

| 层 | 频带对 | 0.25 s | 5 s |
|---|---|---:|---:|
| tokenizer | δ–β | 0.391 (0.000) | 0.375 (0.000) |
| tokenizer | θ–γ | 0.209 (0.000) | 0.297 (0.000) |
| tokenizer | α–γ | 0.211 (0.035) | 0.228 (0.111) |
| encoder | δ–β | 0.589 (0.014) | 0.665 (0.119) |
| encoder | θ–γ | 0.378 (0.089) | 0.281 (0.256) |
| encoder | α–γ | 0.414 (0.175) | 0.378 (0.253) |

| CHB-MIT enriched | 0.25 s（对照） | 5 s |
|---|---:|---:|
| 测试集 PR-AUC | 0.6047 | 0.5829 |
| balanced acc | 0.5524 | 0.5778 |
| AUROC | 0.9128 | 0.8834 |
| 最佳验证集 PR-AUC | 0.5644 | 0.4606 |

**结论：** 5 s 窗口在合成信号上测得准得多（AUC 0.91–0.99），但 TUEV κ 只差 0.003（不能说更好，只能说没有掉），CHB-MIT 低 0.022。主模型保留 0.25 s。

**注意：**
- 单次训练。κ 差 0.003 小于该配置三个 seed 的标准差 0.014。
- 表中 0.25 s 的合成 AUC（0.525 / 0.662 / 0.723）来自对照 checkpoint（重建 seed 0），与 B1 主 checkpoint（seed 2）的 0.526 / 0.661 / 0.652 不是同一组权重。
- tokenizer 层的验证集 R² 接近 0，窗口加长没有解决。
- 另有 1 s 窗口（`pac_patch_len: 200`，2026-09）的记录，见 [F2](#f2)。

<a id="b3"></a>

#### B3. 新 CFC 算子和早期合成探针系列（历史）

2026-10-28 到 11-05 的算子开发期记录，不再作为当前证据引用，只列出位置。数字在各自记录里，结果之间的生成器、噪声定义和算子版本不同，不能合并。

| 系列 | 内容 | [studies.csv](../experiments/studies.csv) 中的 `study` 和记录数 | 说明文档 |
|---|---|---|---|
| CFC 算子验证 | 双谐波回归算子的恢复、检出、NumPy 独立复算、频率和长度覆盖 | `autoresearch-cfc-v2-20261028`（44），`autoresearch-pac-20261028`（20） | [CFC_OPERATOR.md](CFC_OPERATOR.md)；`review/CFC_OPERATOR_*.json` |
| 合成曲线 token 读出 | 冻结 token 能否恢复合成 PAC 曲线；full-token 残差研究；内容融合；单路径；Candidate C / D / E / F 筛选 | `autoresearch-pac-token-20261103`（108），`pac-content-fusion-20261103`（10），`frozen_probe`（40） | [PAC_PROBE.md](PAC_PROBE.md) |
| 幻灯片评估 | 2026-11-13 报告用的评估行 | `pac-slides-eval-20261113`（12） | `presentations/pac.pptx` |

这些系列引出的临床运行（CFC reference、H1/H2、direct）在 [F5](#f5)。

### (c) PAC 有没有被写进 token

<a id="c1"></a>

#### C1. tokenizer 消融的 PAC 读出（TUEV，seed 2）

| 项 | 内容 |
|---|---|
| 问题 | 四种 token 构造方式下，tokenizer 输出里的 PAC 线性可读性如何 |
| 日期 | 2026-11-13 |
| 数据与协议 | TUEV shared16；训练 68,445 / 验证 15,487 / 测试 29,421 全部保留 |
| 模型 | 2026-09 的四个 seed 2 checkpoint，训练配置只差运行名和 `pac_token_mode`（已用台账 `config_json` 逐键核对）：`measured`、`own`、`magnitude`（运行名 weight）、`identity` |
| 读出 | 位置编码之前的冻结前端输出；其余同 [A3](#a3)；只读 tokenizer |
| 硬件 | 145 |
| checkpoint SHA-256 | measured `1fb2b132f935d890373f38f47ee2b5e99c796b3d5d9b76773c74b94b3e8b1a3c`；own `6c0d902eb189245006939e6a052e25aefabfe6c33b88f1ca9fd4243d6b6a9409`；weight `ab177b0da16356ae4741f33d3e9a4ce3bc972bea41ccaff1e9c6bcc8b6040901`；identity `79a451680753c0df88eb770ca8802690de3d2e955fb37cdabaa48d774a7772ba` |
| 台账记录 | `55ab79f81fa6a6377b3e` / `abd035fcc31537b9e622` / `195d7f4cb940a1233a26` / `b2b022d79e77cb132bfd` |
| 来源 | [JSON](../experiments/audits/pac-token-readout-twoaxis-20261113.json) · [PAC_PROBE.md “Matched two-axis tokenizer readout”](PAC_PROBE.md#matched-two-axis-tokenizer-readout-2026-11-13) |

| tokenizer | TUEV κ | δ–β PAC R² | θ–γ PAC R² | α–γ PAC R² |
|---|---:|---:|---:|---:|
| Measured rotation | 0.7134 | 0.4444 | 0.2568 | 0.2307 |
| Own-phase | 0.6005 | 0.0576 | 0.0000 | 0.1493 |
| Weights-only | 0.6618 | 0.3323 | 0.2199 | 0.1920 |
| No rotation | 0.6991 | 0.1539 | 0.0586 | 0.1126 |

**结论：** measured rotation 的 tokenizer 三组 PAC 都最可读；不旋转明显更低。

**注意：** 单 seed。本表不含验证集 R²；同一读出在另一组 checkpoint 上验证集 R² 接近 0（见 [B2](#b2) 的读出表），所以测试 R² 的绝对值要谨慎读。2026-12-13 的 feature profile（[C5](#c5)）换了目标定义和区间估计，是更严格的版本。

<a id="c2"></a>

#### C2. 固定参考读出：旋转与不旋转，含 encoder（TUEV，seed 0）

| 项 | 内容 |
|---|---|
| 问题 | 同 C1，但同时看 tokenizer 和 encoder |
| 日期 | 2026-11-10 |
| 数据与协议 | TUEV shared16 测试 29,421 |
| 模型 | measured：2026-10 重建 seed 0（κ 0.693214，`8da3e24c9eed68d67c8a4cc64ecdfc4cb1ab67cf6d9081cc9a285b79d101048f`）；identity：2026-09 seed 0（`bcf7c8a9e9613766d1ee495530af1641af71344b9fba484b96bf85495f7b4df1`）。两者核心设置相同，但来自不同训练批次 |
| 硬件 | 145 GPU 4–7 |
| 来源 | [PAC_PROBE.md “Fixed reference”](PAC_PROBE.md#fixed-reference-for-real-eeg-pac-readouts-2026-11-10) · [JSON](../experiments/audits/pac-guidance-readout-20261110.json) |

| PAC | Token measured | Token identity | Encoder measured | Encoder identity |
|---|---:|---:|---:|---:|
| delta-beta | 0.391 | 0.118 | 0.589 | 0.689 |
| theta-gamma | 0.209 | 0.035 | 0.378 | 0.291 |
| alpha-gamma | 0.211 | 0.062 | 0.414 | 0.405 |

**结论：** tokenizer 层旋转更可读；encoder 层 δ–β 反而是不旋转更高。

**注意：** 原表的 CHB-MIT 行是三轴 checkpoint，不收。measured 和 identity 不是同一批训练。

<a id="c3"></a>

#### C3. CHB-MIT 双轴读出

| 项 | 内容 |
|---|---|
| 问题 | 双轴模型在 CHB-MIT 上，旋转是否也让 PAC 更可读 |
| 日期 | 2026-12-04 |
| 数据与协议 | CHB-MIT enriched：训练 316,205 / 验证 21,184 / 测试 17,386（10 s 窗口，chb23 和 chb24，31 条记录）；manifest `3c9979b8fb0a00e9f0d49fbe07bba7a6572b757c0a13ed21fa21438913e43842` |
| 模型 | 五个双轴 checkpoint：measured 和 identity 各 seed 0、2（2026-09），以及 5 s measured seed 0（[B2](#b2)） |
| 读出 | 同 [A3](#a3)；每个频带对独立用验证集选 α 和层；六层都是候选 |
| 硬件 | 145 GPU 4–7，全部任务合计 3.920 GPU 小时 |
| 来源 | [审计](../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) · [JSON](../experiments/audits/pac-readout-chbmit-twoaxis-20261204.json) |

每格为测试 R² [验证 R²]：

| 模型 | Tokenizer δβ | Tokenizer θγ | Tokenizer αγ | Encoder δβ | Encoder θγ | Encoder αγ | Checkpoint SHA-256 |
|---|---|---|---|---|---|---|---|
| Measured s0 | 0.220 [0.166] | 0.150 [0.153] | 0.000 [0.000] | 0.448 [0.315] | 0.311 [0.341] | 0.002 [0.108] | `27614e8b…74eb06` |
| No rotation s0 | 0.087 [0.093] | 0.060 [0.181] | 0.000 [0.000] | 0.273 [0.112] | 0.286 [0.431] | 0.022 [0.325] | `232f600b…a2e4f8` |
| 5 s measured s0 | 0.342 [0.021] | 0.098 [0.000] | 0.000 [0.000] | 0.496 [0.291] | 0.279 [0.300] | 0.000 [0.042] | `84ee8fec…82f4b1` |
| Measured s2 | 0.184 [0.161] | 0.184 [0.180] | 0.000 [0.000] | 0.408 [0.290] | 0.200 [0.290] | 0.000 [0.020] | `18602e4f…1492d4` |
| No rotation s2 | 0.089 [0.093] | 0.058 [0.182] | 0.000 [0.000] | 0.328 [0.180] | 0.329 [0.462] | 0.145 [0.291] | `4832af0f…970f01` |

完整 SHA-256 见审计。

**结论：** 两个 seed 上，measured 的 tokenizer 对 δ→β 和 θ→γ 的测试 R² 都高于不旋转；α→γ 在所有模型的 tokenizer 上都是 0.000。

**注意：** 可读性更高并没有换来更高的临床分数：CHB-MIT 上不旋转的 PR-AUC 更高（[F1](#f1)）。五个标准基线在 enriched 协议下没有找到可绑定的 checkpoint，所以没有基线的 enriched 读出。

<a id="c4"></a>

#### C4. ISRUC 读出

| 项 | 内容 |
|---|---|
| 问题 | 睡眠数据上 CfFT 的 PAC 可读性 |
| 日期 | 2026-11-10（三组 PAC）；2026-11-15 提交五特征扩展 |
| 数据与协议 | ISRUC，按单个 30 s epoch 展开：训练 69,420 / 验证 9,360 / 测试 8,700 |
| 模型 | CfFT seed 0，checkpoint `1cb82e40e083b9f10121ffba770eb48b043fef0f12f8d3323c63c0204bf4072c` |
| 硬件与任务 | Torch L40S，job 23084042（完整读出，7 分 31 秒）；扩展 job 23228812 |
| 来源 | [PAC_PROBE.md “ISRUC extension”](PAC_PROBE.md#isruc-extension-on-torch-2026-11-10) · [JSON](../experiments/audits/real-eeg-pac-isruc-20261110.json) |

| PAC 特征 | Tokenizer 测试 R² | Encoder 测试 R² | 验证集选的 encoder 层 |
|---|---:|---:|---|
| delta→beta | .228 | .219 | 6 |
| theta→gamma | .153 | .237 | 3 |
| alpha→gamma | .140 | .183 | 6 |

**结论：** ISRUC 上三组 PAC 在 tokenizer 层都可读（0.14–0.23）。

**注意：** γ 带用 30–45 Hz。没有 CBraMod / LaBraM 的 ISRUC 权重，所以没有同条件对照。五特征扩展（加两组 AAC，γ 30–35 Hz）在 JSON 里的状态是 `submitted_pending_allocation`，本次没有找到它的结果，**未核实是否完成**。

<a id="c5"></a>

#### C5. TUEV feature profile（预注册）

| 项 | 内容 |
|---|---|
| 问题 | H1：旋转把 PAC 写进 tokenizer（Δ 的区间下界 > 0）。H2：其他五类特征的可读性不降超过 0.02 |
| 日期 | 预注册 2026-12-13；运行 2026-12-13 23:08 到 12-14 03:40（+08:00） |
| 数据与协议 | TUEV shared16 测试 29,421 |
| 模型 | rotation = 主模型；identity = 同配置不旋转；seed 0 和 2，均为 2026-09 的 checkpoint |
| checkpoint SHA-256 | rot-s0 `e6529e504aeb76b541d9e9090914baf98ad625415591f8e913a0cfdbcca1a0bb`；id-s0 `bcf7c8a9e9613766d1ee495530af1641af71344b9fba484b96bf85495f7b4df1`；rot-s2 `1fb2b132f935d890373f38f47ee2b5e99c796b3d5d9b76773c74b94b3e8b1a3c`；id-s2 `79a451680753c0df88eb770ca8802690de3d2e955fb37cdabaa48d774a7772ba` |
| 读出 | 冻结岭回归；目标是 Tang 的 63 个描述量，分七组（PAC X001–X003、AAC X004–X005、频域、时域、时频、复杂度、跨通道），目标数组为 2026-12-08 提取的版本 |
| 硬件 | 145 CPU，四个提取进程各 4 线程，63.1 CPU 核时，0 GPU 小时 |
| 指标 | 测试 R²；Δ = rotation − identity；配对块 bootstrap（块 368 窗口，2,000 次）95% 区间 |
| 来源 | [审计](../experiments/audits/feature-profile-tuev-20261213.md) · [预注册](../experiments/audits/feature-profile-preregistration-20261213.md) · [JSON](../experiments/audits/feature-profile-tuev-20261213.json) |

tokenizer（预注册范围）：

| 组 | s0 Rotation | s0 Identity | s0 ΔR² [95% CI] | s2 Rotation | s2 Identity | s2 ΔR² [95% CI] |
|---|---:|---:|---|---:|---:|---|
| PAC (X001–X003) | 0.224 | 0.068 | +0.156 [+0.053, +0.242] | 0.239 | 0.097 | +0.142 [+0.083, +0.190] |
| AAC (X004–X005) | 0.103 | 0.065 | +0.038 [-0.036, +0.148] | 0.148 | 0.087 | +0.061 [+0.006, +0.134] |
| Frequency | 0.209 | 0.138 | +0.072 [-0.016, +0.249] | 0.340 | 0.170 | +0.170 [+0.076, +0.250] |
| Time domain | 0.162 | 0.053 | +0.109 [+0.071, +0.163] | 0.212 | 0.041 | +0.171 [+0.127, +0.211] |
| Time–frequency | 0.082 | 0.051 | +0.031 [-0.000, +0.115] | 0.093 | 0.059 | +0.034 [+0.010, +0.090] |
| Complexity | 0.123 | 0.080 | +0.043 [-0.024, +0.219] | 0.181 | 0.095 | +0.087 [+0.012, +0.195] |
| Cross-channel | 0.133 | 0.029 | +0.104 [+0.056, +0.156] | 0.141 | 0.037 | +0.104 [+0.067, +0.140] |

encoder peak（探索性）的 PAC 一行：s0 0.396 对 0.426，Δ −0.029 [−0.107, +0.056]；s2 0.394 对 0.481，Δ −0.087 [−0.108, −0.058]。其余各组 identity 都不低于 rotation，完整表见审计。

**结论：** H1 在两个 seed 都成立。H2 在 seed 2 成立；在 seed 0 复杂度一组的区间下界 −0.024 低于 −0.02 的界（点估计为正），判为不成立。没有哪一组在两个 seed 都不成立。在 encoder peak 方向相反：不旋转读得至少一样好。

**注意：**
- 复杂度组里的 C004（`complexity_03`）的通道最小值在所有划分里是常数，截零后的 R² 对所有模型和打乱对照都是 1，使复杂度组的 R² 在两臂都抬高 0.024，不改变任何 Δ。读出按预注册执行，没有修改。
- 这里的 PAC 目标和通道摘要（mean、SD、min、max、median、IQR）与 C1–C3 的定义（mean、std、median、q25、q75、max）不同，R² 不能直接对比。
- 第一次尝试在 145 的 GPU 0–3 上被守护进程终止；Torch 的 Slurm 任务（26470098 / 26470099，26476978 / 26476979）没有开始就取消了。结果来自 145 的 CPU 运行。

### (d) 模型有没有用到它

<a id="d1"></a>

#### D1. 冻结模型的 PAC 擦除

| 项 | 内容 |
|---|---|
| 问题 | 在冻结的任务模型里减去可读的 PAC 子空间，预测是否变化；相对打乱目标和随机子空间的对照如何 |
| 日期 | 2026-11-21/22（四个模型，TUEV 与自然网格 CHB-MIT）；2026-12-04（双轴，CHB-MIT enriched） |
| 数据与协议 | TUEV shared16（29,421）；CHB-MIT enriched（17,386） |
| 模型 | CfFT TUEV：2026-10 重建 seed 0，`8da3e24c9eed68d67c8a4cc64ecdfc4cb1ab67cf6d9081cc9a285b79d101048f`（κ 0.6932）。CfFT CHB-MIT enriched：measured seed 0，`27614e8b53f40a23f0bfae00c47e5b496bf924bb709ffe801b3ba5945c74eb06`。基线为 TFM、CBraMod、LaBraM 的任务 checkpoint |
| 干预 | 在训练集上拟合三组 PAC 目标的联合子空间，从每个 token 里减去池化表示在该子空间上的投影。对照：打乱目标拟合的子空间 1 个，同秩随机子空间 5 个。encoder 层按验证集 PAC 读出选择 |
| 硬件 | 145（一个 CBraMod TUEV 评估在 lenovo） |
| 指标 | TUEV κ；CHB-MIT 梯形 PR-AUC |
| 来源 | [四模型审计](../experiments/audits/cfc-erase-20261122.md) · [JSON](../experiments/audits/cfc-erase-20261122.json) · [CHB-MIT enriched 审计](../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) |

TUEV：

| 模型 | 阶段 | 位置 | 秩 | 原模型 | 擦除 PAC | 打乱目标 | 随机均值 [范围] |
|---|---|---|---:|---:|---:|---:|---:|
| CfFT | encoder | layer_04 | 18 | 0.6932 | 0.4629 | 0.4711 | 0.6958 [0.6943, 0.6987] |
| TFM | encoder | layer_04 | 18 | 0.5216 | 0.4746 | 0.4857 | 0.5041 [0.4793, 0.5174] |
| CBraMod | encoder | layer_10 | 18 | 0.6769 | 0.4642 | 0.4664 | 0.6755 [0.6725, 0.6793] |
| LaBraM | encoder | layer_12 | 13 | 0.6013 | 0.0000 | 0.0000 | 0.6000 [0.5976, 0.6017] |
| CfFT | tokenizer | tokenizer | 16 | 0.6932 | 0.6924 | 0.6921 | 0.6935 [0.6920, 0.6962] |
| TFM | tokenizer | 码本查找后的嵌入 | 18 | 0.5216 | 0.3713 | 0.3490 | 0.4995 [0.4571, 0.5287] |
| CBraMod | tokenizer | tokenizer | 13 | 0.6769 | 0.1725 | 0.1720 | 0.6751 [0.6730, 0.6783] |
| LaBraM | tokenizer | tokenizer | 16 | 0.6013 | 0.5949 | 0.6026 | 0.5977 [0.5953, 0.5993] |

CHB-MIT enriched，双轴 measured seed 0：

| 位置 | 秩 | 原模型复算 | 擦除 PAC | 打乱目标 | 随机均值 [范围] |
|---|---|---|---|---|---|
| tokenizer | 13 | 0.60466 | 0.60179 | 0.60182 | 0.60418 [0.60338, 0.60492] |
| layer_04 | 11 | 0.60466 | 0.61440 | 0.61512 | 0.60500 [0.60354, 0.60686] |

**结论：** CfFT 在 tokenizer 层擦除 PAC 几乎不改变分数。encoder 层擦除后大幅下降，但打乱目标的擦除产生同样大的下降，所以不能把下降归因于 PAC。擦除实验没有给出“模型使用 PAC”的证据。

**注意：** 原审计的 CfFT CHB-MIT 行（自然网格，0.4857）是三轴 checkpoint，不收。TUEV 没有窗口到记录的映射，只有点估计。CHB-MIT enriched 上，打乱目标减 PAC 擦除的差在 tokenizer 为 +0.00003 [−0.00238, +0.00174]，在 layer_04 为 +0.00071 [−0.00059, +0.00286]。

<a id="d2"></a>

#### D2. 打乱耦合（把别的窗口的耦合张量给当前窗口）

属于 [G1 来源归因](#g1) 的 Q3。

| 项 | 内容 |
|---|---|
| 问题 | 旋转模型在测试时换成另一窗口的耦合，分数掉多少；与不旋转的 checkpoint 相比如何 |
| 日期 | 2026-12-13 23:16 到 12-14 03:02（+08:00） |
| 数据与协议 | TUEV shared16 测试 29,421 |
| 模型 | rot-s0、rot-s2、id-s0、id-s2（SHA-256 同 [C5](#c5)） |
| 干预 | `scripts/experiments/source_attribution_logits.py`，固定置换（seed 20261213，batch 32）；不重新训练 |
| 硬件 | Mac mini CPU，28.1 核时，0 GPU 小时 |
| 指标 | κ、各类召回率和一对多 AUC；块 bootstrap（368 窗口，2,000 次）95% 区间 |
| 来源 | [审计](../experiments/audits/tuev-source-attribution-20261213.md) · [方案](../experiments/audits/source-attribution-plan-20261213.md) · [JSON](../experiments/audits/tuev-source-attribution-20261213.json) |

| seed | κ 真实耦合 | κ 打乱 | κ 不旋转 checkpoint | 记录的测试 κ（旋转 / 不旋转） |
|---|---|---|---|---|
| 0 | 0.685 [0.623, 0.738] | 0.173 [0.108, 0.251] | 0.616 [0.554, 0.678] | 0.6846 / 0.6164 |
| 2 | 0.713 [0.664, 0.759] | 0.182 [0.108, 0.265] | 0.699 [0.633, 0.754] | 0.7134 / 0.6991 |

打乱后 SPSW、GPED、PLED、EYEM 的召回率降到 0.000–0.034，BCKG 的召回率上升（0.913 → 0.972，0.940 → 0.993）。各类的召回率和 AUC 表见审计。

**结论：** 模型依赖“耦合张量与本窗口匹配”。打乱后模型几乎把所有窗口判为背景。

**注意：** 别的窗口的耦合不只是去掉了本窗口的 PAC：旋转角不再匹配它所乘的相位特征，所有被旋转的 token 都变了，而且这种输入模型训练时没见过。所以这个实验说明依赖匹配，不说明依赖的是该类别自己的 PAC 信息。按预注册规则，六个类别和三个来源全部判为“使用 PAC”，规则没能区分来源。

<a id="d3"></a>

#### D3. 同类内替换耦合（事后对照）

记录在 [G2 机制图](#g2) 的审计里。

| 项 | 内容 |
|---|---|
| 问题 | 给每个窗口换上同类别另一窗口的耦合：如果模型用的是类别层面的 PAC 统计，分数应当基本保留 |
| 日期 | 2026-12-14 |
| 数据与协议 | TUEV shared16 测试 29,421 |
| 模型 | rot-s0、rot-s2；对照为 D2 的随机打乱臂和不旋转 checkpoint |
| 干预 | 单类别 batch（32），每个窗口取同 batch 前一个窗口的耦合；`source_attribution_logits.py --coupling same_class`；`paclock_bench` 用 `48406c7` 的快照 |
| 硬件 | Mac mini CPU，约 8.5 核时 |
| 来源 | [审计](../experiments/audits/tuev-mechanism-grid-20261214.md#same-class-swap-post-hoc-control) · [JSON](../experiments/audits/tuev-mechanism-grid-20261214.json) |

| seed | κ 真实 | κ 同类替换 | κ 随机打乱 | κ 不旋转 | 真实 − 同类 | 同类 − 打乱 | 同类 − 不旋转 |
|---|---|---|---|---|---|---|---|
| 0 | 0.685 [0.623, 0.738] | 0.245 [0.183, 0.315] | 0.173 [0.108, 0.251] | 0.616 [0.554, 0.678] | +0.440 [+0.353, +0.512] | +0.072 [+0.051, +0.096] | −0.372 [−0.451, −0.289] |
| 2 | 0.713 [0.664, 0.759] | 0.253 [0.181, 0.325] | 0.182 [0.108, 0.265] | 0.699 [0.633, 0.754] | +0.460 [+0.378, +0.530] | +0.071 [+0.039, +0.104] | −0.446 [−0.523, −0.350] |

病理类召回率：同类替换 0.037 / 0.050，真实 0.498 / 0.547（seed 0 / 2）。同类耦合比随机打乱多帮到的类别：GPED 和 EYEM（召回率和 AUC）、PLED（只有召回率）。

**结论：** 同类的耦合只比随机打乱高约 0.07，远低于不旋转的 checkpoint。模型依赖的是本窗口自己的耦合，类别典型的耦合恢复不了多少；D2 的下降不能用类别层面的 PAC 统计解释。

**注意：** 事后对照，没有在来源归因方案里预注册（在机制图方案里先写明再读结果）。不匹配的耦合张量对模型是训练分布之外的输入，所以它衡量的是对“窗口匹配的耦合”的依赖，不是 PAC 含有多少标签信息。

### (e) 主模型的临床结果

<a id="e1"></a>

#### E1. 主模型在各数据集上的结果

| 项 | 内容 |
|---|---|
| 问题 | 双轴 CfFT（measured rotation，1.2M 参数，不预训练）在各数据集的测试分数 |
| 日期 | 2026-09（`range_twoaxis_measured_20260917`）；TUEV 重建 2026-10-22；TUEV 主 checkpoint 确定和复现检查 2026-11-23 |
| 模型 | 主模型（1.6 节）；`model_version` `cd8ca1e167e682dd` |
| 训练 | 主配方；每个数据集沿用各自的损失和验证设置（见各记录的 `config_json`） |
| 硬件 | amd（AMD Instinct MI210）；CHB-MIT 在 145 |
| 来源 | [two-axis.md 主模型一节](../experiments/two-axis.md#main) · [TUEV 主 checkpoint 审计](../experiments/audits/tuev-main-checkpoint-20261123.md) · [JSON](../experiments/audits/tuev-main-checkpoint-20261123.json) |

分数照抄 [two-axis.md](../experiments/two-axis.md#main)（四位小数）：

| 数据集 | 协议 | seed | 主指标 | 分数 | balanced acc | record_id |
|---|---|---:|---|---:|---:|---|
| TUEV | shared16_29421 | 0 | cohen_kappa | 0.6846 | 0.6366 | `491c3b552f8c14fbfcad` |
| TUEV | shared16_29421 | 1 | cohen_kappa | 0.6985 | 0.5782 | `930fc363622fe0f4f996` |
| **TUEV** | shared16_29421 | **2** | cohen_kappa | **0.7134** | 0.6404 | `55ab79f81fa6a6377b3e` |
| TUEV（2026-10 重建，145） | shared16_29421 | 0 | cohen_kappa | 0.6932 | 0.6124 | `ad7761798165111082e2` |
| TUEV（Torch A100 重训） | shared16_29421 | 2 | cohen_kappa | 0.6736 | 0.6374 | `45f54552dcdcf8d5522b` |
| CHB-MIT | legacy_enriched_17386 | 0 | pr_auc | 0.6047 | 0.5524 | `48fea7d9a2325051cf61` |
| CHB-MIT | legacy_enriched_17386 | 2 | pr_auc | 0.6238 | 0.6302 | `b9cffac1c80c09aa3090` |
| TUSZ | protocol_not_bound | 0 | pr_auc | 0.6581 | 0.6676 | `3a0d527cd2686f53f7ea` |
| IIIC | protocol_not_bound | 0 | cohen_kappa | 0.4665 | 0.5522 | `5debb59344678e8d4308` |
| ISRUC | protocol_not_bound | 0 | cohen_kappa | 0.7680 | 0.7921 | `bb3b9758768984586dd5` |
| TUAB | protocol_not_bound | 2 | auroc | 0.8843 | 0.8039 | `940d4d1fd52af260b58b` |
| Sleep-EDF | protocol_not_bound | 0 | cohen_kappa | 0.6840 | 0.6775 | `972ff053166858a0d174` |
| TUAR | protocol_not_bound | 0 | cohen_kappa | 0.7048 | 0.8055 | `ca32c729c4202cd824d6` |
| TUEP | protocol_not_bound | 0 | auroc | 0.7395 | 0.6459 | `827808e38bb8f4fdb1dc` |
| TUEP | protocol_not_bound | 1 | auroc | 0.7614 | 0.5887 | `ffb0ba4626f19eb004cb` |
| ADFD | protocol_not_bound | 1 | balanced_acc | 0.4764 | 0.4764 | `00ad695db26b261ac34e` |
| CAUEEG | protocol_not_bound | 2 | balanced_acc | 0.4807 | 0.4807 | `ad9386590f6b54d4c00c` |

TUEV 主 checkpoint（2026-11-23 起统一用它报告）：

| 项 | 内容 |
|---|---|
| 运行 | `tuev-range_twoaxis_measured_20260917`，seed 2，amd |
| 台账 | `55ab79f81fa6a6377b3e`；`model_version` `cd8ca1e167e682dd`；`recipe_id` `d803dadf8dc80958` |
| 选中 epoch | 5（台账 `peak_index`，从 0 计；验证集 κ 0.6387） |
| 测试集 | κ 0.7134 · balanced acc 0.6404 · weighted F1 0.8513 · accuracy 0.8534 |
| checkpoint SHA-256 | `1fb2b132f935d890373f38f47ee2b5e99c796b3d5d9b76773c74b94b3e8b1a3c` |
| 存放 | Hugging Face `JoniZz/CFM4EEG-checkpoint-archive`（`objects/1f/1fb2b132….bin`）；Mac mini `.local/legacy/checkpoints/objects/1fb2b132….pt` |
| 三个 seed | 测试 κ 0.6988 ± 0.0144（均值 ± 样本标准差）；验证 κ 0.6260 / 0.5971 / 0.6387 |
| 复现 | 2026-11-23 Torch A100 job 24157292 用当前代码重新评估三个 checkpoint，测试 κ 与记录的差都是 0。amd 训练代码快照与当前代码在固定 batch 上的初始化、输出、loss、梯度逐位相同 |

**结论：** 论文里 TUEV 用 seed 2 的 0.7134（三 seed 均值 0.6988 ± 0.0144）；其余数据集为单 seed。

**注意：**
- TUEV 有五条“主模型”记录，分数从 0.6736 到 0.7134，分别是三个 seed、一次重建和一次换机器重训。引用时必须带 record_id。重建记录 0.6932 是 Erase、Closure、固定参考读出和 5 s 对照用的 checkpoint；Torch 重训 0.6736 是 AAC 和注入对照的参照。
- 在 Torch 上重训的新方法或对照，应当和 Torch 上同配置的重训比较，不和 0.7134 比较。
- CHB-MIT 另有自然网格的原版对照 `27a336b8a88fcde6cc7a`（`cfft_original_control_20261104`），状态 `operator_stopped`，没有测试分数。
- TUSZ seed 0 在第 2 个 epoch 因 patience 停止（[F1](#f1) 的审计）。

<a id="e2"></a>

#### E2. 与同一流程内复现的基线比较

本卡保留早期基线均值。按 [D-088](4-decisions.md#d088) 选择的单次运行见[完整模型比较](1-motivation.md#benchmark)。例如 TUEV 上 REVE 的三次均值为 0.6846，现稿选用的单次得分为 0.7188，二者与 Couplet 0.7134 的高低关系不同。

| 项 | 内容 |
|---|---|
| 问题 | 在本项目共享的数据和评估流程内，CfFT 与复现的基线相比如何 |
| 数据与协议 | TUEV shared16；TUSZ（测试 46,091）；IIIC（15,780）；ISRUC（8,700 个 epoch）；CHB-MIT enriched（17,386） |
| 基线 | EEGNet、EEGConformer、SPaRCNet、ContraWR、CNN-Transformer、FFCL、ST-Transformer、BIOT、LaBraM、CBraMod、EEGPT、CSBrain、REVE、TFM-Tokenizer；每格是正式配置下全部已记录 seed 的均值（至少三个），从头训练和预训练两种里取均值较高者 |
| 指标 | TUEV / IIIC / ISRUC 为 κ；TUSZ / CHB-MIT 为梯形 PR-AUC |
| 来源 | [可比性审计](../papers/icml2027/evidence/comparability.md) · [main-table.csv](../papers/icml2027/evidence/main-table.csv)（87 格，252 条记录，含每格的 record_id、recipe_id、划分计数） · [main-table.tex](../papers/icml2027/evidence/main-table.tex) |

| 数据集和主指标 | CfFT 均值 ± 样本标准差 (n) | 最强基线 均值 ± 样本标准差 (n) | CfFT − 基线 |
|---|---:|---|---:|
| TUEV，κ | 0.7134 (1) | REVE 预训练 0.6846 ± 0.0389 (3) | +0.0287 |
| TUSZ，梯形 PR-AUC | 0.6581 (1) | FFCL 从头 0.5449 ± 0.0296 (3) | +0.1132 |
| IIIC，κ | 0.4665 (1) | REVE 预训练 0.4363 ± 0.0030 (3) | +0.0303 |
| ISRUC，κ | 0.7680 (1) | CBraMod 预训练 0.7540 ± 0.0077 (3) | +0.0140 |
| CHB-MIT enriched，梯形 PR-AUC | 0.6142 ± 0.0135 (2) | TFM-Tokenizer 预训练 0.6269 ± 0.0251 (3) | −0.0127 |

逐模型的完整表见 [main-table.tex](../papers/icml2027/evidence/main-table.tex)（带 † 的格是预训练初始化）。

**结论：** 四个数据集上单 seed 的 CfFT 高于最强基线的三 seed 均值，CHB-MIT enriched 上低 0.0127。

**注意：**
- 这是描述性的测试分数比较，不是隔离出的模型效应：各模型的验证子集、checkpoint 选择机会、训练配方和输入归一化不同（BIOT / TFM 用逐通道逐窗口 Q95，EEGPT 重采样到 256 Hz，等等）。TUSZ 的 +0.1132 尤其如此。
- CfFT 是单 seed（CHB-MIT 两个），基线是均值。TUEV 上 CfFT 三 seed 均值 0.6988 相对 REVE 0.6846 的差是 +0.0142（由上面两个来源数字相减得到，来源没有直接给出这个差）。
- TUEV 的 LaBraM / EEGPT 另有原生代码的单 seed 参考（LaBraM 预训练 0.602003，EEGPT 预训练 0.634257），在主表之外。

<a id="e3"></a>

#### E3. 与原文发表的数字比较

| 项 | 内容 |
|---|---|
| 问题 | 在有公开协议的数据集上，CfFT 与各论文自己报告的数字相比如何 |
| 日期 | 2026-12-05 核对原文 |
| 数据集 | TUEV、TUAB、ISRUC（协议与 CBraMod / REVE 的写法基本一致）；CHB-MIT 不可比；TUSZ、IIIC 没有可对的原文数字 |
| 来源 | [published-baselines.md](../papers/icml2027/evidence/published-baselines.md)（各篇的表号和 arXiv 版本在该文件） |

| 模型（参数量） | TUEV BAcc | TUEV κ | TUEV wF1 | TUAB BAcc | TUAB AUROC | ISRUC BAcc | ISRUC κ | ISRUC wF1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BIOT（原文约 3.3M） | 0.5281 | 0.5273 | 0.7492 | 0.7959 | 0.8815 | 0.7527 | 0.7192 | 0.7790 |
| EEGPT（25M，线性探针） | 0.6232 | 0.6351 | 0.8187 | 0.7983 | 0.8718 | — | — | — |
| TFM-Tokenizer（1.9M） | 0.5974 | 0.6189 | 0.8010 | 0.8032 | 0.8870 | — | — | — |
| LaBraM-Base（5.8M） | 0.6409 | 0.6637 | 0.8312 | 0.8140 | 0.9022 | 0.7633 | 0.7231 | 0.7810 |
| LaBraM-Huge（369M） | 0.6616 | 0.6745 | 0.8329 | 0.8258 | 0.9162 | — | — | — |
| CBraMod（4.0M） | 0.6671 | 0.6772 | 0.8342 | 0.8289 | 0.9227 | 0.7865 | 0.7442 | 0.8011 |
| REVE-Base（69M） | 0.6759 | 0.6783 | 0.8451 | 0.8315 | 0.9245 | 0.7819 | 0.7500 | 0.8005 |
| CSBrain（4.9M） | 0.6903 | 0.6833 | 0.8333 | 0.8172 | 0.8957 | 0.7925 | 0.7406 | 0.7990 |
| CfFT（1.2M，不预训练），三 seed 均值 | 0.6184 ± 0.0349 | 0.6988 ± 0.0144 | 0.8419 ± 0.0083 | 0.8039 | 0.8843 | 0.7921 | 0.7680 | 0.8198 |
| CfFT，单次运行（论文表所用） | 0.6404 | 0.7134 | 0.8513 | 0.8039 | 0.8843 | 0.7921 | 0.7680 | 0.8198 |

CfFT 的 TUAB 是 seed 2（`940d4d1fd52af260b58b`），ISRUC 是 seed 0（`bb3b9758768984586dd5`）。

**结论：** TUEV κ 和 ISRUC κ 上 CfFT 高于所列原文数字；TUAB 上低于 LaBraM、CBraMod、REVE、CSBrain。

**注意：**
- 协议差异：TUEV 我们共 113,353 个窗口，原文写 112,491，各篇都没给每个划分的数量。ISRUC 我们因缺通道排除训练集 8 号和 40 号（87,480 个 epoch，原文 89,240），且 CfFT 逐 epoch 分类，CBraMod、REVE、CSBrain 用 20 个 epoch 的序列编码器。
- CHB-MIT 不可比：原文沿用 BIOT 的脚本（发作起止点落在窗口内才算阳性），我们任何重叠都算阳性，划分也不同。
- 我们复现的基线与原文有差距（例如 CBraMod TUEV κ 复现 0.645，原文 0.677），见来源文件末尾的表。
- 来源文件的 CfFT TUEV 行是三 seed 均值；论文表改用单次运行（[4 决策](4-decisions.md)），上表两行都列出。

### (f) 设计消融

<a id="f1"></a>

#### F1. 旋转与不旋转

| 项 | 内容 |
|---|---|
| 问题 | 其余全部相同，只把 `pac_token_mode` 从 `measured` 改为 `identity`，临床分数差多少 |
| 日期 | 2026-09（TUEV、CHB-MIT）；2026-12-03（TUSZ、IIIC、ISRUC 的不旋转臂） |
| 模型 | 旋转臂全部取自 `range_twoaxis_measured_20260917`。不旋转臂：`range_twoaxis_identity_20260917`，或 [tusz-identity-control.yaml](../configs/model/tusz-identity-control.yaml)、[iiic-identity-control.yaml](../configs/model/iiic-identity-control.yaml)、[isruc-identity-control.yaml](../configs/model/isruc-identity-control.yaml)（三个文件与台账 `config_json` 完全一致） |
| 训练与 seed | 同 seed 配对，单次训练 |
| 来源 | [审计](../experiments/audits/identity-controls-20261203.md) · [two-axis.md 配对表](../experiments/two-axis.md#旋转与不旋转) |

差值 = 旋转 − 不旋转，按未舍入的分数计算：

| 数据集 | seed | 指标 | 旋转（记录） | 不旋转（记录） | 差值 | 训练硬件（旋转 / 不旋转） |
|---|---:|---|---|---|---:|---|
| TUEV | 0 | κ | 0.6846 (`491c3b552f8c14fbfcad`) | 0.6164 (`b9ede9479bf51f079902`) | +0.0682 | MI210 / MI210 |
| TUEV | 2 | κ | 0.7134 (`55ab79f81fa6a6377b3e`) | 0.6991 (`b2b022d79e77cb132bfd`) | +0.0143 | MI210 / MI210 |
| CHB-MIT enriched | 0 | PR-AUC | 0.6047 (`48fea7d9a2325051cf61`) | 0.6645 (`3bcd7d9ff0df48467fed`) | −0.0599 | 145 / 145 |
| CHB-MIT enriched | 2 | PR-AUC | 0.6238 (`b9cffac1c80c09aa3090`) | 0.6504 (`ac965137018aef2d5c33`) | −0.0266 | 145 / MI210 |
| TUSZ | 0 | PR-AUC | 0.6581 (`3a0d527cd2686f53f7ea`) | 0.6526 (`fb38f043c08151b8fe79`) | +0.0054 | MI210 / Torch H100 |
| IIIC | 0 | κ | 0.4665 (`5debb59344678e8d4308`) | 0.4931 (`5c70a5e64af509aed8be`) | −0.0266 | MI210 / Torch H100 |
| ISRUC | 0 | κ | 0.7680 (`bb3b9758768984586dd5`) | 0.7580 (`8d7ac7a2256b3c484606`) | +0.0100 | MI210 / Torch H100 |

Torch A100 上的同机配对（seed 2）见 [F4](#f4)：旋转 0.6735，不旋转 0.6607。

**结论：** 旋转的临床收益随任务和 seed 变化：TUEV 两个 seed 都是旋转高，CHB-MIT 两个 seed 都是不旋转高，IIIC 不旋转高，TUSZ 和 ISRUC 差很小。

**注意：** CHB-MIT seed 2 的不旋转臂在 MI210 上到 11 小时时限（`budget_truncated`），旋转臂在 145 上没有时限；两臂配置除 `pac_token_mode` 外还差 `max_hours`。TUSZ、IIIC、ISRUC 三对两臂不在同一台机器上，配置另差 `group` 和 `save_checkpoint`。TUSZ 两臂分别在第 2、3 个 epoch 因 patience 停止。

<a id="f2"></a>

#### F2. 旋转规则与内容消融（2026-09，seed 2）

| 项 | 内容 |
|---|---|
| 问题 | 完整旋转、只用强度、用自己频带的相位、只保留包络、加长窗口，各自的分数 |
| 日期 | 2026-09（`*_20260917`） |
| 数据与协议 | TUEV shared16；CHB-MIT enriched |
| 模型 | 与主模型的差别（台账 `config_json` 逐键核对，每条只差运行名和下列一项）：identity `pac_token_mode: identity`；weight `pac_token_mode: magnitude`；own `pac_token_mode: own`；envelope `waveform_content: false`；m200 `pac_patch_len: 200` |
| 训练与 seed | seed 2，主配方，单次 |
| 硬件 | amd（MI210）；CHB-MIT measured 在 145 |
| 来源 | [two-axis.md 消融一节](../experiments/two-axis.md#ablation) · [注入消融审计](../papers/icml2027/evidence/injection-ablation-audit-20261204.md) |

| token 构造 | TUEV κ | record_id | CHB-MIT enriched PR-AUC | record_id |
|---|---:|---|---:|---|
| measured（完整旋转） | 0.7134 | `55ab79f81fa6a6377b3e` | 0.6238 | `b9cffac1c80c09aa3090` |
| identity（不旋转） | 0.6991 | `b2b022d79e77cb132bfd` | 0.6504 | `ac965137018aef2d5c33` |
| weight（只用耦合强度，不对齐边的相位） | 0.6618 | `195d7f4cb940a1233a26` | — | — |
| own（用目标频带自己的相位） | 0.6005 | `abd035fcc31537b9e622` | 0.5071 | `5c06d8b88be1bbc52455` |
| envelope（只保留包络内容） | 0.7036 | `04d318392c5f3a6b3460` | 0.5618 | `4b11e341c0f71ff8bc71` |
| m200（PAC 窗口 200 点，1 s） | 0.7062 | `0035fa1c6db4a0bbf446` | — | — |
| poolangle（见注意） | 0.6825 | `ae8220545f4e9e44a635` | — | — |

m200 在其他数据集的记录（均为单 seed，[two-axis.md](../experiments/two-axis.md#ablation)）：TUSZ 0.6461（对 0.6581），Sleep-EDF 0.6885（对 0.6840），TUAR 0.6882（对 0.7048），ADFD 0.4787（对 0.4764），CAUEEG 0.4263（对 0.4807），TUEP seed 1 0.8148（对 0.7614）。

**结论：** TUEV 上完整旋转最高，去掉跨频带引导（own）最低，只用强度居中。

**注意：**
- **poolangle 是一条标错的消融。** 它的配置把 `coupling_angle_pool: electrode` 放在顶层而不是 `model_kwargs` 里（台账 `config_json` 确认），训练器只转发 `model_kwargs`，前端实际收到默认值 `none`；它的 `model_version` 与普通 measured 相同。0.6825 不能说明角度池化的效果，只是同一模型的又一次运行。
- CHB-MIT 的 identity 和 own 在 amd 上到 11 小时时限（`budget_truncated`）。
- TUEP 的 m200 记录 balanced acc 为 0.5000。

<a id="f3"></a>

#### F3. AAC 对照：把 PAC 矩换成包络相关

| 项 | 内容 |
|---|---|
| 问题 | CfFT 需要的是 PAC，还是任何一种跨频耦合（AAC）都行 |
| 日期 | 2026-11-23（TUEV）；2026-11-24（TUSZ、IIIC、ISRUC、CHB-MIT） |
| 模型 | [tuev-aac-control.yaml](../configs/model/tuev-aac-control.yaml)：相对 `tuev-scratch.yaml` 只加 `coupling_measure: aac`（已核对；实际运行另设 seed 2、`max_hours: 11.5`）。PAC：Z_ij = E[(A_j − mean A_j)·e^{iφ_i}] / 100；AAC：R_ij = E[(A_j − mean A_j)·a_i] / 100，a_i 是源频带包络中心化并缩放到单位 RMS。参数量 1,224,486，初始化与 PAC 模型相同。`model_version` `7cb2c8eeeee6b95f` |
| 训练与 seed | TUEV 两臂都是 seed 2，同一份代码，20 epoch。其余四个数据集 AAC 用 seed 0，与已有的 seed 0 PAC 记录配对（配置只差 `coupling_measure`、`name`、`group`、`save_checkpoint`，已核对） |
| 硬件与任务 | Torch `a100_tandon`（A100-SXM4-80GB）。TUEV PAC job 24096065，AAC job 24097362；TUSZ 24339795，IIIC 24339803，ISRUC 24339807，CHB-MIT 24339810 |
| checkpoint SHA-256 | TUEV PAC `65ae2aef30a505e1b62c79cc5e6eca3627ebd23f77490a5ab1e995a6f889c86f`；TUEV AAC `3719f200edc8e2e735dd0ad22c5fb92609c811771a60e2b98c6a207b3e37834f`；其余见 JSON |
| 来源 | [审计](../experiments/audits/cfft-aac-control-20261123.md) · [JSON](../experiments/audits/cfft-aac-control-20261123.json) |

TUEV（同机配对）：

| | PAC（Torch 重训，`45f54552dcdcf8d5522b`） | AAC（`a4b42d8360b7d150f3ce`） |
|---|---:|---:|
| 测试集 κ | 0.6736 | 0.6421 |
| balanced acc | 0.6374 | 0.5737 |
| weighted F1 | 0.8284 | 0.8146 |
| 最佳验证集 κ（epoch） | 0.6088（3） | 0.5762（4） |

PAC − AAC：κ +0.0315（95% 区间 [0.0235, 0.0393]），balanced acc +0.0638（[0.0515, 0.0761]）；测试窗口配对重采样 2000 次。差距主要在 PLED 的召回率（0.654 对 0.379）。

五个数据集：

| 数据集 | 主指标 | PAC | AAC | PAC − AAC | 最强基线（3 seed 均值） | PAC − 基线 | AAC − 基线 | AAC record_id |
|---|---|---:|---:|---:|---|---:|---:|---|
| TUEV | κ | 0.6736 | 0.6421 | +0.0315 | REVE 预训练 0.6846 | −0.0110 | −0.0425 | `a4b42d8360b7d150f3ce` |
| TUSZ | AUC-PR | 0.6581 | 0.6427 | +0.0154 | FFCL 0.5449 | +0.1132 | +0.0978 | `ca8c8b2ed0c1a0124e1b` |
| IIIC | κ | 0.4665 | 0.4852 | −0.0187 | REVE 预训练 0.4363 | +0.0302 | +0.0489 | `0b4ba305960abca745ae` |
| ISRUC | κ | 0.7680 | 0.7446 | +0.0234 | CBraMod 预训练 0.7540 | +0.0140 | −0.0094 | `a6deedcf034e1f887cfa` |
| CHB-MIT enriched | AUC-PR | 0.6047 | 0.5768 | +0.0279 | TFM 预训练 0.6269 | −0.0222 | −0.0501 | `33d4496eb15ae337a2e4` |

**结论：** 五个数据集里四个是 PAC 高于 AAC，IIIC 上 AAC 更高。只有 TUEV 是同机配对并有区间。

**注意：**
- 单 seed 对单 seed。除 TUEV 外，PAC 臂是已有记录（TUSZ、IIIC、ISRUC 在 amd，CHB-MIT 在 145），AAC 臂在 Torch A100，两臂不在同一台机器上，也没有逐窗口预测可做配对 bootstrap。
- TUEV 一行的 PAC 是 Torch 重训的 0.6736，不是主 checkpoint 的 0.7134；所以这一行“PAC − 基线”是 −0.0110。
- AAC 第一次运行（job 24096066）出现 NaN 梯度（sqrt(0)），v2 在开方前设下限；PAC 路径没有改动，PAC 臂在 v1 上运行。
- CHB-MIT 的 AAC 臂最佳验证分 0.3071（PAC 0.5644），训练 2 个 epoch 因 patience 停止。
- 审计链接的 `papers/demodulation/evidence/baseline-results.json` 已移到 demodulation 仓库。

<a id="f4"></a>

#### F4. 注入方式：旋转，还是把 PAC 系数线性加到 token

| 项 | 内容 |
|---|---|
| 问题 | 同一组 PAC 系数，用旋转注入和用线性加法注入到不旋转的 token，哪个好 |
| 日期 | 2026-12-05 |
| 数据与协议 | TUEV shared16（29,421） |
| 模型 | 不旋转：[tuev-inject-identity.yaml](../configs/model/tuev-inject-identity.yaml)（`pac_token_mode: identity`，`model_version` `4bf8a33efa25d348`，1,224,486 参数）。线性加：[tuev-inject-add.yaml](../configs/model/tuev-inject-add.yaml)，相对前者只加 `relation_injection: add`（`model_version` `05946711847d4806`，台账 `n_params_M` 1.228582）：token 不旋转，把旋转所用的同一组归一化复系数（每个 token 32 维）经零初始化、无偏置的线性映射（4,096 个权重）加到内容向量上；W = 0 时与不旋转模型逐位一致。代码提交 `82bfb5c`。两个配置文件与台账 `config_json` 完全一致 |
| 训练与 seed | seed 2；20 epoch，AdamW 1e-4，batch 32，cosine，验证集 κ 选模型；`max_hours: 11.5` |
| 硬件 | Torch A100 |
| 来源 | [审计](../experiments/audits/injection-controls-torch-20261205.md) · 背景 [注入消融审计](../papers/icml2027/evidence/injection-ablation-audit-20261204.md) |

| 注入方式 | κ | balanced acc | weighted F1 | 记录 |
|---|---:|---:|---:|---|
| 不旋转（无 PAC） | 0.6607 | 0.5638 | 0.8216 | `063df42c92e5acc1a444` |
| AAC 旋转 | 0.6420 | 0.5736 | 0.8145 | `a4b42d8360b7d150f3ce` |
| PAC 旋转（主模型的做法） | 0.6735 | 0.6374 | 0.8283 | `45f54552dcdcf8d5522b` |
| PAC 系数线性加到 token | 0.7040 | 0.6615 | 0.8438 | `d7b923178841e657ad2b` |

**结论：** 在 Torch A100、seed 2 的同机比较里，线性加法（0.7040）高于旋转（0.6735）和不旋转（0.6607）。旋转不是把 PAC 送进模型的唯一方式，在这一次比较里也不是最好的。

**注意：**
- 单次训练。同一配置在 TUEV 上不同 seed 曾相差 0.04–0.08 κ。
- 这张表的数字是截断到四位，台账的值四舍五入后是 0.6608 / 0.6421 / 0.6736 / 0.7041（见 [第 4 节](#inconsistencies)）。
- 第一次提交的加法版本把未归一化的 Z（量级约 1e-3）直接送入 W，未开始训练即取消（job 25725436）。

<a id="f5"></a>

#### F5. 算子替换：CFC reference、H1/H2、direct、显式 PAC、copula、几何融合（历史）

| 项 | 内容 |
|---|---|
| 问题 | 把局部矩换成别的耦合测量或别的作用方式，分数如何 |
| 日期 | 2026-10-16 到 2026-11-04 |
| 数据与协议 | TUEV shared16；CHB-MIT 的这批运行用**自然网格**（17,224） |
| 训练与 seed | seed 0，主配方；对照是 145 上的重建 `ad7761798165111082e2`（0.693214） |
| 硬件 | 145；copula 在 lenovo（batch 16，`accum_steps: 2`）；几何融合在 amd |
| 来源 | [two-axis.md 算子一节](../experiments/two-axis.md#operator) · [注入消融审计](../papers/icml2027/evidence/injection-ablation-audit-20261204.md) · [MODEL.md](MODEL.md) · [CFC_OPERATOR.md](CFC_OPERATOR.md) |

TUEV（Δ = 变体 − 对照）：

| 变体 | 配置与改动 | 变体 κ | 对照 κ | Δκ | record_id |
|---|---|---:|---:|---:|---|
| CFC reference | [tuev-cfc-reference.yaml](../configs/model/tuev-cfc-reference.yaml)：`tokenizer_mode: cfc`；在六源五目标的物理网格上拟合 H1/H2，用 H1 作旋转参考，不可用时回退到局部参考；参数量不变 | 0.7040 | 0.6932 | +0.0108 | `80ba96b1cc023e1d1146` |
| CFC H1/H2 旋转适配（早期） | 两个谐波响应都进入以恒等为中心的有界参考；估计器和变换都变了 | 0.6126 | 0.6932 | −0.0806 | `9e46a74f83a2d41d1fac` |
| Candidate C direct | [tuev-cfc-direct.yaml](../configs/model/tuev-cfc-direct.yaml)：`tokenizer_mode: cfc_direct`；用全局 H1/H2 的有界复增益替换局部对齐 | 0.6601 | 0.6932 | −0.0331 | `2069a1e966ee454baa45` |
| 显式 PAC measured / identity | [tuev-explicit-pac-measured.yaml](../configs/model/tuev-explicit-pac-measured.yaml) / [identity](../configs/model/tuev-explicit-pac-identity.yaml)：`tokenizer_mode: measured_pac`，排除 56–64 Hz | 0.6942 | 0.6834（identity） | +0.0108 | `2039273e0e7ea0cf3592` / `1fbb709702284553518a` |
| 几何融合 | `geometric_fusion: aligned`；加 24,912 个参数的门控残差 | 0.6969 | 0.6846（2026-09 seed 0） | +0.0123 | `4c813e71163a7d59a2a6` |
| copula 前端 | [tuev-copula-lenovo.yaml](../configs/model/tuev-copula-lenovo.yaml)：`tokenizer_mode: copula` | 0.6512 | — | — | `deaafed29bc9f0e5b4d8` |

CHB-MIT 自然网格（PR-AUC，不能与 enriched 的 0.60 比较）：CFC reference 0.3519（`57b4041ce2301aa7a90e`）；CFC H1/H2 0.3345（`3d4d1e124b13d1ba29eb`）；direct `ab64ce461f4c65cd78e7` 和原版对照 `27a336b8a88fcde6cc7a` 为 `operator_stopped`，无分数；residual 两条（`1af758065d5560d29361`、`b8980215baeb6bbde9f1`）状态 `incomplete_status_unknown`。Candidate C 的 checkpoint 在 enriched 测试集上的临时评估为 0.5346，在自然网格上 0.3172（`9313390815cc919aca52`，`interim_eval`）。

**结论：** 没有哪一种替换明显优于原来的局部矩；CFC reference 和显式 PAC 各高约 0.011（单次），H1/H2 适配和 direct 明显更低。主模型保留局部矩。

**注意：** 全部单 seed。显式 PAC 的 +0.0108 和 CFC reference 的 +0.0108 是两个不同实验，数值巧合。不带陷波保护的显式 PAC 两臂（`01fe6bb7c072e1c35f17`、`d6a86922966695892b66`）和 H1/H2 的一次早期尝试（`19a21d498318a626bdc5`）被停止，没有测试分数。几何融合只有 aligned 一臂有分数，没有同期的匹配对照任务记录。

<a id="f6"></a>

#### F6. 前端互换和宿主迁移

| 项 | 内容 |
|---|---|
| 问题 | （A）把 CBraMod 的前端换进 CfFT 的双轴编码器；（B）把 CfFT 前端换进 BIOT / CBraMod 自己的编码器。分数来自前端还是编码器 |
| 日期 | 运行 2026-09-15 到 2026-10-21；审计 2026-12-04 |
| 来源 | [宿主迁移审计](../papers/icml2027/evidence/host-transfer-audit-20261204.md) · [逐记录 CSV](../papers/icml2027/evidence/host-transfer-table-20261204.csv) · [two-axis.md 前端迁移一节](../experiments/two-axis.md#host)（137 条记录） |

**A. CBraMod 前端 + CfFT 双轴编码器（TUEV shared16，seed 0，145）**

| 运行 | seed | 测试 κ | 最佳验证 κ | 选中 epoch（从 1 计） | record_id |
|---|---:|---:|---:|---:|---|
| cbramod_tokenizer_twoaxis_20261021 | 0 | 0.738096 | 0.601370 | 2 | `e6f294c75a922850317b` |
| range_twoaxis_measured_20260917 | 0 | 0.684601 | 0.625957 | 8 | `491c3b552f8c14fbfcad` |
| cfft_twoaxis_rebuild20261022 | 0 | 0.693214 | 0.586466 | 5 | `ad7761798165111082e2` |

| 部件 | CfFT | CBraMod 前端互换 |
|---|---:|---:|
| 前端，总 / 可训练 | 9,760 / 9,760 | 78,328 / 78,128 |
| 整个模型，总 / 可训练 | 1,224,486 / 1,224,486 | 1,291,134 / 1,290,934 |
| 电极 × 行 × 时间 | 16 × 16 × 20 = 5,120 | 16 × 1 × 5 = 80 |

两者的编码器都是 1,194,240 参数、同一配方。CBraMod 前端从头训练，不加载预训练权重，1 s patch，不含 PAC。`model_version` `be968ea643486e82`。

**B. CfFT 前端换进宿主编码器**（均值 ± 样本标准差 (n)；TUEV / IIIC 为 κ，TUSZ / CHB-MIT enriched 为梯形 PR-AUC）

| 宿主 | 数据集 | Native | TFM | Identity | Measured CfFT adapter |
|---|---|---:|---:|---:|---:|
| BIOT | TUEV | 0.5324 ± 0.0250 (3) | 0.4486 ± 0.0199 (3) | 0.4093 ± 0.0301 (3) | 0.6105 ± 0.0371 (3) |
| BIOT | IIIC | 0.3557 ± 0.0144 (3) | 0.3538 ± 0.0116 (2) | 0.2678 ± 0.0204 (3) | 0.3854 ± 0.0170 (3) |
| BIOT | TUSZ | — | — | 0.3914 (1) | 0.3958 (1) |
| BIOT | CHB-MIT | — | — | 0.6286 ± 0.0671 (3) | 0.4642 ± 0.0101 (3) |
| CBraMod | TUEV | 0.5638 ± 0.0236 (3) | — | — | 0.5871 ± 0.0432 (3) |
| CBraMod | IIIC | 0.3935 ± 0.0058 (3) | — | — | 0.3817 ± 0.0038 (3) |
| CBraMod | CHB-MIT | 0.4148 (1) | — | — | 0.2738 (1) |

适配器：16 频带、宽 128、0.5–75 Hz、kernel 201、50 点 patch 和矩窗口、measured PAC 旋转；把 16 × 128 特征拼接并对四个连续 patch 取平均，线性投影到 BIOT 宽 256 或 CBraMod 宽 200。宿主和前端都从头训练，CfFT 的双轴编码器和权重都不迁移。BIOT 配方：Adam 1e-3，batch 128，最多 100 epoch，patience 5；CBraMod 配方：AdamW，backbone lr 1e-4，head lr 5e-4，batch 64，50 epoch。record_id 见 CSV。

更早的 8 频带前端迁移到 LaBraM / REVE（`*_crofremo`，三个 seed）：

| 宿主 | 数据集 | 历史 native 从头 | 早期 8 频带替换 | 测试窗口 |
|---|---|---:|---:|---:|
| LaBraM | TUEV | 0.3717 ± 0.0089 (3) | 0.5024 ± 0.0197 (3) | 26067 |
| LaBraM | IIIC | 0.4057 ± 0.0067 (3) | 0.3982 ± 0.0196 (3) | 15780 |
| REVE | TUEV | 0.3189 ± 0.0141 (3) | 0.5562 ± 0.0359 (3) | 29421 |
| REVE | IIIC | 0.2834 ± 0.0134 (3) | 0.3751 ± 0.0117 (3) | 15780 |
| LaBraM | CHB-MIT | 0.3596 ± 0.0498 (3) | 0.3779 ± 0.0595 (3) | 17386 |

**结论：** 从头训练的 CBraMod 前端接同一个双轴编码器，在 TUEV 上高于 CfFT 前端（0.7381 对 0.6846，同 seed）。CfFT 前端换进 BIOT 在 TUEV、IIIC 上高于 BIOT 原生前端，换进 CBraMod 在 TUEV 上高、IIIC 上低；在 CHB-MIT 上 measured 明显低于 identity（BIOT −0.1645）。TUEV 的高分不能只归因于 CfFT 前端。

**注意：**
- **12-31 补查：B 里 measured 和 identity 的差不能算作耦合的作用。** 接 BIOT、CBraMod 的适配器把连续四个 0.25 秒的向量取平均。不旋转时，1 到 3 Hz 的波形平均后能量只剩 0.2%，4 Hz 剩 99%；旋转后 1 到 4 Hz 剩 36% 到 77%（[脚本](../scripts/experiments/coupling_token_check.py)，合成正弦，投影随机初始化）。所以 identity 低有一部分是接法丢了慢波。measured 比 BIOT 原生和 TFM 高不受这一条影响。
- A 只有 TUEV seed 0 一次结果。两个模型的 token 网格（5,120 对 80）、前端容量和 CUDA 随机状态不同，不能隔离出“前端”一个因素。
- 2026-11 的幻灯片（`presentations/pac.pptx` 第 15 页）里有 5 个格没有对应的最终测试结果（三个 CBraMod–TFM 格、BIOT TUSZ–TFM、CBraMod TUSZ–measured），BIOT TUSZ–measured 的 ± 没有依据。18 格中 12 格完整复现。引用宿主迁移数字时以上表和 CSV 为准，不用幻灯片。
- BIOT 的 TUEV 缓存和划分（67,515 / 16,417 / 29,421，逐窗口 Q95）与 CBraMod、CfFT（68,445 / 15,487 / 29,421）不同，测试窗口数相同不等于训练 / 验证划分相同。LaBraM TUEV 用 23 导联队列（26,067 测试窗口）。
- 其他宿主内融合变体（`cbramod_add_cpl` / `add_raw`、`cbramod_crofremo`、`*_quad16_20260915` 等）回答的是别的替换或融合问题，见审计“Older transplant designs”和 [two-axis.md](../experiments/two-axis.md#host)。

<a id="f7"></a>

#### F7. 输入增强和波形 patch 对照（TUEV，seed 0，2026-10-22 重建）

| 项 | 内容 |
|---|---|
| 问题 | 去掉输入增强，或把 CfFT 前端换成原始波形 patch（同一双轴编码器、同一数据和配方），分数如何 |
| 模型 | [tuev-scratch-noaug.yaml](../configs/model/tuev-scratch-noaug.yaml)：`augmentations: []`。[tuev-wave-patch.yaml](../configs/model/tuev-wave-patch.yaml) / [noaug](../configs/model/tuev-wave-patch-noaug.yaml)：`model: wave_patch_twoaxis`，一行，50 点 patch，320 个 token（时间 / 电极两轴）。四个配置文件与台账 `config_json` 完全一致 |
| 硬件 | 145 |
| 来源 | [two-axis.md 消融一节](../experiments/two-axis.md#ablation) · [宿主迁移审计](../papers/icml2027/evidence/host-transfer-audit-20261204.md) |

| 前端 | 有增强 κ | record_id | 无增强 κ | record_id |
|---|---:|---|---:|---|
| CfFT | 0.6932 | `ad7761798165111082e2` | 0.6846 | `53d07a10fd43943104a0` |
| 波形 patch | 0.6378 | `67a2c1b7f63b6e9fb6d8` | 0.6387 | `1b48eb22007145e2a62d` |

**结论：** 同一编码器和配方下，CfFT 前端高于原始波形 patch 约 0.05；去掉增强对两者影响都小。

**注意：** 单 seed。无增强的 CfFT 0.6846 与 2026-09 seed 0 主实验的 0.6846 四位小数相同，但不是同一次运行（未舍入为 0.684564 和 0.684601）。

<a id="f8"></a>

#### F8. 早期 Duplex / CF2 变体（历史，不是现在的 CfFT）

2026-09 之前的设计探索：8 个物理频带、Duplex 行（每个频带一行融合行加一行交互行）或原始频带波形，dropout 0.2，增强和 weight decay 也与主模型不同。**这些分数不能与主模型的消融表并排比较。** 逐条记录见 [two-axis.md 早期变体一节](../experiments/two-axis.md#history)（153 条）和 [早期网格编码器一节](../experiments/two-axis.md#grid)（28 条）。下表每个运行族一行；分数照抄索引，TUEV 为 κ，CHB-MIT 为 enriched PR-AUC。

| 运行族 | 含义（据 [注入消融审计](../papers/icml2027/evidence/injection-ablation-audit-20261204.md)） | 记录数 | 数据集数 | TUEV κ（按 seed） | CHB-MIT enriched（按 seed） |
|---|---|---:|---:|---|---|
| `cf2_v1d192` | v1：8 频带，16 个 Duplex 行，宽 192 | 37 | 12 | s0 0.6804 / s2 0.6287 | s0 0.7163 / s1 0.6510 / s2 0.6400 |
| `cf2_v1d256` | v1，宽 256 | 19 | 12 | s0 0.6792 / s2 0.6661 | s0 0.6077 / s1 0.6183 / s2 0.6068 |
| `cf2_v1d192_ptR` | v1d192 的变体，含义未核对 | 12 | 12 | s0 0.6406 | s0 0.6270 |
| `cf2_v3` | v3：在 v2 之后加宽到 192 | 12 | 12 | s0 0.6606 | s0 0.6709 |
| `cf2_v1d192own` | 用同频带参考（own） | 12 | 4 | s0 0.5778 / s1 0.6052 / s2 0.5872 | s0 0.6513 / s1 0.5849 / s2 0.6738 |
| `cf2_v1d256raw` | 去掉交互行（raw），宽 256 | 11 | 4 | s0 0.6009 / s1 0.5809 / s2 0.5194 | s0 0.5826 / s2 0.6558 |
| `cf2_v1d192raw` | 去掉交互行，宽 192 | 10 | 4 | s0 0.5730 / s2 0.5356 | s0 0.5797 / s2 0.6870 |
| `cf2_v1d192_r1` … `_r4` | v1d192 的四个变体，含义未核对 | 各 7 | 7 | s0 0.6578 / 0.6894 / 0.6407 / 0.5869 | — |
| `cf2_v1` | v1 | 4 | 4 | s0 0.6478 | s0 0.6466 |
| `cf2_v1raw` | v1 去掉交互行 | 4 | 4 | s0 0.5456 | s0 0.6606 |
| `cf2_v2` | v2：在融合行上加 Linear(\|Z\|)，旋转仍保留 | 4 | 4 | s0 0.6573 | s0 0.6284 |
| `cf2_v0d192`（网格编码器） | v0：逐频带电极注意力，没有跨带混合，不是双轴 | 12 | 12 | s0 0.6896 | s0 0.6302 |
| `cf2_v0d192cs`（网格编码器） | v0 加耦合强度 | 12 | 12 | s0 0.7207 | s0 0.5133 |
| `cf2_v0`（网格编码器） | v0 | 4 | 4 | s0 0.6584 | s0 0.5693 |

**结论（来自注入消融审计）：** 这些历史实验里，没有一个是“把原始局部复数 Z 或 AAC 作为普通附加特征，加到不旋转的 16 频带 token 上”。最接近的 CF2 v2 只加幅值，而且旋转的 Duplex 流仍在。这个空缺由 [F4](#f4) 补上。

**注意：** “含义”一列是按审计的描述整理的简述；`_ptR`、`_r1`–`_r4` 的确切差别本次没有逐个核对配置，以台账 `config_json` 为准。三轴上的 fuse / hybrid / duplex / product 等更早变体属于三轴编码器，不在本线。

### (g) PAC 从哪里来

<a id="g1"></a>

#### G1. TUEV 来源归因

| 项 | 内容 |
|---|---|
| 问题 | 六个类别按病理（SPSW、GPED、PLED）、正常（BCKG）、非脑（EYEM、ARTF）分组。Q1：原始 EEG 里哪些类带 PAC；Q2：类内 token 读出；Q3：模型是否用到（真实对打乱耦合，旋转对不旋转） |
| 日期 | 方案 2026-12-13（在任何测试数字算出之前推送）；运行 2026-12-13/14 |
| 数据与协议 | TUEV shared16 测试 29,421 |
| 模型 | rot-s0、id-s0、rot-s2、id-s2（SHA-256 同 [C5](#c5)） |
| 方法 | Q1 用 2026-12-08 的 Tang 描述量数组；Q2 复用 [C5](#c5) 的岭回归预测，不重新拟合；Q3 见 [D2](#d2) |
| 硬件 | Mac mini CPU，0 GPU 小时 |
| 指标 | 块 bootstrap（368 窗口，2,000 次）95% 区间 |
| 来源 | [审计](../experiments/audits/tuev-source-attribution-20261213.md) · [方案](../experiments/audits/source-attribution-plan-20261213.md) · [JSON](../experiments/audits/tuev-source-attribution-20261213.json) |

Q1，类别中位数与背景中位数之比（通道平均 Tort MI），以及 18 维 PAC 区分该类与背景的测试 AUC：

| 类别 | n | δ→β ÷ BCKG | θ→γ ÷ BCKG | α→γ ÷ BCKG | PAC (18) AUC | Frequency (96) AUC | 两者 − 频域 |
|---|---:|---|---|---|---|---|---|
| SPSW | 567 | 1.20 [1.10, 1.67] | 1.49 [1.10, 1.73] | 1.24 [1.10, 1.52] | 0.767 [0.648, 0.848] | 0.965 [0.891, 0.994] | +0.001 [-0.007, +0.007] |
| GPED | 4,677 | 4.37 [3.25, 5.49] | 5.02 [1.99, 5.84] | 2.25 [1.72, 2.59] | 0.934 [0.896, 0.960] | 0.964 [0.942, 0.981] | +0.021 [+0.009, +0.036] |
| PLED | 1,998 | 1.89 [1.71, 2.08] | 1.27 [1.18, 1.38] | 1.13 [1.08, 1.19] | 0.889 [0.846, 0.923] | 0.932 [0.894, 0.962] | +0.024 [+0.011, +0.039] |
| EYEM | 329 | 1.15 [1.09, 1.22] | 1.08 [1.02, 1.17] | 1.12 [1.05, 1.24] | 0.581 [0.515, 0.655] | 0.964 [0.945, 0.980] | +0.007 [+0.002, +0.013] |
| ARTF | 2,204 | 0.98 [0.89, 1.14] | 1.06 [0.95, 1.15] | 1.04 [0.96, 1.19] | 0.519 [0.417, 0.605] | 0.905 [0.861, 0.940] | +0.002 [-0.002, +0.006] |
| pathological | 7,242 | | | | 0.909 [0.874, 0.936] | 0.951 [0.929, 0.970] | +0.018 [+0.008, +0.030] |
| non-brain | 2,533 | | | | 0.538 [0.453, 0.616] | 0.897 [0.859, 0.930] | +0.002 [-0.001, +0.007] |

Q2，类内 tokenizer PAC 读出 R²（rotation / identity）：BCKG 0.166 / 0.130（s0）和 0.214 / 0.136（s2）；其他任何类别的 rotation 至多 0.068（ARTF，s2）。完整表见审计。

Q3 见 [D2](#d2)。旋转 − 不旋转的 κ 差：s0 +0.068 [+0.002, +0.138]，s2 +0.014 [−0.018, +0.050]；只有 EYEM 的召回率在两个 seed 都是旋转更高且区间不含零（+0.240，+0.307）。

**结论：** 原始 EEG 的 PAC 在 GPED 和 PLED 最强，能把病理类与背景分开（AUC 0.909）；对非脑类接近随机（0.538）。频域摘要单独就有 0.90–0.97。类内的 token PAC 读出除背景外都很小，所以 [C5](#c5) 的合并 R²（0.224、0.239）主要来自背景窗口和类别之间的差异，不是事件类别内部的窗口间 PAC 变化。

**注意：** 按预注册的规则，所有类别和来源都判为“使用 PAC”，规则没有区分度，原因见 [D2](#d2)。在 encoder peak，BCKG 类内是不旋转读得更好（两个 seed）。

<a id="g2"></a>

#### G2. TUEV 机制图

| 项 | 内容 |
|---|---|
| 问题 | 多少 TUEV 耦合单元符合 N 节律嵌套、W 非正弦波形、T 尖锐瞬态的判据 |
| 日期 | 方案 2026-12-14（`cc03c1d`，在任何测试统计之前推送）；运行 2026-12-14 |
| 数据 | 合成：1/f 噪声上的 5 s、200 Hz 信号，SNR 0–20 dB，每类 600 条；阈值在校准划分（seed 1）上确定后冻结，评估划分 seed 2。TUEV shared16 测试 29,421 窗口 × 16 通道 |
| 方法 | 单元 = （窗口，通道，频带对）；Tort MI 不低于训练集第 90 百分位即为“耦合”（门限 0.02387 / 0.003612 / 0.001480）。三个指标：持续性（≤ 6 短暂，≥ 10 持续）、宽带对齐（≤ 0.6 低，≥ 1.2 高）、载波包络相位锁定的 Rayleigh 统计（≤ 3.0 未锁定，≥ 4.6 锁定）。脚本 `mechanism_indicators.py`、`mechanism_synthetic.py`、`mechanism_grid.py` |
| 硬件 | Mac mini CPU，0 GPU 小时 |
| 指标 | 占比（耦合单元在各行的份额）、PAC 份额（各格占测试集 Tort MI 总和的百分比）、行内标签信息（一对背景 AUC）；块 bootstrap 95% 区间 |
| 来源 | [审计](../experiments/audits/tuev-mechanism-grid-20261214.md) · [方案](../experiments/audits/mechanism-grid-plan-20261214.md) · [JSON](../experiments/audits/tuev-mechanism-grid-20261214.json) |

合成验证（评估划分，耦合单元）：

| 频带对 | 真实类别 | 召回率 | 该行的精确率 |
|---|---|---:|---:|
| δ→β | N | 0.90 | 0.94 |
| δ→β | W | 0.63 | 0.98 |
| δ→β | T | 0.96 | 0.99 |
| θ→γ | N / W / T | 0.95 / 0.19 / 0.61 | 0.65 / 0.95 / 1.00 |
| α→γ | N / W / T | 0.97 / 0.39 / 0.46 | 0.55 / 0.99 / 1.00 |

**分母复核（2026-12-19）。** [合成评估的混淆矩阵](../experiments/audits/tuev-mechanism-grid-20261214.json)中，`synthetic.evaluation.by_pair.delta-beta.confusion` 的真嵌套行按[脚本列序](../scripts/experiments/mechanism_synthetic.py)为 133 个 N、1 个 W、0 个 T、14 个未归类、53 个低于门槛。上表 0.90 对应 133/148。按全部 201 个生成样本算，整套流程检出 133/201（66.2%）。两个比例都只适用于该合成条件。联合规则使用 P、B 和载波锁定统计量，不能分别验证这三项，也没有检验后来加入的 R。

δ→β 是主分析频带对。下表左三列分别以各来源过门槛的单元数为分母，每列合计约 100%。右三列共用测试集全部 δ→β Tort MI 作分母。

| 行 | 占比：病理 | 正常 | 非脑 | PAC 份额：病理 | 正常 | 非脑 |
|---|---|---|---|---|---|---|
| N 嵌套 | 0.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| W 波形 | 6.5 | 0.0 | 0.0 | 2.2 | 0.0 | 0.0 |
| T 瞬态 | 9.9 | 79.6 | 32.6 | 3.8 | 9.9 | 0.3 |
| 未归类 | 83.5 | 20.4 | 67.4 | 27.9 | 1.5 | 0.7 |

全部耦合单元（52,202 个，占单元的 11.1%）：N 0.1%，W 4.9%，T 25.5%，未归类 69.5%。53.6% 的 δ→β MI 在门限以下，不归入任何行。

**检出范围。** q90 下有 72/52,202 个标注–通道满足 N 规则，来自 7 个不同波形。q75 下有 1,178/106,142 个。N 的合成召回率 0.90 适用于上表条件。[睡眠对照](#j3)显示稀疏调制更容易漏检，不能把规则检出率当作生理嵌套的比例或上界。分母见[独立核查](../experiments/audits/v6-support.md)。

**未归类单元。** 它们占全部耦合单元的 69.5%，占病理耦合单元的 83.5%，合计贡献全部 δ→β MI 的 30.1%。N、W、T 三行合计贡献 16.3%。事后观察到持续或中等时长、宽频对齐和逐周期变化，后续分组见 [J4](#j4)。背景耦合单元中 79.6% 满足瞬态规则。

**标签信息。** 测试集内交叉拟合的病理对背景 AUC 在全部窗口为 0.904，在 T 行、未归类和无通道过门限的窗口分别为 0.763、0.852 和 0.857。[G1](#g1) 的 0.909 来自训练集拟合。两者使用不同的拟合样本。

**注意：**
- θ→γ 和 α→γ 上谐波性指标在合成信号上失败，多数 W 单元和部分噪声落入 N。两对的 N 行只能读作“持续、未锁定”。
- 行规则在看到“未归类占多数”之后没有改动。合成集里没有“重复但逐周期变化的宽带事件”这一类，所以 W 对 T 的划分对大多数 TUEV 耦合没有解决。
- MI 门限来自训练集分位数，行规则来自合成校准。测试集内交叉拟合采用五个连续区块，C = 0.1。[复核](../experiments/audits/v6-support.md)发现 84 个不同波形跨折，行内 AUC 仅作描述。
- 同类内替换对照见 [D3](#d3)。

### (h) 耦合选择（第二步）

<a id="h1"></a>

#### H1. 耦合选择：训练时区别对待不同来源和机制的耦合

| 项 | 内容 |
|---|---|
| 问题 | 实测 PAC 混着不同机制和来源，CfFT 用一个 0.25 s 局部矩一视同仁地旋转。训练时能否区别对待，有没有帮助。TUEV 上非脑类别本身是目标，各臂只给模型区分的手段；TUSZ 上眼动和伪迹的耦合可能是捷径，各臂尝试降低对它的敏感 |
| 日期 | 方案 2026-12-14（`6a05738`，在任何一个臂训练之前推送）；训练 2026-12-13 16:12 至 12-14 02:48（EST）；审计和台账导入 2026-12-14（`c006e31`） |
| 数据与协议 | TUEV shared16，测试 29,421 窗口（SPSW 567、GPED 4,677、PLED 1,998、EYEM 329、ARTF 2,204、BCKG 19,646）；TUSZ，测试 46,091 窗口（发作 2,727）。两份缓存训练前核对一致：同 16 通道同顺序，200 Hz，0.3–75 Hz，60 Hz 陷波，µV/100（`coupling_selection_cache_check.py`，manifest SHA-256 TUEV `5fd1f6a4…`、TUSZ `e751cc20…`） |
| 模型 | 双轴 CfFT，measured rotation，16 频带，0.25 s token；各臂相对参照的配置键见下表。新增选项全部默认关闭，新增参数的初值使每个臂在起点与其参照计算相同（`tests/test_coupling_selection.py`） |
| 训练与 seed | 每个臂 seed 2，一次训练。TUEV：20 epoch 全部跑完，验证集 κ 选 checkpoint。TUSZ：每 200 步验证（验证集抽 20,000 窗口），patience 20，三个臂都在第 3 个 epoch 因 patience 停止，验证集 PR-AUC 选 checkpoint。没有运行触及训练器内时限（TUEV 5.5 h，TUSZ 8 h） |
| 硬件 | Torch，`torch_pr_637_general` / `l40s_public`，每个任务 1 张 NVIDIA L40S（46 GB）、4 CPU；TUEV 24G / 6 h，TUSZ 48G / 9 h。源码为 `6a05738` 的 `git archive`，每个任务开始时校验 SHA-256。合计 33.85 GPU 小时（预算 40）。没有使用 145 |
| 指标 | TUEV：Cohen κ（主）、balanced accuracy、六类召回率。TUSZ：梯形 PR-AUC（主）和 AUROC。伪迹注入测试：同一批测试窗口里固定 30%（13,664 个）各加入一个 TUEV 测试集的 EYEM 或 ARTF 窗口（可用 2,533 个；5 s，10 s 窗口内随机偏移，缩放 [0.5, 1.5]；seed 20261214；所有臂用同一份注入方案，SHA-256 `dabebf5f…`）；下降 = 干净 − 注入，在全部测试窗口上算，另报只在被注入窗口上的下降 |
| 区间 | 配对块 bootstrap：80 个连续块（TUEV 每块 368 窗口，TUSZ 577 窗口），2,000 次，seed 20261214，所有臂和量用同一批重采样，百分位 95% 区间；没有重采样被丢弃。区间只反映测试集抽样，不含训练噪声 |
| 来源 | [审计](../experiments/audits/coupling-selection-20261214.md) · [JSON](../experiments/audits/coupling-selection-20261214.json) · [方案](../experiments/audits/coupling-selection-plan-20261214.md)；脚本 `scripts/experiments/coupling_selection_{cache_check,eval,report}.py`、`coupling_selection.slurm` |

各臂的配置、任务和记录（配置文件已与方案逐键核对）：

| 臂 | 配置 | 相对参照的改动（配置键） | job | record_id | checkpoint SHA-256（`best.pt`） |
|---|---|---|---|---|---|
| T0 | [tuev-select-reference](../configs/model/tuev-select-reference.yaml) | TUEV 参照；`45f54552dcdcf8d5522b` 的配方，只差 `name`、`group`、`max_hours: 5.5` | 26505744 | `10086a63fc0a16499b0e` | `f59490a8162b1fcb0c6aab6214bf74bd2bac5ab5e9e5c5fce10f4776c9f116e7` |
| T2 | [tuev-select-mechanism](../configs/model/tuev-select-mechanism.yaml) | `pac_patch_len: [50, 1000]`（0.25 s 和 5 s 两个矩各自旋转 token，拼接后线性投影）；`pac_scale_init: first`（投影初值只通过 0.25 s 一半）；`broadband_alignment: add`（每个电极、每个 0.25 s patch 一个标量：120 个慢→快频带对的 \|Z_ij\| / std_t(A_j) 的均值，乘一个零初始化的逐频带向量加到 token） | 26505745 | `bbdc5f866e65f69beac4` | `86bc2d7cb2f97ae1f9fea48b7135f8338eddcd10389dba10c5b65f3c19f5a5c8` |
| T1 | [tuev-select-pairgate](../configs/model/tuev-select-pairgate.yaml) | `pair_gate: learned`：每个（目标带，源带）一个零初始化的 log 增益，在对齐权重归一化之前乘到 \|Z_ij\| 上 | 26505748 | `bb00a25babbe85432de2` | `32b3ada76cab0bbbc3e6b9c03de38f7ecef6d50a5d5d9f49441e69d0dd8bc95e` |
| T3 | [tuev-select-sourcegate](../configs/model/tuev-select-sourcegate.yaml) | `pair_gate: source`，`source_groups: [0, 0, 0, 2, 2, 1]`（病理 / 正常 / 非脑），`source_group_weights: [1.3417, 0.5717, 1.9776]`，`source_aux_weight: 1.0`：小网络读 0.25 s 耦合幅度预测窗口的来源组（辅助交叉熵），其后验混合三张增益表 | 26505749 | `91c6ba4edb6ae98d96ed` | `414011c893b8405842a4c74ac01f70b329c72b5ab7c67858f89dc116deaf7a12` |
| S0 | [tusz-select-reference](../configs/model/tusz-select-reference.yaml) | TUSZ 参照；`3a0d527cd2686f53f7ea` 的配方，只差 `name`、`group`、`seed: 2`、`max_hours: 8.0` | 26505746 | `1fd0b967f42817492afb` | `77b953246e3dd4d4b8874771e7902d9165e5eb238e1d912ca88d0c3722fefb8f` |
| S1 | [tusz-select-artifactmix](../configs/model/tusz-select-artifactmix.yaml) | `artifact_mix`：`probability: 0.3`，`labels: [3, 4]`（TUEV 训练集的 EYEM、ARTF，11,537 个窗口），`scale: [0.5, 1.5]`；标签不变 | 26505747 | `d59adeb33e75a22ff2e6` | `6ccbfce2ad55bcb9297b4d8d39650b41b5a0fbb1a53eec62443976e5455902e0` |
| S2 | [tusz-select-sourcegate](../configs/model/tusz-select-sourcegate.yaml) | S0 加 `pair_gate: source` 和 `source_gate_checkpoint`（加载 T3 的来源网络和增益表并冻结）；在 T3 完成后启动 | 26505753 | `411b0fb102efe3081644` | `b52facbf1d92a62e1e8189b60ba8ee3dc4c330f04d353cbcbde1c09de5819596` |

T0、T2、S0、S1 是第一批；T1、T3、S2 是第二批（附录材料，第一批提交后以较低优先级排队）。另有两个 20 步的 GPU smoke 任务（26505742、26505743）。checkpoint 在 Torch `/scratch/zz5070/CFM4EEG-select-20261214/runs/<运行名>/seed2/`。

预先写下的预测和判定（按点估计判定；点估计成立但区间包含门限的记为“未分辨”）：

| 预测 | 臂 | 值 | 95% 区间 | 判定 |
|---|---|---:|---|---|
| 1. κ(臂) − κ(T0) ≥ −0.01 | T1 | −0.0037 | −0.0328 至 0.0278 | 成立，未分辨 |
| | T2 | +0.0316 | 0.0009 至 0.0653 | 成立 |
| | T3 | +0.0133 | −0.0172 至 0.0469 | 成立，未分辨 |
| 2. 下降(臂) − 下降(S0) < 0（PR-AUC） | S1 | −0.0162 | −0.0249 至 −0.0083 | 成立 |
| | S2 | −0.0034 | −0.0079 至 0.0011 | 成立，未分辨 |
| 3. PR-AUC(臂) − PR-AUC(S0) ≥ −0.01 | S1 | −0.0902 | −0.1446 至 −0.0416 | **不成立** |
| | S2 | −0.0231 | −0.0435 至 −0.0030 | 不成立，未分辨 |

TUEV（测试 29,421）：

| 臂 | κ | 95% 区间 | balanced acc | 95% 区间 | κ：臂 − T0 | 最优 epoch |
|---|---:|---|---:|---|---:|---:|
| T0 参照 | 0.6706 | 0.6014 至 0.7320 | 0.6245 | 0.5822 至 0.6640 | | 3 |
| T2 双窗 + 宽带对齐 | 0.7022 | 0.6407 至 0.7581 | 0.6796 | 0.6329 至 0.7444 | +0.0316 | 5 |
| T1 频带对增益 | 0.6669 | 0.6103 至 0.7207 | 0.6133 | 0.5689 至 0.6611 | −0.0037 | 5 |
| T3 来源监督门 | 0.6839 | 0.6233 至 0.7410 | 0.6378 | 0.5895 至 0.6937 | +0.0133 | 5 |

各类召回率：

| 臂 | SPSW | GPED | PLED | EYEM | ARTF | BCKG |
|---|---:|---:|---:|---:|---:|---:|
| T0 | 0.0282 | 0.8157 | 0.5991 | 0.7356 | 0.6792 | 0.8894 |
| T2 | 0.2152 | 0.8219 | 0.6662 | 0.8328 | 0.6361 | 0.9054 |
| T1 | 0.1076 | 0.7069 | 0.6762 | 0.6778 | 0.5926 | 0.9189 |
| T3 | 0.1623 | 0.7736 | 0.6732 | 0.6900 | 0.6162 | 0.9119 |

T2 − T0 的召回率差：SPSW +0.187（0.050 至 0.477），EYEM +0.097（0.012 至 0.181），PLED +0.067（0.003 至 0.138），GPED +0.006（−0.037 至 0.071），ARTF −0.043（−0.114 至 0.009），BCKG +0.016（−0.009 至 0.044）。

TUSZ（测试 46,091）：

| 臂 | 干净 PR-AUC | 95% 区间 | 干净 AUROC | 注入后 PR-AUC | 下降 | 仅被注入窗口的下降 | 选中的 checkpoint |
|---|---:|---|---:|---:|---:|---:|---|
| S0 参照 | 0.6787 | 0.5784 至 0.7506 | 0.9309 | 0.6532 | 0.0256 | 0.0760 | epoch 1 step 5200 |
| S1 伪迹增强 | 0.5885 | 0.4716 至 0.6800 | 0.9180 | 0.5791 | 0.0094 | 0.0278 | epoch 1 step 2000 |
| S2 冻结的 T3 门 | 0.6556 | 0.5547 至 0.7307 | 0.9266 | 0.6335 | 0.0221 | 0.0703 | epoch 1 step 5200 |

| 臂 − S0 | 干净 PR-AUC | 干净 AUROC | 下降（PR-AUC） | 注入后 PR-AUC |
|---|---|---|---|---|
| S1 | −0.0902（−0.1446 至 −0.0416） | −0.0129（−0.0197 至 −0.0066） | −0.0162（−0.0249 至 −0.0083） | −0.0741（−0.1242 至 −0.0296） |
| S2 | −0.0231（−0.0435 至 −0.0030） | −0.0044（−0.0083 至 −0.0002） | −0.0034（−0.0079 至 0.0011） | −0.0197（−0.0387 至 −0.0017） |

描述性的量（不用于任何预测）：

- T2 的投影：0.25 s 一半的 Frobenius 范数 10.86，5 s 一半 1.93（初值 0）；对齐向量逐频带范数 0.09–0.16（初值 0）。
- T1 的 log 增益在 −0.092 至 0.115 之间。T3 的三张增益表在 ±0.13 以内。
- T3 来源网络在测试窗口上的平均后验（病理，正常，非脑）：SPSW (0.54, 0.23, 0.24)，GPED (0.50, 0.25, 0.25)，PLED (0.52, 0.28, 0.20)，EYEM (0.30, 0.41, 0.29)，ARTF (0.18, 0.31, 0.52)，BCKG (0.29, 0.48, 0.23)。S2 在 TUSZ 上：发作 (0.42, 0.27, 0.31)，非发作 (0.36, 0.37, 0.27)。
- 测试窗口之间交换耦合（`sample_shuffle`）后，四个 TUEV 臂的 κ 都掉到 0.19–0.20（T0 0.1973，T1 0.1974，T2 0.1935，T3 0.1960），与 [D2](#d2) 一致。
- TUEV 伪迹库（训练集 EYEM、ARTF）窗口标准差的中位数是 TUSZ 训练窗口的 2.12 倍，所以缩放 0.5–1.5 时加入的窗口通常比原信号大。

**结论：** TUEV 上三个臂都没有把 κ 拉低超过 0.01，T2 高 0.032；TUSZ 上伪迹增强把注入造成的下降从 0.026 减到 0.009，但干净 PR-AUC 低 0.090，冻结的来源门两个方向都变化很小。

**注意：**
- 每个臂一次训练（seed 2）。两个单次运行的差包含区间没有度量的训练噪声；2026-12-13 的审计里同一个 TUEV 模型的两个 seed 相差 0.028 κ。
- **T2 的 +0.032 不能归因，也不是“把机制分开了”的证据。** T2 同时改了两个部件：5 s 第二窗口（经一个初值为“只通过 0.25 s”的投影混合）和宽带对齐标量；预算里没有把它们分开的臂。见 [4 决策](4-decisions.md) D-068。
- T0 重复 `45f54552dcdcf8d5522b` 的配方（A100，κ 0.6736），在 L40S 上得 0.6706；S0 重复 `3a0d527cd2686f53f7ea`（seed 0，PR-AUC 0.6581）的配方，seed 2 得 0.6787。
- S0 在注入下只损失 0.026 PR-AUC（被注入窗口上 0.076），可改进的空间本来就小；S1 在注入后的测试集上也低于 S0（0.5791 对 0.6532）。
- 注入测试的伪迹与 S1 的训练增强同属一个家族（TUEV 测试集对训练集），度量的是对这一家族的鲁棒性。加入的 TUEV 窗口是含伪迹的 5 s EEG，不是单独的伪迹。
- TUEV 和 TUSZ 都来自 TUH，受试者可能重叠，没有检查。T3 的来源标签是窗口的事件标签，套用到该窗口的每个电极和 patch。
- 各臂评估脚本在干净测试集上的 logits 与训练器自己的测试分数一致（最大绝对差 0.0）。测试数字只从验证集最优的 checkpoint 读一次。
- TUSZ 记录在台账里的 `protocol` 是 `protocol_not_bound`（见第 4 节第 9 行）。
- 探测、申请和每个任务的起止时间在审计的 Compute 一节；原始结果、logits、日志在 `.local/workspace/maintenance/op-coupling-selection-20261214/`。

### (i) 暂停的特征先验研究

<a id="h2"></a>

#### H2. 冻结附加试验：T2 的两个部件逐个验证

| 项 | 内容 |
|---|---|
| 问题 | [H1](#h1) 的 T2 同时加了 5 s 第二窗口和宽带对齐标量，κ 高 0.032 但不能归因。两个部件哪个有用，是不是因为耦合 |
| 日期 | 方案 2026-12-15（`ee280c5`，在任何一个臂训练之前推送）；配方补记 `aa328cf`（预跑之后、正式臂开始之前推送）；训练和评估 2026-12-14 11:42 至 14:24（EST） |
| 设计 | 每个臂 = T0 模型（`10086a63fc0a16499b0e`，κ 0.6706）加新增参数。T0 的 139 个张量从 checkpoint 载入并冻结，只训练新增参数。两个部件初值为中性，所以每个臂起点与 T0 完全相同（前 256 个测试窗口 logits 最大绝对差 0.0） |
| 数据与协议 | TUEV shared16，测试 29,421 窗口 |
| 训练与 seed | seed 2，每臂一次。数据、增强、损失与 T0 相同；AdamW 只作用于新增参数，weight decay 0，cosine，5 epoch。学习率来自只用验证集的预跑（A、B 各试 1e-3 和 1e-4）：A 和 A 对照 1e-3，B、B 对照、A+B 1e-4。按验证集 κ 选 epoch，起点不参选 |
| 硬件 | Torch，`torch_pr_637_general` / `l40s_public`，每个任务 1 张 NVIDIA L40S、4 CPU、20G。`torch_pr_637_tandon_priority` 上的孪生任务全部被启动锁取消，每个臂只跑一次。合计 7.5 GPU 小时（预算 20）。没有使用 145 |
| 指标 | Cohen κ、balanced accuracy、各类 one-vs-rest AUC；相对 T0 或对照的配对 log-odds（真实类别的 log p − log(1 − p)，逐窗口相减），主指标为六类均值的平均（class-balanced） |
| 区间 | 配对块 bootstrap：80 块，每块 368 窗口，2,000 次，seed 20261215，百分位 95%；没有重采样被丢弃。只反映测试集抽样 |
| 来源 | [审计](../experiments/audits/frozen-addon-20261215.md) · [JSON](../experiments/audits/frozen-addon-20261215.json) · [方案](../experiments/audits/frozen-addon-plan-20261215.md)；代码 `paclock_bench/training/addon.py`，脚本 `scripts/experiments/frozen_addon_{step0,report}.py`、`frozen_addon.slurm`，测试 `tests/test_frozen_addon.py` |

| 臂 | 配置 | 新增内容（只有这些参数训练） | job | record_id | 选中 epoch / 验证 κ | κ | balanced accuracy | 平均 AUC |
|---|---|---|---|---|---|---:|---:|---:|
| T0 | [tuev-select-reference](../configs/model/tuev-select-reference.yaml) | 参照，不训练 | 26505744 | `10086a63fc0a16499b0e` | 验证 κ 0.6108 | 0.6706 | 0.6245 | 0.9375 |
| A | [tuev-addon-long](../configs/model/tuev-addon-long.yaml) | 5 s 第二窗口，`scale_proj`（32,896 个参数） | 26592166 | `fd1cc1e46ec2b6fef5ac` | 2 / 0.6058 | 0.6888 | 0.6344 | 0.9418 |
| A 对照 | [tuev-addon-long-shift](../configs/model/tuev-addon-long-shift.yaml) | 同 A，但 5 s 矩取自包络相对相位循环移位 1.25–3.75 s 之后的信号（`pac_window_surrogate: circular_shift`） | 26592168 | `f29bb46e81b79d06bac2` | 5 / 0.5954 | 0.6723 | 0.6213 | 0.9371 |
| B | [tuev-addon-align](../configs/model/tuev-addon-align.yaml) | 宽带对齐标量，`alignment_weight`（2,048 个参数） | 26592170 | `33bcde9ba9218317112b` | 1 / 0.6089 | 0.6758 | 0.6187 | 0.9364 |
| B 对照 | [tuev-addon-align-power](../configs/model/tuev-addon-align-power.yaml) | 同 B，但标量是各频带 log(1 + 平均包络) 的均值，仿射映射到 B 的均值和标准差（`broadband_alignment: power`） | 26592172 | `74a42de096bb66a3c9a9` | 1 / 0.6079 | 0.6759 | 0.6186 | 0.9364 |
| A+B | [tuev-addon-both](../configs/model/tuev-addon-both.yaml) | 两个部件 | 26592174 | `8952619c0b28cf6fcdc9` | 1 / 0.6019 | 0.6796 | 0.6315 | 0.9330 |

事先写定的预测（class-balanced 配对 log-odds）：

| 预测 | 值 | 95% 区间 | 结果 |
|---|---:|---|---|
| 1. A 高于它的对照 | +0.010 | −0.043 至 +0.077 | 成立，未分辨 |
| 2. B 高于它的对照 | +0.003 | +0.002 至 +0.006 | 成立 |
| 3. A 相对对照的增益在 GPED、PLED 更大 | +0.058 | −0.096 至 +0.178 | 成立，未分辨 |
| 4. B 相对对照的增益在 SPSW、EYEM、ARTF、BCKG 更大 | −0.001 | −0.005 至 +0.004 | 不成立，未分辨 |
| 5. A+B 高于 T0 | −0.042 | −0.097 至 +0.006 | 不成立，未分辨 |

相对 T0：κ A +0.018（−0.001 至 +0.041），A 对照 +0.002（−0.016 至 +0.022），B +0.005（−0.002 至 +0.015），B 对照 +0.005（−0.002 至 +0.015），A+B +0.009（−0.015 至 +0.034）。class-balanced log-odds 五个臂都低于 T0（A −0.060，A 对照 −0.071，B −0.024，B 对照 −0.027，A+B −0.042）。

**结论：** 没有哪个臂以可分辨的区间超过 T0，T2 的 +0.032 没有被附加训练复现，仍然不能归因。B 和它的功率对照实际上是同一个模型（κ 0.6758 对 0.6759，学到的向量大小几乎相同），预测 2 按规则成立但差值只有 0.003，这条通路起的是逐频带偏置的作用。A 相对对照在主指标上未分辨；唯一分辨得出的是 PLED（log-odds +0.169，+0.019 至 +0.311；AUC +0.020，+0.009 至 +0.032），GPED 方向相反。两个部件都不能写成“分开了机制”的证据，都不进主模型。

**注意：** 每臂一次训练。验证集上所有臂在每个 epoch 都低于 T0 的 0.6108。这里测的是 T2 原样的两个部件，不是方法审计建议重新定义的部件。PLED 一项不是单独预先登记的预测。台账 1,777 → 1,786 条：5 个正式臂，另有 4 条预跑记录（只用验证集，无测试分数）。

<a id="h3"></a>

#### H3. 两个形态算子的分级检验（一致性、重复）

| 项 | 内容 |
|---|---|
| 问题 | [2 方法与数据](2-method-data.md) A9 的两个算子能否进主模型。先验证测量定义，再检查描述量对冻结表示有多少额外判别力 |
| 日期 | 方案和 G0 2026-12-15（`86e2df1`，在任何 G1 数字之前推送）；G1 结果和 G2 范围 `2daed9b`（在任何训练之前推送）；Torch 任务 2026-12-14 17:53 至 19:59（EST） |
| 设计 | 三道门：G0 合成信号（CPU）；G1 冻结参照模型，倒数第二层表示上加描述量做逻辑回归读出（只用验证集）；G2 冻结参照，只训练零初始化的写入层。滞后范围按生理定为 T = 8 个 patch（±2 s） |
| 参照模型 | TUEV `10086a63fc0a16499b0e`（seed 2，验证 κ 0.6108）；IIIC `5debb59344678e8d4308`（seed 0，验证 κ 0.5388，从本机存档复制到 Torch，验证 κ 复现） |
| 硬件 | Torch，`torch_pr_637_general` / `l40s_public`，每个任务 1 张 NVIDIA L40S、4 CPU；合计 3.63 GPU 小时。`torch_pr_637_tandon_priority` 的孪生任务全部被启动锁取消。没有使用 145 |
| 区间 | 配对块 bootstrap：连续 368 个验证窗口为一块，2,000 次，seed 20261215，百分位 95% |
| 来源 | [审计](../experiments/audits/morphology-operators-20261215.md) · [JSON](../experiments/audits/morphology-operators-20261215.json) · [方案](../experiments/audits/morphology-operators-plan-20261215.md)；代码 `paclock_bench/models/paclock/frontend/morphology.py`，脚本 `scripts/experiments/morphology_{g0,g1_extract,g1_readout,g2}.py`，测试 `tests/test_morphology_operators.py`、`tests/test_repetition_operator.py` |

G0（合成，每类 600 段，门槛事先写在脚本里）：

| 算子 | 对比 | AUC | 门槛 | |
|---|---|---:|---:|---|
| 一致性 | 尖锐瞬态 对 单对嵌套耦合 | 0.443 | ≥ 0.90 | 不过 |
| 一致性 | 尖锐瞬态 对 相位打乱（功率谱相同） | 0.531 | ≥ 0.90 | 不过 |
| 重复 | 周期性放电 对 单个孤立瞬态 | 0.950 | ≥ 0.90 | 过 |
| 重复 | 周期性放电 对 相位模式打乱（模长仍重复） | 0.980 | ≥ 0.90 | 过 |
| 重复 | 周期 ≥ 1 s 时找到真实周期（±1 patch）的比例 | 0.885 | ≥ 0.80 | 过 |

G1（重复算子；目标类平均 AUC，“表示 + 描述量”减“表示 + 相位打乱的描述量”）：

| 数据集 | 目标类 | 差值 | 95% 区间 | |
|---|---|---:|---|---|
| TUEV | GPED、PLED | −0.0064 | −0.0418 至 +0.0074 | 不过 |
| IIIC | LPD、GPD | +0.0015 | +0.0002 至 +0.0035 | 过 |

**额外判别力。** 上表衡量真实相位相对打乱相位的优势。下面保持目标类和验证窗口不变，将参照换成仅用冻结表示，检验加入描述量本身的贡献。两表均先算各目标类对其余类别的 AUC，再对两个目标类取均值。

| 数据集 | 加入重复描述量后的平均 AUC 变化 | 95% 区间 |
|---|---:|---:|
| TUEV | −0.0036 | −0.0235 至 +0.0054 |
| IIIC | +0.0012 | −0.0001 至 +0.0029 |

G2（IIIC，重复算子写入层 4,096 个参数，只用验证集；参照验证 κ 0.5388）：

| 配置 | 学习率 | job | record_id | 各 epoch 验证 κ | 最好 − 参照 |
|---|---:|---|---|---|---:|
| [iiic-morph-rep-lr1e-3](../configs/model/iiic-morph-rep-lr1e-3.yaml) | 1e-3 | 26616750 | `7a3679805dea32eebb8a` | 0.5370、0.5370、0.5378、0.5386、0.5384 | −0.0001 |
| [iiic-morph-rep-lr1e-4](../configs/model/iiic-morph-rep-lr1e-4.yaml) | 1e-4 | 26616752 | `a94ad1420b898c58572d` | 0.5376、0.5367、0.5361、0.5359、0.5359 | −0.0012 |

**设计取舍。** 一致性标量 `|κ_j|` 在尖锐瞬态、嵌套耦合、相位打乱信号和纯噪声上的中位数都约为 0.87。最慢的六个频带（0.5–3.2 Hz）互相重叠且模长最大，主导了加权结果。去掉这些项后，单频带 AUC 最高为 0.70。复数形状码没有单独检验。

重复描述量单独读出 GPED、PLED、LPD、GPD 的验证 AUC 依次为 0.84、0.88、0.80、0.91。相对仅用冻结表示的两项增量区间均跨零，IIIC 写入层在两个学习率下都未达到参照验证 κ。因此两个算子都留在主模型之外。现有结果无法判断编码器保留了多少重复信息。

**注意：** G2 在两次只用验证集的训练之后停止，相位打乱对照没有训练，测试集没有读，方案里针对测试集的预测没有评估。G1 的读出用的是按窗口汇总的描述量。没有做的：带算子从头训练、TUSZ、换更长窗口或不重叠频带重新定义一致性。台账 1,786 → 1,788 条（两条只有验证曲线的记录）。

<a id="i1"></a>

#### I1. 特征先验：六类手工特征（Tang 等）的预测，再注入小编码器验证

> **状态：paused。** 第一步（特征层面的预测）完成并冻结；第二步（注入小编码器）的代码和配置已提交，训练结果没有进入台账或审计。

**第一步：验证集增量（也回答 (a) 的“哪类特征有信息”）**

| 项 | 内容 |
|---|---|
| 问题 | 在 96 列频域基线之上，时域、时频、复杂度、跨频、跨通道五类特征各自在验证集上增加多少；预测每个数据集的最优和最弱一类，冻结后再做第二步 |
| 日期 | 预测冻结 2026-12-08T17:51:01Z；SHA-256 `a0cbcc6aba357bff4e44940a2b4a2954a89250af915e8ddaab080da5bb5c204c`；提交 `012f72c` |
| 数据 | TUEV（68,445 / 15,487）、ISRUC（69,420 / 9,360）、IIIC（73,637 / 15,778）、TUSZ（326,668 / 156,395）的训练 / 验证窗口。**只评估验证集** |
| 特征 | Tang 等 v2 附录 A 的 63 个特征，六类各 16 / 10 / 11 / 7 / 5 / 14 项；每项按通道汇总为均值、标准差、最小、最大、中位、四分位距。跨频一类 = 三组 Tort MI + 两组包络相关 |
| 分类器 | 类别加权 L2 逻辑回归；C 用频域基线的验证分数在 {0.0001, 0.001, 0.01, 0.1} 中选，对该数据集所有组合固定；每个数据集 37 个组合；安慰剂为同维高斯噪声，seed 4311–4315 |
| 硬件 | Torch `cs` 分区 CPU；603 个分片、835,182 个窗口，4.76 CPU 小时 |
| 指标 | TUEV、ISRUC、IIIC 为 κ；TUSZ 为梯形 PR-AUC。下表为加入该类后的验证分数减去加入同维高斯噪声的五次平均 |
| 来源 | [审计](../experiments/audits/feature-priors-step1-20261209.md) · [特征定义](../experiments/audits/feature-priors-features-20261209.md) · [冻结的预测 JSON](../experiments/audits/feature-priors-predictions-20261209.json) |

| 数据集 | 频域单独 | 时域 | 时频 | 复杂度 | 跨频 | 跨通道 | 预测最优 / 最弱 |
|---|---:|---:|---:|---:|---:|---:|---|
| TUEV | 0.3042 | -0.0134 | +0.0614 | +0.0265 | -0.0069 | +0.0055 | 时频 / 时域 |
| ISRUC | 0.6552 | +0.0296 | +0.0396 | +0.0197 | +0.0063 | +0.0110 | 时频 / 跨频 |
| IIIC | 0.3361 | +0.0644 | +0.0834 | +0.0413 | +0.0567 | +0.0388 | 时频 / 跨通道 |
| TUSZ | 0.1087 | +0.0266 | +0.0689 | +0.0143 | +0.0178 | +0.0149 | 时频 / 复杂度 |

**结论：** 四个数据集上增量最大的都是时频一类。跨频一类（含 PAC）在 TUEV 验证集上相对 96 列频域基线没有增量（−0.0069；原始增量 −0.0021 [−0.0104, +0.0058]），在 IIIC 上有 +0.0567。

**注意：**
- 这和 [A1](#a1)“PAC 在功率之上 +0.102”不矛盾，但条件不同：A1 的基线是 30 维功率、看测试集、通道摘要不同；这里基线是 96 列频域特征（含相对能量、比值、谱熵等）、看验证集。引用任何一个都要带上基线。
- 区间按验证窗口重采样，没有计入用同一验证集选 C 和选排名的影响，也没有按受试者聚类。
- IIIC 的非有限值按训练中位数填充（训练 / 验证 / 测试替换元素数 1060752 / 257376 / 234528），TUSZ 训练集 61740。ISRUC 的 γ 带上限 35 Hz，IIIC 40 Hz。

**第二步：注入小编码器（未完成）**

| 项 | 内容 |
|---|---|
| 设计 | 固定的小编码器：CfFT 前端不带 PAC，`d_model: 64`，`depth: 2`，`head: mean`，`pac_token_mode: identity`，`prior_injection` 选择注入方式；各类特征真实对打乱的差作为该类的贡献 |
| 配置 | [tuev-prior-tiny.yaml](../configs/model/tuev-prior-tiny.yaml)（`name: tuev-prior-none`，seed 2）、[isruc-prior-tiny.yaml](../configs/model/isruc-prior-tiny.yaml)、[iiic-prior-tiny.yaml](../configs/model/iiic-prior-tiny.yaml)、[tusz-prior-tiny.yaml](../configs/model/tusz-prior-tiny.yaml)（后三个文件里是 seed 0）；代码提交 `0f7f594` |
| 状态 | `runs.csv` 里没有任何 `prior` 运行，`experiments/audits/` 里没有第二步的审计。项目笔记记载 2026-12-09 在 Torch 提交过 TUEV、ISRUC、IIIC 的任务（工作目录 `/scratch/zz5070/CFM4EEG-priors-20261209/`），TUSZ 没有启动；这些结果**没有取回，本页无法核实** |

暂停的原因和是否恢复见 [4 决策](4-decisions.md) 和 [5 进度](5-progress.md)。

### J. v6 补充分析与复核，2026-12-15

四项分析复用已经看过的测试集。每份方案在计算对应的新结果前冻结。P0 是事后诊断。CPU 分析的权重、分母、输入和代码散列在各自审计中。本轮没有新增神经网络训练记录，台账保持 1,788 条。这里的 S1 和 S2 指补充分析，与 H1 的训练臂分开。

<a id="j1"></a>
#### J1. 同一批 TUEV 窗口上的持续性、读出和召回差

[固定方案 413a7b0](../experiments/audits/v6-bridge-plan.md) · [统计与复现](../experiments/audits/v6-bridge.md) · [样本分母](../experiments/audits/v6-support.md) · [整体读出敏感性](../experiments/audits/v6-readout-sensitivity.md)

双轴旋转与独立训练的 identity 按种子配对。seed 0 对应 `491c3b552f8c14fbfcad` 与 `b9ede9479bf51f079902`，seed 2 对应 `55ab79f81fa6a6377b3e` 与 `b2b022d79e77cb132bfd`。本地 CPU 重放自然顺序的预测，κ 分别为 0.6846 对 0.6164、0.7134 对 0.6991。29,421 行共有 3,243 个不同波形，其中 144 个有多个标签。每个重复波形的全部副本在同一区块，配对重采样 10,000 次，随机种子 20261215。

| 类别 | 过门限标注 / 不同波形 | seed 0 调整斜率 [98.75%] | seed 2 调整斜率 [98.75%] |
|---|---:|---:|---:|
| GPED | 3,954 / 519 | −6.09 [−29.30, +18.53] | +9.69 [−11.23, +22.29] |
| PLED | 1,475 / 517 | −6.04 [−15.51, +8.33] | +9.81 [−10.62, +29.42] |

斜率单位是持续性每增加四个有效片段，旋转相对 identity 的召回率差变化的百分点。调整五个频带能量和慢波周期数，四个主比较使用 Bonferroni 校正。波形等权后 GPED 的两次斜率为 +2.69 和 +8.08，区间均跨零。事后重新计算全体标注的 PAC 读出和 κ 时，每个波形总权重相同得到 token ΔR² +0.1140、+0.0980，κ 差 +0.0405、+0.0209，两个 κ 区间都包含零。

<a id="j2"></a>
#### J2. 六任务频谱与 PAC 图谱

[固定方案 ecee0b6](../experiments/audits/v6-atlas-plan.md) · [六任务完整表](../experiments/audits/v6-atlas.md) · [波形等权与同块重采样](../experiments/audits/v6-atlas-coblock.md) · [IIIC 标签证据](../experiments/audits/v6-iiic.md)

Torch CPU。训练集拟合频谱 F、PAC P、F+P 和五个 F+随机置换 P 探针。C 按 F 的验证分数确定。置换种子 4311–4315，配对重采样种子 20261215，连续 368 行一块，共 2,000 次。95% 描述性区间以训练结果为条件。独立复核全部 48 个测试分数及抽查的 480 个重采样分数。

| 数据集 | 指标 | F 测试 | F+P 测试 | 测试增量 [95%] | 验证增量 |
|---|---|---:|---:|---:|---:|
| TUEV | κ | 0.4614 | 0.5294 | +0.0680 [+0.0384, +0.0986] | −0.0088 |
| IIIC | κ | 0.3091 | 0.3605 | +0.0514 [+0.0323, +0.0700] | +0.0542 |
| ISRUC | κ | 0.6284 | 0.6236 | −0.0048 [−0.0131, +0.0027] | −0.0007 |
| TUSZ | PR-AUC | 0.2793 | 0.2963 | +0.0170 [+0.0049, +0.0347] | +0.0115 |
| CHB-MIT 富集 | PR-AUC | 0.1980 | 0.3300 | +0.1320 [+0.0501, +0.2192] | +0.0325 |
| TUAB 旧版 | AUROC | 0.8151 | 0.8161 | +0.0009 [−0.0011, +0.0027] | +0.0016 |

按未舍入值求差。TUEV 的周期性放电相对背景 δ→β MI 为 3.117 倍，波形等权后为 1.999 倍。IIIC 相对 Other 为 1.682 倍。富集 CHB-MIT 只有两名测试受试者，含 162 个额外发作窗口。TUAB 训练与验证重叠三人，测试 ID 独立。该图谱不估计神经网络旋转带来的收益。

<a id="iiic-patterns"></a>

**IIIC 的四类波形。** 下表摘自[原图谱](../experiments/audits/v6-atlas.md)，只重新排列已有测试结果。先在每个窗口内对导联的 δ→β MI 取均值，再用各类中位数除以 Other 的中位数。方括号为原报告的 95% 分块区间。

| 空间分布 | 周期性放电 | 节律性 δ 活动 |
|---|---|---|
| 偏侧 | LPD 1.676 [1.408, 1.956] | LRDA 0.849 [0.769, 0.931] |
| 广泛 | GPD 1.690 [1.184, 2.370] | GRDA 0.887 [0.828, 0.946] |

两个空间分组都呈现放电高、节律性 δ 活动低的方向。这些区间分别比较各类与 Other，不能直接检验 LPD 对 LRDA 或 GPD 对 GRDA 的区分能力。[F1](#f1) 中 IIIC 的六分类 κ 差为 −0.0266，两模型训练硬件不同。两份模型在原验证集的具体误判去向见 [K1](#k1)。

<a id="j3"></a>
#### J3. 睡眠对照与合成检出率

[固定方案 8c6caa9](../experiments/audits/v6-sleep-plan.md) · [结果及运行记录](../experiments/audits/v6-sleep.md) · [独立计算](../experiments/audits/v6-sleep-verification.json)

Torch CPU。ISRUC 训练集 69,420 个 epoch 确定 MI 门限。测试集 10 人、8,700 个 30 s epoch，共 52,200 个通道片段。另切成 313,200 个 5 s 通道片段。5 s 和 30 s 使用不同检测规则。整段慢波–纺锤频段规则在 q90 下有 31 个候选，其中 N2 有 26 个，清醒期 5 个。N2+N3 对清醒期的受试者内平均差为 +0.0365 个百分点 [−0.0655, +0.1261]，Holm 校正 p=0.50。合成评估的八次和两次调制分别检出 598/600、17/600。短窗检验使用 ISRUC 门限，稀疏事件的漏检限制了生理解释。

<a id="j4"></a>
#### J4. TUEV 高 MI 单元的无监督分组与未归类病理单元的去向

[固定方案 d771fb3](../experiments/audits/v6-cluster-plan.md) · [结果和复现](../experiments/audits/v6-cluster.md)

本地 CPU。1,227 个波形的 5,246 个不同波形–通道达到 δ→β MI 的训练集 q90。全部进入聚类。对 [P、B、H、R](2-method-data.md#structure-metrics) 逐列标准化后拟合 k-means，预定三组，随机种子 1215、30 次初始化。H 缺失 649 个，按中位数 0.3603 填补，其中 A 组 519 个，B 组 130 个。下表还原到原单位，均值含填补值。

| 簇 | 不同波形–通道 | P | B | H | R |
|---|---:|---:|---:|---:|---:|
| A | 1,382 | 5.32 | 1.919 | 0.367 | 0.136 |
| B | 2,472 | 10.91 | 1.145 | 0.267 | 0.372 |
| C | 1,392 | 12.03 | 1.146 | 0.609 | 0.407 |

**标签只用于分组后的统计。** 在各类高 MI 单元中，按波形重复次数倒数加权，B+C 占 GPED 的 78.8%（47.7+31.1）、PLED 的 90.7%（63.0+27.7）、背景的 8.8%（7.5+1.3）。只看旧规则未归类的病理单元，B+C 的份额为 89.1%，改为标注等权后为 81.4%。

**解释边界。** 按波形重采样 100 次后，未抽中波形上的 ARI 中位数 0.954。移除 H 或将门限改为 q75 后，与原分组的 ARI 分别为 0.270、0.380。三簇是描述性选择。以上占比不能用作分类准确率，也不能分离 R 的独立贡献。[J2](#j2) 的六库分类器只加入三对 MI。四项结构量在全部窗口上的增量见后来的 [L2](#l2)。

### K. 从信号特征到训练目标

<a id="k1"></a>
#### K1. IIIC 的周期性放电与节律性 δ 活动，2026-12-16

[冻结方案 c9a0d92](../experiments/audits/iiic-shape-plan-20261215.md) · [结果与图](../experiments/audits/iiic-shape/analysis-report.md) · [统计附录](../experiments/audits/iiic-shape/stats-appendix.md) · [主分析汇总](../experiments/audits/iiic-shape/report.json) · [重拟合汇总](../experiments/audits/iiic-shape/refit.json) · [D-087](4-decisions.md#d087)

**比较对象。** [F1](#f1) 的两个双轴 seed 0 检查点，旋转 `5debb59344678e8d4308` 与恒等对照 `5c70a5e64af509aed8be`。原训练硬件为 MI210 和 H100，均在验证集选过权重。这次在同一张 L40S 回放，复现验证 κ 0.5388 与 0.5629。当前代码按台账配置构建时，两者初始状态的 139 个张量逐项相同。旧旋转记录只有数据创建时间，无法核实两次原训练输入及初始化逐项相同。此前已看过 [J2](#iiic-patterns) 的测试集汇总，本次探索性分析不读测试划分。

**方法。** 在 73,637 个训练窗口上按标签对拟合平衡 L2 逻辑回归，验证集共 15,778 窗。基线 B 包含 96 项频谱与 16 项左右对数功率差，分别加整窗 δ→β MI 的六项通道汇总，或加位置编码前沿导联和时间平均后的 2,048 维 token。另用原六分类器对应两类的 logit 之差排序，保留该真值对的全部窗口。下表是 AUROC 差，形态与空间均值各对两项等权。区间来自原序 368 窗分块的 2,000 次配对重采样。

| 对比 | 偏侧 LPD 对 LRDA | 广泛 GPD 对 GRDA | 波形均值及 95% 区间 | 空间均值 |
|---|---:|---:|---:|---:|
| B 加 MI 相对 B | +0.0790 | +0.0355 | +0.0573 [+0.0381, +0.0819] | +0.0074 |
| B 加旋转 token 相对 B 加恒等 token | +0.0734 | +0.0471 | +0.0603 [+0.0384, +0.0870] | +0.0014 |
| 同权重，B 加旋转后相对 B 加旋转前 | +0.0725 | +0.0444 | +0.0585 [+0.0381, +0.0831] | +0.0012 |
| 最终分数，旋转减恒等（主指标） | −0.0278 | −0.0037 | −0.0158 [−0.0276, −0.0064] | −0.0028 |

**定位。** 空间对照为 LPD 对 GPD、LRDA 对 GRDA。独立模型的 token 波形优势比空间优势高 0.0589 [+0.0344, +0.0886]。两臂的最终波形 AUROC 均值（旋转 0.9518、恒等 0.9676）都高于各自的早期探针（0.9387、0.8784），无法据此说编码器丢失了波形信息。换用 736 窗分块或剔除含平坦导联的 590 窗，主结论方向相同。区间不反映患者之间或神经网络训练之间的变异。

**误判。** [六类矩阵](../experiments/audits/iiic-shape/figures/confusions.png)中，旋转模型在偏侧两类净少判对 576 窗，广泛两类净多判对 228 窗，Other 和 SZ 两类合计净多判对 43 窗。对四个重点类分别以该真类全部窗口为分母，再等权平均，旋转模型判成 Other/SZ 为 23.08%，只错空间 7.62%，只错波形 5.57%，两者都错 1.05%。主要错误去向未达到形态辅助头的启动条件。

**重抽训练窗口。** [额外检验](../experiments/audits/iiic-shape/stats-appendix.md#refits)固定两份网络、缺失值填补和标准化，每次独立重抽训练块，在对应的原验证抽样上比较。2,000 组共 20,000 个探针均首次收敛。两对波形 AUROC 差先等权平均，再取 2,000 次的中位数及 95% 分位区间。旋转相对独立恒等对照为 +0.0610 [+0.0363, +0.0907]，相对同权重旋转前为 +0.0594 [+0.0361, +0.0884]。主表仍报原探针的点估计。[独立复算](../experiments/audits/iiic-shape/checks/refit.json)覆盖每个任务和全部 72 个汇总数字。

**事后逐窗核查。** 原矩阵给出净差。[逐窗配对](../experiments/audits/iiic-shape/stats-appendix.md#paired)后，偏侧两类只有恒等对照判对 785 窗，只有旋转模型判对 209 窗。前 785 窗中，旋转模型在 421 窗判成 Other 或 SZ，125 窗只错波形。全六类两模型预测不同的 3,993 窗中，996 窗两边都错。[配对图](../experiments/audits/iiic-shape/figures/paired-decisions.png)按真类列出各自独有的正确预测。该核查不参与原判据。

<a id="k1-lateral"></a>
##### 偏侧两类净少判对的 576 窗，错误去了哪里？

对[原始计数](../experiments/audits/iiic-shape/stats-appendix.md#error-counts)中 LPD 和 LRDA 两行按去向分别相加，并用[逐窗交叉表](../experiments/audits/iiic-shape/switches.json)复核。两模型使用同一批 4,647 个验证窗。下表是事后汇总，差值为旋转减无旋转。

| 六分类结果 | 无旋转 | 旋转 | 窗数净变化 |
|---|---:|---:|---:|
| 判对 | 2,963 | 2,387 | −576 |
| 判成 Other 或发作（SZ） | 982 | 1,305 | +323 |
| 只错空间，偏侧判成广泛 | 464 | 633 | +169 |
| 空间和波形都错 | 13 | 60 | +47 |
| 只错波形，LPD 与 LRDA 互判 | 225 | 262 | +37 |

净差包含两个方向的变化。上文的 421 窗只统计无旋转判对、旋转判为 Other 或 SZ 的窗口。这里的 +323 比较两模型在全部偏侧窗口上判为 Other 或 SZ 的总数。

只错空间的净增中，LRDA 判成 GRDA 从 312 增至 468（+156）。这两类的[最终排序 AUROC 差](../experiments/audits/iiic-shape/stats-appendix.md#paired-uncertainty)为 +0.0003，95% 区间为 [−0.0175, +0.0157]。[逐类分数复核](../experiments/audits/cfc-centering/analysis-report.md#k1-decision-scores)发现，GRDA 分数高于真类 LRDA 的窗数从 658 增至 934，反向从 439 降至 210。两类在零点的判断共多错 47 窗，六类竞争中两者互判多 51 窗。两类排序、零点和六类决策的区别见[比较方法](2-method-data.md#iiic-的三个比较分别回答什么)。以上计数不改变 [D-087](4-decisions.md#d087) 的判据。

<a id="l1"></a>
#### L1. 快波整体增强的片段与慢波相位，2026-12-16

**问题和设计。** [D-089](4-decisions.md#d089) 从放电的持续性提出[片段中心化问题](1-motivation.md#cfc-hypothesis)。在相同信号上，整窗中心化贡献等于局部矩加上片段均值偏离整窗时的贡献 B。检验 B 的方向一致性。在保留每个片段有符号的包络偏差和平均相位向量长度时，打乱相位方向。另比较等维的快慢包络相关（AAC）。[原计划](../experiments/audits/cfc-centering-plan-20261216.md)先于探针结果提交。

**数据与设置。** Torch Slurm CPU 单核任务。IIIC 训练 / 验证 73,637 / 15,778 窗，冻结双轴 Couplet seed 0，记录 `5debb59344678e8d4308`。TUEV shared16 为 68,445 / 15,487 条标注，seed 2，记录 `10086a63fc0a16499b0e`。16 导联，200 Hz，0.25 秒片段。固定频带为 [0.5, 4) 和 [13, 30) Hz。另取冻结滤波器中中心最接近 2.25 和 21.5 Hz 的一对。局部基线 160 列，每项新增 6 列。训练划分拟合平衡逻辑回归，C = 0.1。打乱种子 20261216，配对抽样种子 20261215。按 368 行分块抽样 2,000 次，给出固定拟合的 95% 分位区间。未重训网络，未读取测试样本。

**主结果。** [IIIC](../experiments/audits/cfc-centering/iiic.json) 按偏侧、广泛两组内的放电与节律性 δ 活动 AUROC 等权平均。固定频带下相位相对打乱在两组分别为 +0.0166 和 +0.0031。平均值如下。

| 频带 | 局部基线 | 加相位 | 加打乱项 | 加 AAC | 两项都加 | 相位减打乱及区间 |
|---|---:|---:|---:|---:|---:|---|
| 固定 | 0.8969 | 0.9068 | 0.8969 | 0.9056 | 0.9138 | +0.0098 [0.0055, 0.0148] |
| 冻结的一对 | 0.8738 | 0.8735 | 0.8737 | 0.8930 | 0.8929 | −0.0003 [−0.0011, 0.0006] |

固定频带下相位减 AAC 为 +0.0011 [−0.0046, 0.0074]，联合减 AAC 为 +0.0082 [0.0041, 0.0132]。多峰窗口里相位减打乱为 +0.0096。排除训练与验证共有的全平线波形后为 +0.0099。[TUEV](../experiments/audits/cfc-centering/tuev.json) 验证集有 1,028 个不同波形。在每组比较内给波形等权，周期性放电对 SPSW、背景、伪迹的固定频带相位减打乱分别为 −0.0085、−0.0014、+0.0169。SPSW 只有 23 个不同波形，放电对 SPSW 的加相位 AUROC 为 0.2800。

**事后对照。** [单侧换带与冻结 token](../experiments/audits/cfc-centering/followup.json) 沿用 IIIC 验证窗。保留固定慢波、换学习快波时，相位减打乱仍为 +0.0098。只换慢波时为 −0.0002。再在 K1 的 2,048 维旋转 token 与 112 个频谱和左右功率特征上加入固定频带相位，平均波形 AUROC 差为 −0.0001 [−0.0014, 0.0012]。加学习频带对的 AAC 为 +0.0025 [0.0011, 0.0043]。两种输入按首轮结果选择，不能据此给两类耦合排优劣。

**AAC 是否依赖同一时刻、同一导联？** 观察到 token 上的小幅增量后，[追加检查](../experiments/audits/cfc-centering/aac.json)在原基线上再控制两条包络各自的均值、标准差、最大值和一阶差分均方根。比较同导联同时刻的绝对相关、慢包络循环错开 2.5–7.5 秒、同时刻配对左右镜像导联。三者均新增 6 列，共用有效导联掩码。下表报告验证集 AUROC。

| 比较 | 加入单条包络统计后的基线 | 同导联同时刻 | 错开时间 | 镜像导联 |
|---|---:|---:|---:|---:|
| 偏侧放电与偏侧节律性 δ 活动 | 0.90688 | 0.90999 | 0.90690 | 0.90752 |
| 广泛放电与广泛节律性 δ 活动 | 0.97439 | 0.97478 | 0.97439 | 0.97487 |
| 两组平均 | 0.94063 | 0.94238 | 0.94065 | 0.94119 |

偏侧组中，同导联同时刻相对错开时间为 +0.00309 [0.00124, 0.00548]，相对镜像导联为 +0.00247 [0.00066, 0.00443]。广泛组两项区间均跨零。未直接检验组间差异。绝对相关无法判断两条包络是同向还是反向起伏，共同瞬态也可以使二者相关。[F3](#f3) 在片段内替换旋转参考，本次保留旋转并比较多个片段的包络均值。

[完整报告、任务与复核](../experiments/audits/cfc-centering/analysis-report.md)覆盖 50 个任务、222 次线性探针拟合。[D-090](4-decisions.md#d090) 维持原模型。事后结果只用于提出下一次独立检验的预测。

<a id="l2"></a>
#### L2. PAC 结构校准、六库特征对照与选库，2026-12-19

[预先方案](../experiments/audits/cfc-structure-20261219/plan.md) · [结论和图](../experiments/audits/cfc-structure-20261219/analysis-report.md) · [全部分数和差值](../experiments/audits/cfc-structure-20261219/stats-appendix.md) · [复算与作业](../experiments/audits/cfc-structure-20261219/reproduction.md)

1. [合成校准](../experiments/audits/cfc-structure-20261219/calibration.md)共 10,752 条。5 秒单峰、对称双峰中 N 分别检出 134/256、7/256。单带 β 包络区分规则与抖动尖波的 AUROC 为 0.906，原 R 为 0.712。P、B、H、R 按连续描述量解释。
2. 原六库 1,599,412 窗。340 组类别平衡 L2 逻辑回归，重放 [J2](#j2) 频谱与频谱加 MI 的验证和测试共 24 个分数，误差均为零。全任务在 114 维基础上加 24 维 PBHR，与同维 β 子带功率或单带包络比较。以下每列均为验证集分差，TUAB 剔除与训练重合的 3 人。未调整多重比较。

| 任务 | 指标 | 相对频谱加 MI [95% 区间] | 相对细分功率 | 相对单带包络 |
|---|---|---:|---:|---:|
| TUEV | κ | +0.0263 [−0.0025, +0.0594] | +0.0147 | +0.0229 |
| IIIC | κ | +0.0260 [+0.0141, +0.0388] | +0.0263 | −0.0030 |
| TUSZ | PR-AUC | +0.0225 [+0.0077, +0.0479] | +0.0153 | +0.0040 |
| ISRUC | κ | +0.0055 [+0.0009, +0.0097] | −0.0111 | −0.0196 |
| TUAB | AUROC | +0.0073 [+0.0005, +0.0145] | −0.0011 | +0.0010 |
| CHB-MIT | PR-AUC | +0.0754，只有两人 | +0.0669 | −0.0102 |

按患者做 1,000 次配对重采样。IIIC 缺逐窗患者键，按含重复波形归并的 368 行块重采样。TUEV 测试波形等权后，第一列从 +0.0205 降至 +0.0044。六库均未明确胜过同维包络。TUSZ 验证集完整组相对删 R 组为 −0.0004，七个滞后保留位置相对打乱为 +0.00335 [0.00067, 0.00785]，测试 +0.00544 的区间跨零。IIIC 偏侧组同导联同步 AAC 相对错时和镜像分别提高验证 AUROC 0.00557、0.00568，两项测试区间均跨零。另测整窗 AAC 和 2∶1 相位锁定。完整表保留所有方向。

3. [选库](../experiments/audits/cfc-structure-20261219/selection.json)按同一标签对和 δ→β 频带比较，训练强度绝对对数比与验证 AUROC 增量的 Spearman ρ 为 −0.029。改用相对单个 13–17 Hz 频带的差为 +0.714。对照改变了排序，六库不足以确定筛选标准。
4. [TUSZ → Siena](../experiments/audits/cfc-structure-20261219/cohort.md)使用 TUSZ 训练和填补参数，14 人按患者重采样 2,000 次。36 份可核查记录上 PR-AUC 增量为 +0.02647 [0.00521, 0.06358]，相对同维包络 +0.01153 [−0.00011, 0.04146]，AUROC 没有明确增益。旧缓存和 5 条排除记录的依据单列。

本轮为探索性分析，旧测试集已知。[D-092](4-decisions.md#d092) 保留原模型。新结果只进审计目录，神经网络台账保持 1,788 条。

<a id="pbhr-geometry"></a>
#### L2 补充，四项描述量的非冗余与信息损失，2026-12-20

[证明与文献](../experiments/audits/pbhr-geometry-20261220/proof.md) · [区间证书](../experiments/audits/pbhr-geometry-20261220/certificate.json) · [原提取器交叉检验](../experiments/audits/pbhr-geometry-20261220/crosscheck.py)

本地 CPU，提取器版本 `883377b`，两条确定性合成信号，200 Hz、单通道、5 秒和 10 秒，无训练、随机种子或检查点。固定全部频点功率、δ→β 的 18 箱均值、各片包络均值和加权活跃带数。在两个构造点，49 和 69 阶雅可比的行列式区间均排除零。用原提取器逐方向复核 2 × 11 次，最大方程残差低于 2 × 10⁻¹¹。四项局部互不冗余。保持四项和 1.5 秒最高峰不变，仍可单独改变 1 秒的相似度。结论限定在该构造附近，临床增量见上方 L2。

<a id="l3"></a>
#### L3. 跨频关系图谱：四种关系、21 个队列、两个预训练编码器，2026-12-21

[方案](../experiments/audits/cfc-atlas-20261221/plan.md) · [结论和图](../experiments/audits/cfc-atlas-20261221/analysis-report.md) · [全部数字](../experiments/audits/cfc-atlas-20261221/atlas.json) · [独立复算](../experiments/audits/cfc-atlas-20261221/replication.md) · [选库规则](../experiments/audits/cfc-atlas-20261221/selection.md)

- **设置。** PAC、AAC、PPC、PFC 写成同一种归一化相关，每种 36 列，只用不相邻的频带对。平衡逻辑回归读出，基线 M 为频谱加单频带形态（516 列），W 再加宽带波形（630 列）。特异增益是加真实耦合比加打乱时间对应的耦合多出的条件信息，单位毫比特，区间按患者聚类（IIIC 按 368 行块）。Torch L40S，代码 `scripts/experiments/cfc_atlas_*.py`，六库报告出自同一份冻结代码 src-9，E12–E14 出自 src-14。没有训练新网络，台账保持不变。
- **六库主结果。** M 之上，IIIC 的 PAC 验证 +29 [20, 38]、测试 +19 [10, 29]，AAC +39 [29, 50]、+21 [10, 31]，两者过全部四关。其他队列都没有过四关。PPC、PFC 没有一处过 Holm。
- **类别。** TUEV 增益最大的是 PLED +240 [86, 394]，IIIC 是 LPD +92 [59, 124]。IIIC 这一条在训练患者折外没有复现（[L24](#l24)）。
- **跨数据集。** TUEV 训练、IIIC 测试三类放电 +37 [17, 58]，反方向 +179 [−8, 366]。睡眠六个方向里三个大于零。
- **冻结的 CBraMod 与 LaBraM。** 四种合用在 TUEV +250 / +172，IIIC +106 / +112，HMC +14 / +30，Sleep-EDF +12 / +12，八项区间都大于零。频谱线性 R² 0.67–0.83，PAC 0.05–0.21。
- **没有成立的。** 固定两组特征搬到 TUSZ、TUAB 判为不可迁移。标签少时增益不更大。“耦合帮忙分辨短波形”的事先预测不成立，vEpiSet、TUSZ 发作类型、Dreem 都跨零。睡眠的 AAC 增量在 HMC、Sleep-EDF、CAP 上有，Dreem 为 +0 [−5, 5]。
- **与旧结果的关系。** 旧流程直接滤波，窗口边缘会造出假耦合，IIIC 测试四种合用由 30 变成 52。此前的 AAC 特征增量以本卡为准。

<a id="l4"></a>
#### L4. 耦合写进网络的两项筛查，2026-12-22

[规则](../experiments/audits/coupling-method-20261222/plan.md) · [结果](../experiments/audits/coupling-method-20261222/screens.md) · [六种写法](../experiments/audits/coupling-method-20261222/designs.md)

- **设置。** TUEV、IIIC 的验证加测试患者，十折患者不重叠读出，单位毫比特，对照为打乱时间对应的耦合。Torch 作业 27492777、27492786。没有训练新网络。
- **缺口。** 在训完的模型上补 PAC 与 AAC：IIIC 不注入 +32 [20, 44]，PAC 旋转 +32 [21, 43]。TUEV 旋转 +162 [15, 308]，旧的直接加 +258 [35, 482]。旧写法都没有补上。
- **写法。** 强度好于占比，PAC 上 TUEV +57 [3, 111]、IIIC +21 [14, 28]。加 AAC 好于只用 PAC，+48 [2, 94]、+25 [15, 36]。0.25 秒系数相对打乱版为 +2 [−23, 26]、+4 [−2, 10]。
- **结论。** 整窗、保留强度、PAC 加 AAC 进入训练，占比版去掉。

<a id="l5"></a>
#### L5. 把耦合补到分类分数上，训练前的检查，2026-12-29

[记录](../experiments/audits/coupling-method-20261222/head.md) · [数字](../experiments/audits/coupling-method-20261222/head-check.json)

- **设置。** 在已训好的模型的分类分数上加图谱的 72 列整窗耦合，验证加测试患者十折，患者不重叠。没有训练新网络，不进主表。
- **结果。** κ 从原模型到补真耦合、补打乱：TUEV 不注入 0.660、0.710、0.676，旋转 0.672、0.702、0.681。IIIC 不注入 0.528、0.541、0.533，旋转 0.503、0.532、0.512。真减打乱的区间，IIIC 两个和 TUEV 旋转大于零。
- **TUEV 验证集单独看不稳。** 58 人，重新拟合后都低于原分类头。
- **增强。** 五种训练增强里有三种会打散耦合，PAC 与干净值的相关只剩 0.36–0.68，所以耦合在增强之前的波形上测。

<a id="l6"></a>
#### L6. 主干换强了，耦合还有没有用，2026-12-29

[记录](../experiments/audits/coupling-method-20261222/trunk.md) · [数字](../experiments/audits/coupling-method-20261222/trunk-check.json)

- **设置。** 13 个训好的模型，强弱不一，含三轴、CBraMod 分词器接两轴编码器、CBraMod、LaBraM、TFM、BIOT、FFCL。在验证集病人上学怎么加 72 列耦合，到测试集病人上打分。没有训练新网络，不进主表。
- **结果。** 8 个真耦合高于打乱版且区间大于零，5 个分不开。最强的 CBraMod 分词器接两轴为 0.738、0.764、打乱 0.742，三轴为 0.667、0.696、打乱 0.676。
- **不一致。** 换成十折交叉拟合，最强的那个没有增量（0.735 对 0.742），要靠训练判断。
- **旧记录。** 只把两轴换成三轴，10 组里 9 组测试分更高，中位数 +0.04。两轴不旋转的 TUEV 模型重训四次，κ 在 0.616 到 0.699 之间。

<a id="l7"></a>
#### L7. 基础模型加耦合的配对训练，TUEV，2026-12-29

[规则](../experiments/audits/coupling-method-20261222/basic-trunk-plan.md) · [数字](../experiments/audits/coupling-method-20261222/basic-trunk-tuev.json) · 配置 `configs/couplet/wave-tuev-*.yaml` · 代码 `a010d6b1` · 145，RTX 6000 Ada，6、7 号卡 · 数据清单 `5fd1f6a4…`

- **设置。** 线性切块加两轴编码器，从头训练 20 轮。不加、真耦合、打乱三个版本，seed 0–2 配对。只看验证集，测试集没有打开。
- **结果。** 每次训练最高的验证 κ：

| 版本 | seed 0 | seed 1 | seed 2 | 平均 |
|---|---:|---:|---:|---:|
| 不加 | 0.512 | 0.474 | 0.478 | 0.488 |
| 真耦合 | 0.550 | 0.486 | 0.565 | **0.534** |
| 打乱 | 0.507 | 0.481 | 0.514 | 0.501 |

- **结论。** 按开跑前写的规则通过：平均比不加高 0.045，比打乱高 0.033，六次配对都更高。
- **注意。** 最高分多在第 1–3 轮，之后过拟合，验证 κ 从约 0.5 降到约 0.4。最后五轮平均为 0.397、0.397、0.418，balanced accuracy 为 0.455、0.458、0.470，都分不开。结果还依赖挑最高一轮，[下一步](../experiments/audits/coupling-method-20261222/stable-recipe-plan.md)先解决这个。

<a id="l8"></a>
#### L8. 同样的九次换到 IIIC，2026-12-30

[规则](../experiments/audits/coupling-method-20261222/basic-trunk-plan.md) · [数字](../experiments/audits/coupling-method-20261222/basic-trunk-iiic.json) · 配置 `configs/couplet/wave-iiic-*.yaml` · 代码 `0c1d6cd4` · Torch L40S，作业 28530583 · 数据清单 `3c9d3e14…`

| 最高验证 κ | seed 0 | seed 1 | seed 2 | 平均 |
|---|---:|---:|---:|---:|
| 不加 | 0.503 | 0.489 | 0.514 | 0.502 |
| 真耦合 | 0.524 | 0.486 | 0.532 | **0.514** |
| 打乱 | 0.509 | 0.491 | 0.510 | 0.503 |

- **结论。** 按规则通过，但幅度小：比不加高 0.012，比打乱高 0.011，两组比较都是三个 seed 里两个更高。balanced accuracy 为 0.586、0.597、0.587。
- **注意。** 和 [L7](#l7) 一样，优势只在前十轮，最后一轮为 0.469、0.466、0.469。测试集没有打开。

<a id="l9"></a>
#### L9. 新 seed、只看最后一轮的重比，2026-12-30

[规则](../experiments/audits/coupling-method-20261222/stable-recipe-plan.md) · 数字 [TUEV](../experiments/audits/coupling-method-20261222/stable-tuev.json)、[IIIC](../experiments/audits/coupling-method-20261222/stable-iiic.json) · 配置 `configs/couplet/recipe/*-e3-*.yaml` · 代码 `5c75d92a` · Torch L40S，作业 28548193–28548195

训练 3 轮（长度只用“不加”版挑出），seed 3–7，分数是最后一轮的验证 κ。要求真耦合平均高于另外两版，且五个 seed 至少四个更高。

| 库 | 不加 | 真耦合 | 打乱 | 真减不加（更高的 seed） | 真减打乱（更高的 seed） | 判断 |
|---|---:|---:|---:|---|---|---|
| TUEV | 0.499 | 0.489 | 0.486 | −0.010（1/5） | +0.003（1/5） | 没过 |
| IIIC | 0.494 | 0.501 | 0.495 | +0.007（4/5） | +0.007（5/5） | 过 |

- **结论。** 两个库没有都过，[L7](#l7) 在 TUEV 上的优势没有重复出来。IIIC 的增益很小但稳定。
- **TUEV 的细节。** 第 1 轮真耦合 0.531，打乱 0.532，不加 0.501：早期的提升打乱版也有，不能归到耦合。测试集没有打开。
- **之后的两项检查（[记录](../experiments/audits/coupling-method-20261222/branch-check.md)）。** 独立核对重算了 66 次训练，数字全部一致，TUEV 没过成立。把训好的模型关掉耦合再打分，κ 在 TUEV 降 0.017，IIIC 降 0.054，十个 seed 全部下降，两个库的平均降幅都大于打乱版。但 IIIC 关掉后只有 0.447，低于从没加过耦合的 0.494：主干把一部分事情让给了耦合。TUEV 验证集只有 58 位病人，分不清 0.01 左右的差别。

<a id="l10"></a>
#### L10. 主干和耦合各学各的，最后一轮，2026-12-30

[规则](../experiments/audits/coupling-method-20261222/separate-plan.md) · 数字 [TUEV](../experiments/audits/coupling-method-20261222/separate-tuev.json)、[IIIC](../experiments/audits/coupling-method-20261222/separate-iiic.json)、[原区间](../experiments/audits/coupling-method-20261222/separate-check.json) · 配置 `configs/couplet/separate/*.yaml` · 代码 `dac981eb` · Torch L40S，作业 28554380–28554382、28554391

主干只按自己的损失更新，耦合在主干分数之上学，梯度不回传。其余与 [L9](#l9) 相同，规则也相同，seed 8–12。训练完核对，同一个 seed 的三个版本主干权重逐位相同。

| 库 | 不加 | 真耦合 | 打乱 | 真减不加（更高的 seed），95% 区间 | 真减打乱（更高的 seed），95% 区间 | 判断 |
|---|---:|---:|---:|---|---|---|
| TUEV | 0.473 | 0.473 | 0.478 | −0.001（2/5），[−0.006, +0.006] | −0.005（2/5），[−0.013, +0.004] | 没过 |
| IIIC | 0.494 | **0.512** | 0.498 | +0.017（5/5），[+0.012, +0.022] | +0.014（5/5），[+0.010, +0.019] | 过 |

区间按 TUEV 的 58 人、IIIC 的 545 人配对重抽 2,000 次。IIIC 原来按 43 块重抽，恢复患者映射后点估计不变，见[新旧区间](../experiments/audits/coupling-evaluation-20261231/patients.md)。

- **结论。** 两个库没有都过，按规则停止改动。IIIC 的增益从 L9 的 0.007 升到 0.017，区间大于零。TUEV 上这种写法没有增益，区间只有 ±0.006，不是验证集太小看不清。
- **IIIC 涨在哪。** 召回：LPD 0.593 → 0.625，LRDA 0.456 → 0.480，Other 0.467 → 0.486，其余三类基本不变。balanced accuracy 0.583 → 0.598。这与图谱里偏侧周期放电用处最大一致（[L3](#l3)）。
- **TUEV 为什么没有。** 主干在 TUEV 训练集上几乎学满：训练损失 0.560，标签平滑下的最低值是 0.421，验证损失 0.767。耦合在剩下的误差上学，能学的很少，只改变 0.6% 的预测；IIIC 训练损失 1.017，改变 5.9%。[L5](#l5)、[L6](#l6) 里 TUEV 有增益，是在主干没见过的病人上学怎么加的。这个解释与数据一致，没有另做实验验证。
- **范围。** 只看验证集，测试集没有打开。

<a id="l11"></a>
#### L11. 把快波强弱拆成跟慢波走的和不跟的，训练前的检查，TUEV，2026-12-30

[规则](../experiments/audits/tokenizer-split-20261230/check-plan.md) · [数字](../experiments/audits/tokenizer-split-20261230/check-tuev.json) · 代码 `scripts/experiments/cfc_split_check.py`，`17f2ba88` · 145，RTX 6000 Ada，6、7 号卡

- **问题。** 整窗的耦合系数有用，[L4](#l4) 已经知道。逐刻拆开能不能再多带一点信息。
- **设置。** 训练加验证患者 290 人、83,932 个窗口，每个窗口用原始标注对回患者，标签逐个一致。十折按患者分开，线性读出，没有训练网络，测试集没有读。拆错用同一窗口切段换顺序的慢波，做五次取平均，列数和两部分之和都与拆对相同。
- **检查本身。** 合成信号里，拆对认出已知耦合的 AUROC 为 0.99，五种拆错为 0.50–0.53。

| 比较（毫比特，95% 区间按患者聚类） | 增益 |
|---|---:|
| 第一关：单频带特征之上，拆对减拆错 | **+46 [10, 82]** |
| 第二关：再加整窗耦合 72 列之上，拆对减拆错 | **+21 [2, 40]** |
| 第二关：拆对减不加 | +18 [−12, 47] |
| 参照：整窗耦合，真减打乱 | +72 [4, 140] |

- **结论。** 两关都过。第二关上六类的估计值都为正，κ 从 0.660（只有整窗耦合）到 0.681，拆错为 0.670–0.672。
- **下一步。** 按用户的话直接训练，结果见 [L12](#l12)。IIIC 以后再做。

<a id="l12"></a>
#### L12. 拆分分词器的训练，TUEV，2026-12-30

[规则](../experiments/audits/tokenizer-split-20261230/training-plan.md) · [数字](../experiments/audits/tokenizer-split-20261230/training-tuev.json) · 配置 `configs/couplet/split/` · 代码 `17f2ba88` · seed 0–1 在 145，2–4 在 Torch L40S，作业 28617799

两轴编码器，训练设置同主模型，只换分词器，128 万参数。验证 κ，20 轮里最好的一轮，测试集没有读。

| seed | 拆对 | 拆错 | 不拆 |
|---|---:|---:|---:|
| 0 | 0.626 | 0.598 | 0.606 |
| 1 | 0.608 | 0.611 | 0.637 |
| 2 | 0.655 | 0.594 | 0.633 |
| 3 | 0.619 | 0.591 | |
| 4 | 0.639 | 0.533 | |
| 平均 | **0.629** | 0.585 | 0.625 |

- **两条规则都过。** 拆对减拆错 +0.044，5 个 seed 里 4 个为正，58 位患者重抽样 95% 区间 [0.011, 0.087]。平均 0.629，高于旋转模型的 0.611。
- **拆对和不拆分不开。** 同三个 seed 为 +0.004，区间 [−0.075, 0.067]。眼下能说的是“拆错会变差”，不能说“拆开比不拆好”。
- **过拟合。** 拆对五次的最好一轮都在前 3 轮，最后一轮平均降到 0.472（拆错 0.428，不拆 0.463）。
- **验证集分辨不了少见的类。** GPED 只有 2 位患者，PLED 4 位，EYEM 5 位，SPSW 7 位。

<a id="l13"></a>
#### L13. 拆分分词器的测试分，TUEV，2026-12-30

[规则](../experiments/audits/tokenizer-split-20261230/test-plan.md) · [数字](../experiments/audits/tokenizer-split-20261230/test-tuev.json) · 脚本 `scripts/experiments/split_test.py`，打开测试集前提交于 `dcacf521`

[L12](#l12) 的 13 个模型，用验证集选出的那一轮各打一次分。80 位患者，29,421 个窗口。每个模型先重现自己的验证 κ。测试 κ：

| seed | 拆对 | 拆错 | 不拆 |
|---|---:|---:|---:|
| 0 | 0.740 | 0.738 | 0.701 |
| 1 | 0.713 | 0.670 | 0.707 |
| 2 | 0.732 | 0.741 | 0.732 |
| 3 | 0.679 | 0.710 |  |
| 4 | 0.711 | 0.702 |  |
| 平均 | **0.715** | 0.712 | 0.713 |

- **高于 REVE。** 验证集最高的 seed 2 为 0.732，REVE 同样选法为 0.719；五次平均 0.715，REVE 三次平均 0.685。旋转模型五次平均 0.693。单次最高的是拆错 seed 2 的 0.741 和拆对 seed 0 的 0.740，此前的最高记录是 CBraMod 分词器接两轴编码器的 0.738；这些都不是按验证集选出的，不当成绩用。
- **拆对不高于拆错，没过。** 平均 +0.003，5 个 seed 里 3 个为正，95% 区间 [−0.017, 0.022]。验证集上的 +0.044 没有在测试集上重现。
- **拆对和不拆分不开，没过。** 同三个 seed +0.015，区间 [−0.014, 0.040]。
- **结论。** 三个版本的平均分都高于 REVE 的平均分，彼此分不开，所以没有证据说提高来自拆分。按验证集只选一个 seed 时，拆对 0.732 高于 REVE 的 0.719，拆错 0.670、不拆 0.707 低于它。它们共有的是五个频带的波形加强弱曲线和两轴编码器，各占多少没有单独检验。
- **下一步。** 按规则，“拆开”不当卖点，先改设计，不往别的数据集上花算力。TUEV 测试集不再用来挑版本。

<a id="l14"></a>
#### L14. 换数据集认放电，耦合的作用，2026-12-31

[规则](../experiments/audits/cross-dataset-20261231/plan.md) · 数字：[规则内的三个 seed](../experiments/audits/cross-dataset-20261231/results.json)、[另两个 seed](../experiments/audits/cross-dataset-20261231/repeat-seeds-6-7.json)、[最后一轮，五个 seed](../experiments/audits/cross-dataset-20261231/last-epoch-five-seeds.json)、[按病人检查](../experiments/audits/cross-dataset-20261231/patients.json) · 脚本 `scripts/experiments/cross_dataset.py` · 145，GPU 6、7

在一个库上训练，直接到另一个库上分三类：其他、偏侧周期放电、全面周期放电。模型来自 [L9](#l9) 的训练，没有训练新网络，跨库时不在目标库上拟合、校准或选轮。有一处例外：L9 的训练长度（3 轮）当初是用两个库“不加”版的验证集一起挑的，所以不能算完全独立的外部测试。目标是对方的训练加验证集，测试集没有读。

| 训练 → 目标 | 权重 | seed | 不加 | 打乱 | 真耦合 | 真减不加 | 真减打乱 |
|---|---|---|---:|---:|---:|---|---|
| IIIC → TUEV | 验证最好一轮，按规则 | 3–5 | 0.556 | 0.543 | **0.718** | +0.163 [0.028, 0.331] | +0.175 [0.021, 0.365] |
| | 同上，复核 | 6–7 | 0.623 | 0.605 | **0.689** | +0.065 [−0.006, 0.132] | +0.084 [−0.001, 0.174] |
| | 最后一轮（[L9](#l9) 的正式口径） | 3–7 | 0.579 | 0.567 | **0.714** | +0.135 [0.013, 0.285] | +0.147 [0.009, 0.317] |
| TUEV → IIIC | 验证最好一轮，按规则 | 3–5 | 0.409 | 0.381 | **0.461** | +0.052 [0.033, 0.077] | +0.080 [0.061, 0.103] |
| | 同上，复核 | 6–7 | 0.354 | 0.354 | **0.383** | +0.029 [−0.001, 0.061] | +0.030 [0.007, 0.057] |
| | 最后一轮 | 3–7 | 0.400 | 0.395 | **0.430** | +0.029 [0.011, 0.051] | +0.034 [0.016, 0.056] |

- **IIIC → TUEV 涨得多。** 两种选轮、五个 seed 全部更高，平均约 +0.13。
- **TUEV → IIIC 涨得少。** 五个 seed 也全部更高，但平均只有 +0.03 到 +0.04。规则内的三个 seed 刚过 0.05，补齐后没有守住，按没有达到 0.05 写。
- **IIIC 换成真实患者后（12-31 还原，859 位）。** 上表 TUEV → IIIC 的区间按 368 行块算，偏窄。按患者重算，规则内三个 seed 仍过：真减不加 [0.023, 0.089]，真减打乱 [0.051, 0.114]。五个 seed 最后一轮真减不加变为 [−0.003, 0.065]，跨零；真减打乱 [0.004, 0.069]。在每一类内让患者同权、保持原来的类别比例后，只剩约 +0.02。协调者和独立审计各算一遍，一致。
- **大涨幅集中在少数病人。** TUEV 的全面放电有六成窗口来自 3 位患者。在每一类内让患者同权后，IIIC → TUEV 真减不加，规则内三个 seed 为 +0.089，五个 seed 合计只有 +0.054（最后一轮 +0.048），另两个 seed 接近零。真减打乱五个 seed 为 +0.081（最后一轮 +0.080）。同权后再去掉影响最大的一位为 +0.047，去掉五位为 +0.019（[数字](../experiments/audits/cross-dataset-20261231/equal-patients-five-seeds.json)，独立审计与协调者各算一遍，一致）。所以按患者看，真耦合稳定好过打乱，比不加只多约 0.05。偏侧放电共 29 位患者，召回变化超过 2 个百分点的，前三个 seed 是 20 位更高、2 位更低，五个 seed 合计 17 位更高、2 位更低，这部分较稳。只看 TUEV 的 58 位验证患者时几乎不涨（+0.012），其中全面放电只有 2 位。
- **IIIC 有些导联像是被同组均值替代过。** 42,751 窗里约 24% 有一条导联几乎等于同组另外几条的均值，或整组为零；TUEV 两种都没有（[数据说明](2-method-data.md)）。去掉这些窗和其他导联关系对不上的窗，剩 29,565 窗，TUEV → IIIC 规则内三个 seed 真减不加从 +0.052 降到 +0.045，真减打乱从 +0.080 降到 +0.076。这是看过结果后的检查，模型没有重训。
- **不是类别阈值。** AUROC 从 0.887 到 0.933、从 0.776 到 0.821（前三个 seed）。各版本都用目标标签挑最好的类别偏置后，涨幅仍为 +0.175 和 +0.047。
- **耦合写进 token 没有这个好处。** [L12](#l12) 的 13 个模型从 TUEV 到 IIIC：同三个 seed 的拆对和不拆为 0.403 和 0.404。[数字](../experiments/audits/cross-dataset-20261231/split-tokens-tuev-to-iiic.json)，探索性结果。拆错的 0.395（拆对五次 0.421）不能当打乱对照：这里读的是半精度缓存，拆错版据波形选重排顺序的算式在半精度下恒为同一个值，42,751 窗全用了同一种顺序。TUEV 的训练和打分用原精度数据，不受影响；上表的真、打乱、不加用另一套散列，也不受影响。
- **涨在哪一类，两个方向不同。** IIIC → TUEV 涨在两种放电的召回。TUEV → IIIC 主要是把“其他”认得更准，偏侧放电的召回没有涨（最后一轮，IIIC 验证集：其他 +10.0 个百分点，偏侧 −6.1）。
- **还不能解释为“网络依赖本库线索”。** 同样的 TUEV 验证窗、三类、最后一轮，不加耦合的模型从库内 0.503 到跨库 0.494，几乎没掉。IIIC 上从 0.671 掉到 0.397，涨幅却更小。

<a id="l15"></a>
#### L15. 耦合评测能预测模型涨分吗，2026-12-31

[方案](../experiments/audits/coupling-evaluation-20261231/plan.md) · [报告](../experiments/audits/coupling-evaluation-20261231/report.md) · [逐类数据和图](../experiments/audits/coupling-evaluation-20261231/analysis-report.md) · [汇总](../experiments/audits/coupling-evaluation-20261231/results.json) · [复算](../experiments/audits/coupling-evaluation-20261231/README.md) · Torch CPU，28654493

**还不能普遍预测。** 只看验证集。评测在 516 列单频带特征上加整窗 PAC、AAC，算真耦合比打乱减少的对数损失，按类等权。模型用 [L10](#l10) 的[分开训练配置](../configs/couplet/separate/)，seed 8–12，均取第 3 轮 `terminal.pt`。按六类比较评测分与召回增幅的 Spearman ρ，主对照为真减打乱。

| 验证集 | 评测毫比特 | κ 真减打乱 | κ 真减不加 | 六类 ρ |
|---|---:|---:|---:|---:|
| IIIC | +61 [+42, +80] | +0.0140 [+0.0095, +0.0183] | +0.0171 [+0.0121, +0.0219] | +0.60 [−0.03, +0.94] |
| TUEV | −12 [−656, +633] | −0.0051 [−0.0132, +0.0040] | −0.0007 [−0.0060, +0.0058] | −0.14 [−0.83, +0.60] |

- **[IIIC 患者修订](../experiments/audits/coupling-evaluation-20261231/patients.md)**　固定原预测，六类 ρ 从 43 块的 +0.60 [+0.09, +0.94] 改为 545 人的 +0.60 [−0.03, +0.94]，区间跨零。15 个类对仍为 +0.74 [+0.33, +0.84]，类对共享样本。
- 两个库的高低顺序对得上，两库都不到 +0.05 κ。95% 区间按 TUEV 的 58 名患者、IIIC 的 545 名患者计算。TUSZ、ISRUC 分别为 +12 [−10, +33]、+7 [−3, +16] 毫比特，当时缺配对模型。
- IIIC 的 LPD 评测最高，相对不加多认对 3.21 个百分点。去掉 LPD，ρ 仅 +0.30 [−0.60, +0.90]。TUEV 的 GPED 只有 2 人、PLED 只有 4 人，排序分不清。两库都须通过的标准没过。
- TUEV 剔除跨患者编号重复的 127 行后，ρ 从 −0.143 变为 +0.371。换第二份打乱为 +0.086，十种校准分组为 −0.771 到 +0.029。类别排序对重复行和校准都不稳定。
- 在 TUEV 验证患者间交叉拟合读出，真、打乱、只用主干的损失分别为 4.28、3.44、3.36 比特，真减打乱 −0.0082 κ。IIIC 换成患者不重叠的两半（273 和 272 人）后，真减打乱 +0.0273 [+0.0125, +0.0426] κ，真减不加 +0.0261 [+0.0088, +0.0440]，引用以此为准。另换九种分法，真减打乱在 +0.020 到 +0.031 之间。当初按块对半分为 +0.041 [+0.024, +0.060]，有 267 位患者横跨两半，偏高，只留作记录。
- **[L6 跨模型事后核对](../experiments/audits/coupling-evaluation-20261231/l6-patients.md)未过。** 11 个模型的条件分与真减打乱、真减不加的 κ 增益分别为 ρ +0.636 [−0.100, +0.745] 和 +0.409 [−0.100, +0.518]。TUEV 的 GPED 只有 2 人，条件分区间很宽，验证标签也用于 L6 拟合。IIIC 两个模型的条件分从旧块版的负值变为正值，全零窗连组造成的分折失衡影响很大。
- **[新底子的四库预言](../experiments/audits/coupling-evaluation-20261231/four-cohort.md)未排对。** 按[训练患者折外评测分](../experiments/audits/coupling-evaluation-20261231/prediction-3.md)预言 TUEV > IIIC > ISRUC > TUSZ。新底子不拆版 seed 0–2 各取原验证最高点，验证患者分两半交叉拟合读出。真比打乱少损失 +228.2、+10.8、−35.9、−9.0 毫比特，末两库颠倒。两种对照均对 5/6，不含 TUEV 均对 2/3。另九次分半真减打乱只对 1–3 对。四库原指标都没有相对打乱和不加同时提高 0.05。
- **[IIIC 严格折外排序](../experiments/audits/coupling-evaluation-20261231/iiic-training.md)**　862 位训练患者中，只有患者层通过，ρ +0.070 [+0.002, +0.136]。类别与类对分别为 −0.314、−0.093，真减打乱 Δκ 仅 +0.0015。按相同的严格折外分数比较真耦合比打乱减少的损失，TUEV −52.7、IIIC +9.5 毫比特，也与预言相反。
- [换库对照](../experiments/audits/coupling-evaluation-20261231/cross.md)为事后分析。按 [L9](#l9) 末轮，同样三类、同一批目标验证窗，从库内到换库，TUEV 的 ρ 从 +0.50 到 +1.00，IIIC 从 +0.50 到 −0.50。换库没有一致提高预测力。

<a id="l16"></a>
#### L16. 冻结的预训练编码器加耦合，四个库，2026-12-31

[方案](../experiments/audits/couplet-frozen-20261231/plan.md) · [报告](../experiments/audits/couplet-frozen-20261231/report.md) · [汇总](../experiments/audits/couplet-frozen-20261231/results.json) · 第二轮[规则](../experiments/audits/couplet-frozen-20261231/plan-2.md)、[报告](../experiments/audits/couplet-frozen-20261231/report-2.md)、[汇总](../experiments/audits/couplet-frozen-20261231/results-2.json) · Torch CPU，28668015、28672001

**按规则没过，而且单频带统计量涨得和耦合一样多。** CBraMod、LaBraM 冻结，按患者五折折外打分，三个种子，不读测试集。八格对了七格，必须对的 IIIC · LaBraM 没到 0.05。

| 格 | 真减不加 | 真减打乱 | 单频带 M 减不加 | Minv 之上真减打乱 |
|---|---:|---:|---:|---:|
| TUEV · CBraMod | +0.142 [0.053, 0.234] | +0.106 [0.045, 0.175] | +0.151 | +0.033 [0.014, 0.051] |
| TUEV · LaBraM | +0.137 [0.071, 0.201] | +0.107 [0.056, 0.156] | +0.136 | +0.038 [0.017, 0.061] |
| IIIC · CBraMod | +0.060 [0.035, 0.086] | +0.054 [0.031, 0.078] | +0.062 | +0.023 [0.013, 0.033] |
| IIIC · LaBraM | +0.046 [0.028, 0.064] | +0.042 [0.027, 0.058] | +0.043 | +0.021 [0.014, 0.029] |
| HMC · CBraMod | +0.003 | +0.003 | +0.007 | +0.002 [−0.001, 0.005] |
| HMC · LaBraM | +0.009 | +0.009 | +0.014 | +0.004 [0.002, 0.007] |
| Sleep-EDF · CBraMod | +0.025 | +0.022 | +0.054 | +0.011 [0.007, 0.015] |
| Sleep-EDF · LaBraM | +0.026 | +0.022 | +0.057 | +0.014 [0.010, 0.019] |

- M 是每个频带包络的均值、标准差、变异系数和三阶矩，120 列；Minv 只留后两个，不受幅度影响，60 列。两组都不含跨频关系，用同样的线性层加到分类分数上。
- 耦合的涨幅按评测分排：放电两库高，睡眠两库低，单频带之上的那一份也是同样的顺序。单频带自己不按这个顺序，它在 Sleep-EDF 上和 IIIC 涨得差不多。
- Minv 之上，耦合再多 0.02 到 0.04（放电两库），八格里七格的真减打乱区间大于零，没有一格到 0.05。编码器缺的包含跨频关系，但占小部分。
- TUEV 涨在全面放电（召回 0.45–0.51 到 0.82–0.83），加 Minv 也同样。IIIC 上耦合比单频带多出来的在偏侧周期放电：Minv 0.43–0.45，Minv 加打乱 0.45–0.47，Minv 加真 0.50–0.53。
- 类内患者同权后，真减不加和真减打乱都过 0.05 的只有 TUEV · LaBraM。
- **[第二轮](../experiments/audits/couplet-frozen-20261231/report-2.md)，整套 M 之上再加耦合**（看过第一轮后加，规则先提交）。八格里七格仍有增量，HMC · CBraMod 没有证据，没有一格到 0.05。M 加真减 M 加打乱：TUEV +0.026 [0.005, 0.048]、+0.037 [0.016, 0.058]，IIIC +0.024 [0.014, 0.035]、+0.025 [0.018, 0.033]，睡眠四格不到 0.01。患者同权后 TUEV · CBraMod 只剩 +0.004。
- **增量落在哪一类：** IIIC 的偏侧周期放电召回，真比打乱高 0.06 到 0.07，两个编码器、Minv 和 M 之上，区间都大于零。TUEV 的两种周期放电区间都含零，患者只有 29 和 31 人。
- **对 [L14](#l14) 的影响：** 换库的涨幅没有和单频带比过，不写成跨频关系的贡献。[单频带对照](../experiments/audits/couplet-singleband-20261231/plan.md)后来在新底子上做了：TUEV → IIIC，单频带 +0.030、耦合 +0.034；IIIC → TUEV，两边都不涨（[L18](#l18)）。

<a id="l17"></a>
#### L17. 底子固定第 3 轮并平均权重，2026-12-31

[方案](../experiments/audits/couplet-trunk-20261231/plan.md) · [总报告](../experiments/audits/couplet-trunk-20261231/report.md) · TUEV [报告](../experiments/audits/couplet-trunk-20261231/report-tuev.md)、[汇总](../experiments/audits/couplet-trunk-20261231/results-tuev.json) · IIIC [报告](../experiments/audits/couplet-trunk-20261231/report-iiic.md)、[汇总](../experiments/audits/couplet-trunk-20261231/results-iiic.json) · Torch，28663774、28663776、28664741

**两个库都没过，继续按验证集挑轮次。** 不加耦合，三个种子。第 3 轮的平均权重和同一次训练第 3 轮的原权重比，不靠验证集挑轮次。

| 患者 | 原权重 κ | 平均权重 κ | 差 | 95% 区间 |
|---|---:|---:|---:|---|
| TUEV 训练患者四折折外，232 人 | 0.761 | 0.779 | +0.019 | [+0.007, +0.033] |
| TUEV 验证，58 人 | 0.577 | 0.603 | +0.026 | [−0.008, +0.081] |
| IIIC 训练患者四折折外，862 人 | 0.467 | 0.474 | +0.007 | [−0.006, +0.020] |
| IIIC 验证，545 人 | 0.518 | 0.520 | +0.002 | [−0.013, +0.017] |

- TUEV 折外三个种子都涨、区间大于零，没到 0.05。折外平衡准确率不变，涨在背景，眼动、偏侧放电和伪迹的召回略降。
- IIIC 折外三个种子也都涨，但区间跨零。LRDA 召回升 13.5 个百分点，GRDA 降 8.8，两类此消彼长。
- TUEV 底子越训越差：验证 κ 从前 3 轮的 0.600 降到最后 5 轮的 0.466，[−0.233, −0.049]。掉分集中在背景被错分成伪迹，以及偏侧放电的召回（70% 到 46%，只有 4 人）。
- **和“按验证集挑最好一轮”比，平均权重更高。** 同样的四折、同样的种子（[heldout](../experiments/audits/couplet-heldout-20261231/plan.md)），折外 κ 0.779 对 0.757，差 +0.022 [+0.005, +0.040]，三个种子都正。不平均、只固定第 3 轮则持平（+0.003）。
- **IIIC 反过来，平均权重更低。** 折外 0.474 对 0.506，差 −0.031 [−0.052, −0.013]，三个种子都负。IIIC 挑中的轮次在第 5–17 轮，第 3 轮还没训够。规则要求两库都不低 0.01 以上才换做法，所以不换。

<a id="l18"></a>
#### L18. 耦合在底子没见过的患者上学，2026-12-31

折外学耦合：[方案](../experiments/audits/couplet-heldout-20261231/plan.md)、[总报告](../experiments/audits/couplet-heldout-20261231/report.md)、[TUEV](../experiments/audits/couplet-heldout-20261231/report-tuev.md)、[IIIC](../experiments/audits/couplet-heldout-20261231/report-iiic.md)、[汇总](../experiments/audits/couplet-heldout-20261231/results.json) · 单频带对照：[方案](../experiments/audits/couplet-singleband-20261231/plan.md)、报告 [TUEV](../experiments/audits/couplet-singleband-20261231/report-tuev.md)、[IIIC](../experiments/audits/couplet-singleband-20261231/report-iiic.md)，汇总 [TUEV](../experiments/audits/couplet-singleband-20261231/results-tuev.json)、[IIIC](../experiments/audits/couplet-singleband-20261231/results-iiic.json) · 左右对应：[方案](../experiments/audits/coupling-leftright-20261231/plan.md)、[报告](../experiments/audits/coupling-leftright-20261231/report.md)、汇总 [TUEV](../experiments/audits/coupling-leftright-20261231/results-tuev.json)、[IIIC](../experiments/audits/coupling-leftright-20261231/results-iiic.json) · 评测分排序：[方案](../experiments/audits/coupling-evaluation-20261231/plan-2.md)、报告 [TUEV](../experiments/audits/coupling-evaluation-20261231/tuev-training.md)、[IIIC](../experiments/audits/coupling-evaluation-20261231/iiic-training.md) · 145，GPU 6、7，Torch

**六个场景都没过。两个库的库内没有增益，换库两个方向略涨，都没到 0.05。** 训练患者分四折（TUEV 232 人，IIIC 862 人），底子只见过另外三折，耦合的线性层在留出折的分数上学，再接回全量底子。三个种子。

| 场景 | 不加 | 真耦合 | 打乱 | 真减不加 | 真减打乱 |
|---|---:|---:|---:|---|---|
| TUEV 验证，58 人 | 0.625 | 0.620 | 0.626 | −0.005 [−0.038, +0.023] | −0.005 [−0.038, +0.023] |
| TUEV 训练患者折外，232 人 | 0.757 | 0.747 | 0.759 | −0.010 [−0.025, +0.004] | −0.012 [−0.026, +0.002] |
| IIIC 验证，545 人 | 0.566 | 0.570 | 0.566 | +0.004 [+0.000, +0.009] | +0.004 [+0.000, +0.009] |
| IIIC 训练患者折外，862 人 | 0.506 | 0.507 | 0.506 | +0.002 [−0.004, +0.007] | +0.001 [−0.004, +0.007] |
| TUEV → IIIC，三类，859 人 | 0.404 | 0.437 | 0.404 | +0.034 [+0.008, +0.059] | +0.033 [+0.008, +0.058] |
| IIIC → TUEV，三类，254 人 | 0.794 | 0.806 | 0.790 | +0.011 [−0.006, +0.026] | +0.016 [−0.008, +0.038] |

- **换库两个方向，三个种子都为正。** 类内患者同权的真减不加为 +0.023 和 +0.016。同样的层改在底子见过的训练窗上学，两个方向是 +0.002 和 −0.003，涨幅来自在没见过的患者上学。和主干一起训练的整段耦合（[L20](#l20)）比，换库高 0.012 和 0.031，区间都跨零。
- **TUEV → IIIC 的涨幅，不受幅度影响的单频带占不了。** 换库减不加：不受幅度影响的 Minv +0.002，带幅度的 M +0.030（几乎全在一个种子上），真耦合 +0.034。耦合叠在 Minv 上再多 +0.035 [+0.012, +0.058]，叠在 M 上再多 +0.028 [−0.001, +0.057]。后一个区间跨零，按规则记“没有证据”。M 加真减不加为 +0.059 [+0.016, +0.104]，是事后数字，不在规则里。涨在其他和全面放电的召回，偏侧放电从 0.671 降到 0.600。
- **IIIC 作来源，单频带和耦合都分不出涨幅。** 换到 TUEV，M +0.006、Minv +0.009、真耦合 +0.011，区间都跨零；M 加真也只有 +0.012。IIIC 库内验证 M +0.002、Minv +0.001、真耦合 +0.004。按规则，两个方向都不能写“换库的涨幅来自耦合”。
- **左右对应的导联摘要只比现版好一点，没过。** TUEV → IIIC 0.452，减不加 +0.049 [+0.021, +0.077]，减打乱 +0.041 [+0.015, +0.067]。IIIC → TUEV 0.811，减不加 +0.017 [−0.018, +0.045]，减打乱 +0.058 [−0.001, +0.108]。规则要求两个方向、两种对照都到 0.05。去掉疑似替代的导联后结论不变。保留现版。
- **评测分排不出下游增益。** TUEV 232 人上，六类 ρ +0.14 [−0.83, +0.77]，15 个类对 +0.23 [−0.32, +0.60]，患者 +0.10 [−0.04, +0.23]。IIIC 见 [L15](#l15)。

<a id="l19"></a>
#### L19. 新底子在 IIIC、ISRUC、TUSZ 上，验证，2026-12-31

[方案](../experiments/audits/couplet-base-20261231/plan.md) · 配置 `configs/couplet/base/` · Torch，28653418 · 测试集未开

**IIIC、ISRUC 可以用这个底子；TUSZ 比旋转低 0.002，三个种子相差 0.08，分不出高低。** 五频带、0.25 秒一段、两轴编码器，不加耦合。和原来两轴模型的验证均值比。

| 库 | 指标 | 新底子，种子 0 / 1 / 2 | 均值 | 旋转 | 不旋转 | 按规则 |
|---|---|---|---:|---:|---:|---|
| IIIC | κ | 0.570 / 0.569 / 0.558 | 0.566 | 0.539 | 0.563 | 可以用 |
| ISRUC | κ | 0.759 / 0.769 / 0.765 | 0.764 | 0.749 | 0.749 | 可以用 |
| TUSZ | PR-AUC | 0.375 / 0.295 / 0.356 | 0.342 | 0.344 | 0.370 | 略低于旋转 |

- TUSZ 种子 1 在第一轮末早停，另两个种子到第三轮才到最高。规则是低于旋转就先查分词器缺什么再加耦合；TUSZ 的耦合评测分在四个库里最低（[预言](../experiments/audits/coupling-evaluation-20261231/prediction-3.md)），先不在它上面加耦合。

<a id="l20"></a>
#### L20. 整段耦合接到新底子上，换库和同库，2026-12-31

[规则](../experiments/audits/couplet-window-20261231/plan.md) · [报告](../experiments/audits/couplet-window-20261231/report.md) · [汇总](../experiments/audits/couplet-window-20261231/results.json) · [第二套判定](../experiments/audits/couplet-window-20261231/second-implementation.json) · 训练：145 和 Torch 28656706，打分：145，GPU 6、7

**未达预设标准。新底子不加耦合，换库就已经很强，加上耦合不再涨。** 三个种子，三类 κ，测试集未开。两套判定程序逐项一致。

| 训练 → 目标 | 不加 | 真耦合 | 打乱 | 真减不加 | 真减打乱 |
|---|---:|---:|---:|---|---|
| IIIC → TUEV，254 人，主要的一关 | 0.794 | 0.775 | 0.780 | −0.020 [−0.058, +0.012] | −0.005 [−0.025, +0.017] |
| TUEV → IIIC，859 人，只报告 | 0.404 | 0.426 | 0.363 | +0.022 [+0.001, +0.042] | +0.063 [+0.023, +0.097] |

- **主要的一关**三个种子有升有降（−0.046、+0.029、−0.042），区间不包含 0.05。类内患者同权后真减不加 +0.000，真减打乱 +0.015。
- **同库也没有涨**：TUEV 0.621 对不加 0.626，IIIC 0.558 对 0.566，都在容许的 0.01 以内。
- **和 [L14](#l14) 的差别在底子。** 旧模型 IIIC → TUEV 不加 0.556，加真耦合 0.718；新底子不加就是 0.794。分开算后，主要来自按频带切的分词器，见 [L21](#l21)。
- 触发 [D-097](4-decisions.md#d097) 的重开条件，这种接法停用。

<a id="l21"></a>
#### L21. 换库强弱，分词器和训练长度各差多少，2026-12-31

[规则](../experiments/audits/couplet-transfer-20261231/plan.md) · [模型清单](../experiments/audits/couplet-transfer-20261231/inventory.md) · [报告](../experiments/audits/couplet-transfer-20261231/report.md) · [汇总](../experiments/audits/couplet-transfer-20261231/results.json) · 145，GPU 7

**IIIC → TUEV，按频带切的分词器比线性切块高 0.155，训练加长没有帮助。反方向不成立。** 现成的两轴模型，不加耦合，种子 0–2 逐个配对，三类 κ，训练设置相同。测试集未开。

| 模型 | IIIC → TUEV | TUEV → IIIC |
|---|---:|---:|
| 线性切块，3 轮 | 0.663 | 0.365 |
| 线性切块，20 轮 | 0.639 | 0.421 |
| 新底子，五频带，20 轮 | **0.794** | 0.404 |
| 旧模型，旋转，20 轮 | 0.777（一个种子） | 0.396 |
| 旧模型，不旋转，20 轮 | 0.823（一个种子） | 0.529（两个种子） |

| 比较 | IIIC → TUEV | TUEV → IIIC |
|---|---|---|
| 分词器：五频带减线性，都是 20 轮 | **+0.155 [+0.018, +0.316]**，过 | −0.018 [−0.106, +0.084]，没过 |
| 训练长度：线性 20 轮减 3 轮 | −0.024 [−0.134, +0.076]，没过 | +0.056 [+0.030, +0.079]，过 |

- 涨在两种放电的召回：全面从 0.482 到 0.758，偏侧从 0.663 到 0.750。类内患者同权后 +0.073。
- **旧的多频带模型换库也强**，不旋转的单个种子还更高。功劳是按频带切，不是新分词器独有；旧模型种子不齐，只列分数。TUEV → IIIC 上，不旋转的两个种子都是最高。
- **[L14](#l14) 的旧模型偏低，有一部分是种子。** 同样的线性切块 3 轮，种子 3–5 是 0.556，种子 0–2 是 0.663。

<a id="l22"></a>
#### L22. 新底子在用跨频带的时间对应，2026-12-31

[规则](../experiments/audits/couplet-alignment-20261231/plan.md) · [报告](../experiments/audits/couplet-alignment-20261231/report.md) · [汇总](../experiments/audits/couplet-alignment-20261231/summary.json) · [读出](../experiments/audits/couplet-alignment-20261231/readout.json) · 145，GPU 6

**在用，四个场景全过。** 不重训，只在推理时把五个频带在时间上互相错开。对照是五个频带一起平移同样的量，每个频带自己的内容和平移分布都相同，只差频带之间谁和谁同时发生。不加耦合的新底子，三个种子，κ。

| 场景 | 原样 | 一起平移 | 错开 | 一起减错开 |
|---|---:|---:|---:|---|
| TUEV 训练患者折外，232 人 | 0.757 | 0.745 | 0.660 | **+0.086 [+0.031, +0.138]** |
| IIIC 验证，545 人 | 0.566 | 0.560 | 0.479 | **+0.081 [+0.055, +0.107]** |
| TUEV → IIIC，三类，859 人 | 0.404 | 0.403 | 0.316 | **+0.087 [+0.032, +0.138]** |
| IIIC → TUEV，三类，254 人 | 0.794 | 0.786 | 0.602 | **+0.184 [+0.066, +0.314]** |

- 三个种子在四个场景都为正；类内患者同权后为 +0.073 到 +0.167。
- **掉的几乎全是周期放电。** IIIC 的全面放电召回从 0.786 到 0.441，偏侧从 0.752 到 0.541；TUEV 的全面从 0.784 到 0.525，偏侧从 0.787 到 0.620。节律性慢波、发作、伪迹基本不动。和图谱里耦合集中在周期放电上（[L3](#l3)）一致。
- 只错开慢频带和快频带，掉分约为三分之一。
- **冻结表征的线性读出。** 去掉单频带能解释的部分后，新底子读得出 AAC（R² 0.14），PAC 只有 0.05；CBraMod、LaBraM 两样都读不出。随机初始化的新底子 AAC 也有 0.16，所以这份可读性来自按频带切的分词方式。
- **只测了我们自己的模型，不能写成它的特点。** 线性切块和旋转模型的同样测试中途停下，没有收完（[规则](../experiments/audits/couplet-alignment-20261231/plan-control.md)），别的模型错开后可能一样掉。
- 这一步说明输出依赖频带间的同时发生，包括放电这类宽带瞬态。这种依赖有没有用，由第二步的训练回答：IIIC 上没有用，从头训练时就错开，κ 只差 0.005（[L27](#l27)）。

<a id="l23"></a>
#### L23. 按评测写的耦合 token，接普通 Transformer，2026-12-31

[规则](../experiments/audits/coupling-token-20261231/plan.md) · [报告](../experiments/audits/coupling-token-20261231/report.md) · [汇总](../experiments/audits/coupling-token-20261231/summary.json) · 145，GPU 4、6 · 只用训练集和验证集

**分词器有用，涨幅主要来自单频带起伏，耦合自己的贡献没有到 0.05。** 4 层、宽 64 的普通 Transformer，一个 token 是一个导联的一秒，四折按患者，种子 0–2，κ。

| 场景 | 不加 | 加单频带起伏 | 再加打乱的耦合 | 再加真耦合 | 真 − 打乱 |
|---|---:|---:|---:|---:|---|
| TUEV 折外，232 人 | 0.551 | 0.635 | 0.692 | 0.699 | +0.007 [−0.011, +0.028] |
| IIIC 折外，862 人 | 0.438 | 0.488 | 0.494 | 0.491 | −0.003 [−0.014, +0.007] |
| TUEV → IIIC，三类 | 0.287 | 0.460 | 0.488 | 0.516 | +0.028 [−0.004, +0.071] |
| IIIC → TUEV，三类 | 0.681 | 0.851 | 0.846 | 0.856 | +0.010 [−0.008, +0.032] |

表里的耦合是 lean（share 加 excess），另两种写法的差都在 +0.012 以内。

- **预先定的主判定没过。** phase 版四格都不成。
- **唯一过线的一格没有重复出来。** 底子换成频谱，lean 从 TUEV 换到 IIIC，真减打乱 +0.051 [+0.011, +0.099]；新种子 3–5 是 +0.031 [−0.001, +0.076]，写作没有确认。频谱底子的其余三个场景，真减打乱在 0.000 到 +0.033，区间都跨零。
- **不放单频带起伏时，excess 最稳。** TUEV 真耦合 0.707、打乱 0.632、不加 0.552；新种子 0.717、0.637、0.556。放进单频带起伏后只剩 +0.012。所以只和打乱比不够，还要和单频带起伏比。
- **选哪种关系，评测说对了。** PAC 加 AAC 比 PPC 加 PFC 高 0.130 [+0.045, +0.204]。事后按 share 再做一套，四个场景也都为正。逐导联测在第二套的两个同库格成立；整窗测、保留强度、避开相邻频带，没有一致的方向。
- 和图谱一致：扣掉单频带，耦合的独立信息折合 κ 约 0.01（[L3](#l3)）。
- 另一位执行者用自己的代码重算，884 个可比的数相差都小于 0.0005。
- **IIIC 上补齐（01-02，[报告](../experiments/audits/coupling-token-20261231/report-2.md)）。** raw 底子和新种子 3–5 共 18 格，真减打乱 −0.003 到 +0.028，没有一格到 0.05，判定不变。区间大于零的三格都是从 IIIC 换到 TUEV，其中两格真耦合并不比单频带高。

<a id="l24"></a>
#### L24. 剩下的耦合是不是波形形状，2027-01-01

[规则](../experiments/audits/coupling-shape-20270101/plan.md) · [报告](../experiments/audits/coupling-shape-20270101/report.md) · [按患者看](../experiments/audits/coupling-shape-20270101/patients.md) · [汇总](../experiments/audits/coupling-shape-20270101/results.json) · 145，CPU · 只用训练患者，四折折外，不训练网络

**TUEV 偏侧放电的耦合，慢波形状解释约三成，剩下的仍为正。IIIC 在训练患者上没有复现图谱的偏侧放电增量。** 读出和图谱同类，基线 W 之上再加慢波的升降、锐度、时长和谐波（S，162 列）。PAC 加 AAC，真减打乱，毫比特/窗。

| 偏侧放电 | W | W 加 S | 按患者平均（W） | 增益为正的患者（W） |
|---|---:|---:|---:|---:|
| TUEV，25 人 | +167.5 [43.3, 316.4] | +118.6 [10.7, 255.4] | +230.5 [105, 363] | 88% |
| IIIC，100 人 | +8.4 [−63.7, 77.2] | +13.4 [−50.0, 70.9] | −40.7 [−92, 7] | 46% |

- **TUEV。** 减少 29% [14, 74]。去掉窗最多的三个人，W 之上仍是 +181。校准前按窗平均的区间跨零。
- **IIIC。** 加形状之前就看不出增量，所以没法说形状解释几成。验证患者上按真实患者重抽仍成立，偏侧对 Other +71.9 [47.8, 95.4]（[patients.md](../experiments/audits/coupling-evaluation-20261231/patients.md)）。两批患者不一致，这次拟合用的偏侧患者也更少，不算推翻 [L3](#l3)。形状自己有用，+32.1 [4.9, 59.2]。
- **κ。** 偏侧合用的增量 TUEV +0.010、IIIC +0.011，全部 18 格都没到 0.05。
- 合成信号里，单独的周期尖波也会同时抬高 PAC 和 AAC，所以剩下的部分不能写成独立的快振荡。

<a id="l25"></a>
#### L25. 旋转接普通 Transformer，2027-01-02

[规则](../experiments/audits/coupling-rotation-20270102/plan.md) · [报告](../experiments/audits/coupling-rotation-20270102/report.md) · [汇总](../experiments/audits/coupling-rotation-20270102/summary.json) · 145，GPU 6，72 个模型，约 30 分钟 · 只用训练集和验证集

**四个场景都没过。真旋转和乱相旋转分不开。** 三组都带单频带起伏，四折按患者，种子 0–2，κ。

| 场景 | 不转 | 真转 | 乱转 | 真转 − 不转 | 真转 − 乱转 |
|---|---:|---:|---:|---|---|
| TUEV 折外，232 人 | 0.635 | 0.667 | 0.682 | +0.032 [−0.035, +0.108] | −0.015 [−0.029, −0.000] |
| IIIC 折外，862 人 | 0.489 | 0.482 | 0.480 | −0.008 [−0.019, +0.005] | +0.002 [−0.006, +0.010] |
| TUEV → IIIC，三类 | 0.460 | 0.506 | 0.510 | +0.046 [+0.018, +0.078] | −0.003 [−0.012, +0.006] |
| IIIC → TUEV，三类 | 0.850 | 0.835 | 0.836 | −0.016 [−0.040, +0.005] | −0.001 [−0.009, +0.008] |

- **PAC 读出也没过。** 换库时转过的 token 更好读出 PAC（条件 R² 高 0.086 和 0.031），乱转一样好读，真转只多 0.001 和 0.003。同库时真转没有比不转更好读，IIIC 上比乱转高 0.005。
- **对旧结果的影响。** 旧模型的读出优势（[C5](#c5)）是和不转比的，没有和从头训练的乱转比过。分词器和编码器都换了，不能直接推翻它，但论文里不能再把它写成“真实相位对应的功劳”。
- 乱转保留每条耦合边的强度，只换偏好相位。这次只说明偏好相位没有带来好处，不说明强度没有用。
- 按 [D-101](4-decisions.md#d101)，旋转停在这里。

<a id="l26"></a>
#### L26. MOSAIC 式耦合 token 放到我们的数据，第一步，2027-01-02

[规则](../experiments/audits/mosaic-token-20270102/plan.md) · [报告](../experiments/audits/mosaic-token-20270102/report.md) · [汇总](../experiments/audits/mosaic-token-20270102/stage1.json) · 145，GPU 6，36 个模型，3 小时 15 分 · 只在 TUEV 训练，只用训练集和验证集

**没过，第二步不跑。真耦合赢了打乱，但没有赢过只用幅度的。** κ，四折按患者，种子 0–2。

| 场景 | 真耦合 | 打乱 | 只用幅度 | 真 − 打乱 | 真 − 只用幅度 |
|---|---:|---:|---:|---|---|
| TUEV 折外，232 人 | 0.669 | 0.571 | 0.685 | +0.098 [+0.044, +0.152] | −0.016 [−0.073, +0.039] |
| TUEV → IIIC，三类 | 0.202 | 0.257 | 0.389 | −0.055 [−0.094, −0.006] | −0.187 [−0.242, −0.128] |

- **只和打乱比会得出相反的结论。** 单看打乱，TUEV 上像有 0.10 的耦合增益；各频带自己的幅度分布就能给出同样的分数。[L23](#l23) 的 excess 也是这样（+0.075 变成 +0.012）。
- 换库时，只用幅度的比真耦合高 0.187。
- 论文没写只用幅度的对照怎么构造，也没有代码，这里按公式自己写，频率上限改到 40 Hz，所以不算对原论文的复现。
- 按 [D-101](4-decisions.md#d101)，停在这里。

<a id="l27"></a>
#### L27. 从头训练时就错开频带，IIIC，2027-01-02

[规则](../experiments/audits/couplet-alignment-20261231/plan.md) · [报告](../experiments/audits/couplet-alignment-20261231/report-2.md) · [汇总](../experiments/audits/couplet-alignment-20261231/results-2.json) · Torch，六次训练 · 只用训练集和验证集

**IIIC 上，拿掉频带之间的时间对应，模型照样做到差不多。** 五频带加两轴编码器，不加耦合，种子 0–2，验证 545 人。两个版本只差五个频带是一起平移，还是互相错开。

| 打分用的输入 | 一起平移版 | 错开版 | 差 |
|---|---:|---:|---|
| 各自训练时的平移（判定用） | 0.554 | 0.548 | +0.005 [−0.006, +0.017] |
| 不平移的原样输入 | 0.554 | 0.550 | +0.004 [−0.008, +0.016] |
| 换成对方的平移 | 0.470 | 0.549 | −0.079 [−0.104, −0.054] |

- **会用，但不需要。** 正常训练的模型遇到错开的输入掉约 0.08（[L22](#l22)）。从头训练时就不给这份信息，模型靠别的信息做到同样的分数。这能解释为什么在这个底子上外加耦合一直不涨（[L18](#l18)、[L20](#l20)）。
- 两类周期放电的召回基本补了回来（偏侧 0.739 对 0.710，全面 0.779 对 0.763）。
- **TUEV 没有判定。** 145 的 7 号卡故障，四折没有训完，没有打分。

<a id="l28"></a>
#### L28. 先学预测末秒脑电再分类，2027-01-02

[规则](../experiments/audits/couplet-forecast-20261231/plan.md) · [报告](../experiments/audits/couplet-forecast-20261231/report.md) · [汇总](../experiments/audits/couplet-forecast-20261231/results.json) · Torch，一张卡 10.5 小时 · 只用训练集和验证集

**两个库都没过，不再延伸。** 旧底子，三个种子，和从头训练配对，验证 κ。门槛是平均差至少 +0.03、三对都为正。

| 库 | 从头训练 | 先预测再分类 | 差 | 各种子 |
|---|---:|---:|---:|---|
| TUEV | 0.625 | 0.610 | −0.015 | +0.038、−0.076、−0.007 |
| ISRUC | 0.764 | 0.766 | +0.001 | +0.004、−0.000、+0.001 |

- 预测任务学会了，留出患者上的误差从 1.0–2.5 降到 0.07–0.21，但分类没有变好。
- TUEV 早早到顶再下降的现象没有减轻。

## 3. 一个数字出现在多处时用哪个

| 数字 | 是什么 | 不是什么 |
|---|---|---|
| TUEV κ 0.7134 | 主 checkpoint，2026-09，amd，seed 2，`55ab79f81fa6a6377b3e` | 不是三 seed 均值（0.6988 ± 0.0144） |
| TUEV κ 0.6932 | 2026-10 重建，145，seed 0，`ad7761798165111082e2`，checkpoint `8da3e24c…`；Erase、Closure、固定参考读出、5 s 对照、F5 和 F7 的对照都用它 | 不是主 checkpoint |
| TUEV κ 0.6846 | 2026-09 主实验 seed 0，`491c3b552f8c14fbfcad`，checkpoint `e6529e50…`（feature profile 和来源归因的 rot-s0） | 不是“无增强”那条同样显示 0.6846 的重建记录 `53d07a10fd43943104a0`；也不是 REVE 基线均值 0.6846 |
| TUEV κ 0.6736（或 0.6735） | Torch A100 重训，seed 2，`45f54552dcdcf8d5522b`；AAC 和注入对照的参照 | 不要和 0.7134 混用 |
| TUEV κ 0.7040 | 有两个：CFC reference（145，seed 0，`80ba96b1cc023e1d1146`）和线性加注入（Torch，seed 2，`d7b923178841e657ad2b`，台账四舍五入为 0.7041） | 两个不同实验 |
| CHB-MIT 0.6047 / 0.6238 | 双轴 measured seed 0 / 2，enriched，梯形 PR-AUC | 不是自然网格（同一 seed 0 checkpoint 为 0.4038）；不是三轴模型的 0.6969 / 0.7098 |
| CHB-MIT 0.4857 | 三轴 checkpoint 在自然网格上的分数 | 不是本线结果 |
| CHB-MIT 0.6142 ± 0.0135 | 双轴 measured seed 0 和 2 的历史均值，见 E2 | [现稿](../papers/icml2027/evidence/single-runs.csv)选用富集协议 seed 0 的 0.6047 |

<a id="inconsistencies"></a>

## 4. 来源之间不一致或没能核实的地方

| # | 位置 | 内容 | 处理 |
|---|---|---|---|
| 1 | [注入对照审计](../experiments/audits/injection-controls-torch-20261205.md) 对 `runs.csv` / [two-axis.md](../experiments/two-axis.md) | 审计写 0.6607 / 0.6420 / 0.6735 / 0.7040；台账未舍入值为 0.66076 / 0.64208 / 0.67357 / 0.70407，索引四舍五入为 0.6608 / 0.6421 / 0.6736 / 0.7041。balanced acc 和 F1 同样差最后一位。审计是截断，不是四舍五入 | [F4](#f4) 照抄审计并注明；[F3](#f3) 的 AAC 审计对同两条记录写 0.6736 / 0.6421 |
| 2 | [可比性审计](../papers/icml2027/evidence/comparability.md) 对 [AAC 审计](../experiments/audits/cfft-aac-control-20261123.md) | TUEV 主 checkpoint 减 REVE：前者 +0.0287，后者写“高 0.0288”。IIIC 的 PAC − 基线：前者 +0.0303，后者 +0.0302 | 末位舍入差；[E2](#e2) 用可比性审计的值，[F3](#f3) 照抄 AAC 审计 |
| 3 | [主 checkpoint 审计](../experiments/audits/tuev-main-checkpoint-20261123.md) 对 [宿主迁移审计](../papers/icml2027/evidence/host-transfer-audit-20261204.md) | seed 2 的选中 epoch：前者写 5（台账 `peak_index`，从 0 计），后者写 6（明确“从 1 计”） | 同一个 epoch，计数起点不同；[E1](#e1) 注明 |
| 4 | [published-baselines.md](../papers/icml2027/evidence/published-baselines.md) 对论文表 | 来源文件的 CfFT TUEV 行是三 seed 均值（BAcc 0.6184 ± 0.0349，κ 0.6988 ± 0.0144）；`main.tex` 的发表数字表用单次运行（0.6404 / 0.7134 / 0.8513） | [E3](#e3) 两行都列 |
| 5 | [5 s 窗口审计](../experiments/audits/pac-window-5s-20261203.md) 内部 | 0.25 s 的合成 AUC 表为 0.525 / 0.662 / 0.723，正文说旧主模型“原样复现（0.526 / 0.661 / 0.652）” | 不矛盾：表是对照 checkpoint（重建 seed 0），括号是主 checkpoint（seed 2）；[B2](#b2) 注明 |
| 6 | `poolangle` 运行 | 台账和索引把 `ae8220545f4e9e44a635` 描述为“耦合角度按电极池化”，但该选项放在配置顶层，没有传到模型（`model_version` 与 measured 相同） | [F2](#f2) 标为无效消融 |
| 7 | [Erase](../experiments/audits/cfc-erase-20261122.md)、[Closure](../experiments/audits/cfc-pac-closure-20261122.md)、[checkpoint 比较](../experiments/audits/cfc-stage-comparison-20261116.md) | CfFT CHB-MIT 行是三轴 checkpoint、自然网格 | 本页表格去掉这些行，见 1.7 |
| 8 | [宿主迁移审计](../papers/icml2027/evidence/host-transfer-audit-20261204.md) 对 `presentations/pac.pptx` 第 15 页 | 18 格中 5 格没有对应的最终测试结果，1 格的 ± 没有依据 | [F6](#f6) 用审计的表 |
| 9 | `protocol` 字段 | TUSZ、IIIC、ISRUC 等记录是 `protocol_not_bound`，CfFT 记录的 `setting` 多为 `not_explicitly_recorded` | 测试窗口数和划分计数以审计为准（TUSZ 46,091，IIIC 15,780，ISRUC 8,700） |
| 10 | [A1](#a1) 对 [I1](#i1) | PAC 在 30 维功率之上 +0.102（测试集）；跨频一类在 96 列频域基线之上 −0.0069（验证集） | 条件不同，两处都已注明，不能合成一句话 |
| 11 | ISRUC 五特征扩展（job 23228812） | JSON 状态 `submitted_pending_allocation`，没有找到结果 | 未核实，[C4](#c4) 注明 |
| 12 | 特征先验第二步 | 运行结果不在台账和审计里，只有项目笔记提到已提交 | 未核实，[I1](#i1) 注明 |
| 13 | 耦合选择：T2 改了几样东西 | [方案](../experiments/audits/coupling-selection-plan-20261214.md) 数作三样（长窗口、投影、对齐输入）；[4 决策](4-decisions.md) D-068 数作两个部件（5 s 窗口连同它的投影、宽带对齐标量） | 同一件事的两种数法；[H1](#h1) 按两个部件写 |
| 14 | F8 的 `_ptR`、`_r1`–`_r4` | 没有逐个核对配置，含义是简述 | 以台账 `config_json` 为准 |
| 15 | 审计里的 `.local/…` 路径和 `papers/icml2027/evidence/*.md` 里的绝对路径 | 指向 Mac mini 本地文件，GitHub 上打不开 | 本页只链接仓库内的文件 |

本次核对过的内容：`configs/model/` 下的配置文件与台账 `config_json` 的 22 组逐键比较（16 组完全一致；其余 6 组只差运行名、`group`、seed、时限、`data_root` 写法或运行期开关，见各卡片）；2026-09 消融族和四个 AAC、不旋转配对两臂之间的 `config_json` 差异；[C1](#c1)、[B2](#b2)、[E1](#e1)、[F3](#f3)、[D1](#d1) 所引 checkpoint SHA-256 和分数与对应 JSON 一致。没有重新运行任何实验，也没有重新计算任何分数。
