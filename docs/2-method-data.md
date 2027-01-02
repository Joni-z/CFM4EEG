# 2. 方法与数据

> 五个核心文档之一：[1 背景与目标](1-motivation.md) · [2 方法与数据](2-method-data.md) · [3 实验](3-experiments.md) · [4 决策](4-decisions.md) · [5 进度](5-progress.md)
>
> 本页写“模型是什么、它看到什么数据”。结果数字在 [3 实验](3-experiments.md)，为什么这样设计、哪些方案被放弃在 [4 决策](4-decisions.md)。模型说明对应代码提交 `51a9635`。2026-12-19 复核 [PAC 结构指标](#structure-metrics)与[选库依据](#cohort-selection)，模型未改。2026-12-31 补上五频带底子（[A6.6](#a66)，当天停用）和新算子的初稿（[A10](#a10)）。

本页的每个数字都抄自所标出处。标“本次核对”的是 2026-12-14 用当前代码实例化模型得到的，脚本没有入库，做法写在对应小节。

目录：

- A 方法：[A1 总览](#a1-总览) · [A2 Couplet 分词器](#a2-couplet-分词器) · [A3 两轴编码器](#a3-两轴编码器) · [A4 参数量](#a4-参数量) · [A5 训练配方](#a5-训练配方) · [A6 改变算子的选项](#a6-改变算子的全部选项) · [A7 论文与代码的差异](#a7-论文与代码的差异) · [A8 分析工具](#a8-分析工具) · [A9 形态算子](#a9-形态算子未通过分级检验不属于模型) · [A10 新算子初稿](#a10)
- B 数据：[B1 数据集总表](#b1-数据集总表) · [B2 逐个数据集](#b2-逐个数据集) · [B3 单位与归一化](#b3-单位与归一化) · [B4 基线](#b4-基线) · [B5 数据集选择](#b5-六个主数据集与历史候选) · [B6 统计口径](#b6-v6-测量表示和预测的口径)
- [C 未能核实与不一致之处](#c-未能核实与不一致之处)

---

# A 方法

## A1 总览

主模型是 **Couplet**（两轴）：`tokenizer_mode: pac_interaction`、`pac_token_mode: measured`、`interaction_mode: rotation`、`waveform_modulation: quadrature`、`pac_patch_len: 50`（0.25 s 局部矩），配置见 [tuev-scratch.yaml](../configs/model/tuev-scratch.yaml)。

**从测量到模型。** 图谱用整窗 Tort MI 概括相位与振幅的关联强度。Couplet 直接从 EEG 计算局部复数矩 `Z`，用其模长分配权重、用方向对齐相位，再旋转 token（A2.3–A2.6）。推理时不输入图谱的 MI、机制行或来源标签。A6.4 的门控和双窗、A9 的形态算子均为独立实验，设计取舍见[研究主线](1-motivation.md#design-evidence)。

**名字对应（2026-12-15，[D-078](4-decisions.md)）：** Couplet 是论文和项目文档里的名字，指的就是代码和早期记录里的 CfFT：`tokenizer_mode: pac_interaction`、前端类 `TriAxialFrontend`、模型类 `TriAxialPACLock`、包名 `paclock_bench`，以及配置、运行名和台账里的 `cfft` 字样。这些标识符都不改。本页其余地方出现的 CfFT 与 Couplet 同义；现有全部结果属于 Couplet 的核心（A2–A3），A9 的两个算子不在其中（分级检验结果见 A9 开头）。

输入 `x ∈ R^{C×T}`（C 个导联、T 个采样点，200 Hz），输出 `(C, n_b, P, d)` 的 token 网格：导联 × 16 个可学习频段 × 不重叠 patch × 128 维。流程：

1. 每个导联过 16 个可学习 Sinc 带通滤波器，得到各频段波形 `x_b`。
2. 整段做 FFT Hilbert 变换，拆成包络 `A_b` 和单位相位向量 `p_b`。
3. 每个 0.25 s patch 内，对每个“慢频段 i → 快频段 j”计算局部相位–幅度矩 `Z_ij`。
4. 用 `Z` 把慢频段的相位特征共轭对齐、加权求和，得到频段 j 的相位参考 `u_j`。
5. 把频段 j 的包络内容和波形内容配成复数 `q_j = a_j + i·w_j`，按 `u_j` 的方向旋转，实部虚部交错成 128 维 token。
6. 加频段嵌入和导联位置嵌入，进 6 层两轴 Transformer（时间注意力 + 导联×频段联合注意力），全部 token 取平均后线性分类。

代码位置：

| 部分 | 文件 |
|---|---|
| 模型装配、位置嵌入的接入、先验注入、辅助损失 | [paclock_bench/models/paclock/build.py](../paclock_bench/models/paclock/build.py)（`TriAxialPACLock`） |
| 分词器：局部矩、系数、旋转、全部算子选项 | [frontend/triaxial.py](../paclock_bench/models/paclock/frontend/triaxial.py)（`TriAxialFrontend`） |
| Sinc 滤波器组 | [frontend/sinc.py](../paclock_bench/models/paclock/frontend/sinc.py) |
| Hilbert、相位/包络拆分 | [frontend/analytic.py](../paclock_bench/models/paclock/frontend/analytic.py) |
| 编码器块、`BandPE`、`SpatialPE`、RoPE | [paclock/triaxial.py](../paclock_bench/models/paclock/triaxial.py) |
| 导联坐标 | [paclock/montage.py](../paclock_bench/models/paclock/montage.py) |
| 分类头 | [paclock/head.py](../paclock_bench/models/paclock/head.py) |
| 数据增强 | [paclock/augment.py](../paclock_bench/models/paclock/augment.py) |
| 训练循环、选模型 | [training/train.py](../paclock_bench/training/train.py)、[training/recipe_runtime.py](../paclock_bench/training/recipe_runtime.py) |

命名说明：代码里类名和 `arch: triaxial` 是历史名字。本线所有模型都用 `freq_mixer: none` + `space_over_bands: true`，实际只有两个注意力轴。三轴编码器属于 Demodulation 仓库，不在本页。

## A2 Couplet 分词器

公式编号对应论文 [main.tex](../papers/icml2027/main.tex) 第 4 节 Couplet（Eq. 1–6）。

### A2.1 可学习 Sinc 滤波器组

- 16 个频段（`n_bands: 16`），每个是 201 抽头（`kernel_size: 201`）、Hamming 窗的 Sinc 带通 FIR，两侧各补零 100 个采样点。每个频段只有两个可学习标量 `ℓ, b`，共 32 个参数。
- 截止频率：`f_low = 0.1 + |ℓ|`，`f_high = min(f_s/2, f_low + 0.05 + |b|)`（Hz）。下限 0.1 Hz 和最小带宽 0.05 Hz 是 `filter_range` 打开时设的约束。
- 初始化：`filter_range: [0.5, 75.0]`，17 个边界在 0.5–75 Hz 上对数等距。频段越高越宽，有利于容纳调制边带。
- 约束只有上面两条。训练中不强制各频段的下截止保持有序，频段可以重叠或交叉。
- 滤波器除以 `2·带宽` 做增益归一。

本次核对得到的初始中心频率 / 带宽（Hz，保留两位小数；由 `frontend.band_hz()` 读出）：

| 频段 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 中心 | 0.59 | 0.81 | 1.11 | 1.51 | 2.07 | 2.83 | 3.88 | 5.30 |
| 带宽 | 0.18 | 0.25 | 0.34 | 0.47 | 0.64 | 0.88 | 1.20 | 1.65 |

| 频段 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 中心 | 7.25 | 9.92 | 13.56 | 18.55 | 25.37 | 34.70 | 47.46 | 64.92 |
| 带宽 | 2.25 | 3.08 | 4.21 | 5.76 | 7.88 | 10.78 | 14.74 | 20.17 |

不设 `filter_range` 时，`SincBandpass` 的类默认值是 2 Hz 起、最小下限 1 Hz、最小带宽 1 Hz。主模型不用这组默认值。

### A2.2 解析信号拆分（Eq. 1）

对每个频段的滤波结果在**整段输入**上做 FFT Hilbert 变换（负频率置 0、正频率乘 2、DC 和偶数长度的 Nyquist 保持 1），固定用 float32，不受 autocast 影响。得到复数解析信号 `z_b(t)`，然后

```
A_b(t) = |z_b(t)|          p_b(t) = z_b(t) / max(A_b(t), 1e-6)
```

全程不算角度（没有 `atan2`），相位始终以单位复数表示。

<a id="local-moment"></a>
### A2.3 局部相位–幅度矩 Z（Eq. 2）

估计窗长 `L_pac`（`pac_patch_len`，默认等于 `patch_len` = 50 个采样点 = 0.25 s）。对每个导联、每个窗口 p、每对频段 (i, j)：

```
Z_ij^(p) = 1 / (c_Z · L_pac) · Σ_{t∈窗口p} ( A_j(t) − mean_p(A_j) ) · p_i(t)
```

- **去偏**：目标频段的包络先减去窗口内均值。这是 dPAC 式的去偏（van Driel et al. 2015），抵消相位分布不均匀造成的假耦合。
- **缩放常数**：`c_Z = 100`（代码里的 `NORM_CONST`）。用固定常数而不是除以窗口内的包络标准差，是因为平坦或坏导联上后者会变成 NaN。
- `Z` 是复数，形状 `(B, C, P, n_b, n_b)`，下标 `[i, j]` 表示“频段 i 的相位驱动频段 j 的幅度”。模长是耦合强度，辐角是偏好相位。
- `L_pac` 必须是 `patch_len` 的整数倍；一个估计窗覆盖多个内容 patch 时，这些 patch 共用同一个 `Z`。
- 实现：`patch_pac_vector()`。

**对这个量的定位**：0.25 s 的窗口在 4 Hz 以下不足一个周期，6 Hz 时是 1.5 个周期。我们把 `Z` 称为“局部相位–幅度统计量”，不称为准确的 PAC 估计。它对持续耦合的检出能力见 [5 s 窗口审计](../experiments/audits/pac-window-5s-20261203.md)。

### A2.4 内容投影（Eq. 3）

每个 0.25 s patch（50 个采样点）经线性映射得到 `K = d/2 = 64` 维坐标。三个映射在所有导联和频段间共享：

| 记号 | 输入 | 映射 | 代码名 | 参数 |
|---|---|---|---|---:|
| `a_j` 包络内容 | `log(1 + A_j)` | 仿射 `L_a`，再乘可学习对角尺度 `s_a`（初始为 1） | `amplitude_tokenizer`、`amplitude_scale` | 3,264 + 64 |
| `w_j` 波形内容 | 频段波形 `x_j` | 无偏置线性 `L_w`，**零初始化**，训练从纯包络内容开始 | `waveform_quadrature` | 3,200 |
| `p_i` 相位特征 | `Re p_i`、`Im p_i` 分别过同一个映射 | 无偏置实线性 `L_p`，所以 `L_p(e^{iδ}p) = e^{iδ}L_p(p)` | `phase_tokenizer` | 3,200 |

投影用 `_patch_project()` 实现（一次矩阵乘，和步长等于核长的 Conv1d 数学上相同）。

### A2.5 系数 α、η 与相位参考 u_j（Eq. 4–5）

对目标频段 `j > 0`，只有**下标更小**的频段 `i < j` 参与。记 `D_j = Σ_{i<j} |Z_ij|`，`ε_z = 1e-8`：

```
α_ij = |Z_ij| / max(D_j, ε_z)            归一化的强度权重
η_ij = conj(Z_ij) / max(|Z_ij|, ε_z)     共轭方向（把源相位转到偏好相位上）

u_j = p_0                         j = 0（根频段，没有更慢的驱动，保留自己的相位特征）
u_j = Σ_{i<j} α_ij · η_ij · p_i   j > 0 且 D_j > ε_z
u_j = (1/j) Σ_{i<j} p_i           j > 0 且 D_j ≤ ε_z（回退：不对齐的平均）
```

- “慢 → 快”按频段下标定义，不按训练后的实际中心频率。
- 回退分支只在整行耦合几乎为零时触发（例如平坦导联）。
- 实现：`_pac_interaction()`。

### A2.6 旋转与 token 排布（Eq. 6）

把包络内容和波形内容配成复数 `q_j = a_j + i·w_j ∈ C^64`，逐坐标旋转：

```
h_j = q_j ⊙ u_j / max(|u_j|, 1e-6)
```

然后把 `(Re h_j, Im h_j)` 交错成 128 维实向量。

- 当 `|u_jk| ≥ 1e-6` 时，这是对 `(a_jk, w_jk)` 的平面正交旋转，`|h_jk|² = a_jk² + w_jk²`，包络和波形的内容不被缩放。低于保护阈值时按 `|u_jk|/1e-6` 衰减。
- 对非根、非回退的行，各源频段各自加任意常数相位偏移，`u_j` 不变（`p_i` 和 `Z_ij` 的相位因子互相抵消）。证明见论文附录 A。
- 旋转本身不引入参数。
- Token 网格是 `(B, C, n_b, P, d)`。TUEV（C=16，5 s）是 16 × 16 × 20 = 5,120 个 token（论文第 4.5 节）。按同一公式 `C·n_b·P` 推算，10 s 的 16 导联数据是 10,240 个，ISRUC（6 导联，30 s）是 11,520 个。
- 一个 token 的坐标是（导联 c，频段 j，patch p）；它的内容来自频段 j 自己的包络和波形，方向来自所有更慢频段与 j 的耦合。

## A3 两轴编码器

- **嵌入**（加在 token 上）：
  - 频段：`band_pe: index`，16 × 128 的可学习嵌入表。
  - 导联：`spatial_pe: xyz`，把双极导联两端电极的标准 10–20 坐标拼成 6 维，过两层 GELU MLP（6 → 128 → 128）。坐标表只覆盖 16 导联双极和 Sleep-EDF 等固定导联；ISRUC 的 6 导联没有坐标，用 `spatial_pe: index`（6 × 128 嵌入表）。
  - 时间：没有加性位置嵌入，时间注意力内部用 RoPE。
- **块**（`depth: 6`，`d_model: 128`，`n_heads: 4`，`dropout: 0.35`，pre-LayerNorm）：
  1. 时间注意力：对每个（导联，频段）沿 P 个 patch 做自注意力，带 RoPE。
  2. 联合注意力：对每个 patch，把 C × n_b 行（TUEV 上 256 行）放在一起做自注意力。频段之间、导联之间的信息都在这里交换。
  3. 前馈：128 → 256 → 128，GELU，dropout。
- **池化与分类头**（`head: mean`）：全部 token 取平均 → LayerNorm(128) → 线性层到类别数。
- 输入端先过 `RandomAugment`（只在训练时生效，见 A5）。

## A4 参数量

TUEV 6 分类主模型共 **1,224,486** 个可训练参数。分项与论文附录 A 一致，分词器内部的细分是本次核对：

| 组件 | 参数 | 说明 |
|---|---:|---|
| 分词器 | 9,760 | Sinc 32 + `L_a` 3,264 + `s_a` 64 + `L_w` 3,200 + `L_p` 3,200 |
| 频段嵌入 | 2,048 | 16 × 128 |
| 导联嵌入 | 17,408 | 坐标 MLP |
| 编码器 | 1,194,240 | 6 块 × 199,040（时间注意力 66,048 + 联合注意力 66,048 + 前馈 65,920 + 4 个 LayerNorm 各 256） |
| 分类头 | 1,030 | LayerNorm 256 + 线性 774 |

其他配置（论文附录 A；本次核对相同）：

| 配置 | 参数 | 与主模型的差别 |
|---|---:|---|
| 二分类 16 导联（CHB-MIT、TUSZ、TUAB） | 1,223,970 | 头 514 |
| ISRUC（6 导联，5 类） | 1,207,717 | 导联嵌入 768（索引表），头 901 |
| `coupling_measure: aac`、`pac_patch_len: 1000`、`pac_token_mode` 各模式 | 1,224,486 | 不改参数 |
| `relation_injection: add` | 1,228,582 | + 4,096（本次核对） |
| `pair_gate: learned` | 1,224,742 | + 256（本次核对） |
| `pair_gate: source` | 1,233,577 | + 表 768 + 小网络 8,323（本次核对） |
| 两个窗口 + `broadband_alignment: add` | 1,259,430 | + 投影 32,896 + 对齐向量 2,048（本次核对） |
| 五频带分词器（A6.6），TUEV、IIIC | 1,279,238 | 分词器 65,920，频段嵌入 640（2026-12-31 核对） |
| 先验研究的小编码器（`d_model: 64`，`depth: 2`） | 111,782 | 不含先验投影（本次核对） |

本次核对的做法：用 `.local/workspace/venv` 里的 Python，按各配置的 `model_kwargs` 调 `build_model()`，按顶层模块统计 `numel()`。

## A5 训练配方

主模型从头训练，不预训练。共同设置（[tuev-scratch.yaml](../configs/model/tuev-scratch.yaml)，论文第 4.5 节和附录 A）：

| 项 | 值 |
|---|---|
| 优化器 | AdamW，`lr: 1e-4`，`weight_decay: 0.05` |
| 学习率调度 | `scheduler: cosine`，按优化步退火到 0，无 warmup |
| 梯度裁剪 | 1.0 |
| batch | 32 |
| 精度 | float32（`amp: false`）；分词器无论如何都在 float32 下运行 |
| 轮数 | 最多 20 |
| dropout | 0.35 |
| 增强 | `[flip0.5, jitter0.05, mask0.2, channel0.2, frequency0.2]`，每个训练 batch 随机抽**一种**：以 0.5 的概率把时间轴反转；加标准差 0.05 的高斯噪声；把 ⌊0.2T⌋ 个随机采样点置零；把 ⌊0.2C⌋ 个导联置零；把实 FFT 的每个频点以 0.2 的概率置零 |
| 选模型 | `checkpoint_selection: validation_best`：每次验证后，若验证集主指标更高就保存权重；训练结束后载回最佳权重，在测试集上只评一次 |
| 早停 | `patience: 20` 次验证无提升 |
| 时间上限 | `max_hours`（0 表示不限）；到时仍保存最佳权重并评测，记录为被时间预算终止 |

各数据集的差别：

| 数据集 | 损失 | 验证频率 | 选模型指标 | 其他 |
|---|---|---|---|---|
| TUEV | 交叉熵，`label_smoothing: 0.1` | 每轮一次（`eval_every_steps: 0`） | Cohen's κ | — |
| IIIC | 同上 | 每轮一次 | κ | — |
| ISRUC | 同上 | 每轮一次 | κ | `flatten_sequences: true`（逐 epoch 分类）；`spatial_pe: index` |
| TUSZ | `bce_with_logits` | 每 200 步 | 梯形 PR-AUC | `val_subsample: 20000`（用固定的 2 万个验证窗口选模型） |
| TUAB | `bce_with_logits` | 每 200 步 | AUROC | — |
| CHB-MIT | `focal`（α 0.25，γ 2） | 每 200 步 | 梯形 PR-AUC | — |
| ADFD（窗口扫描） | 交叉熵 | — | balanced accuracy | 30 轮（论文附录 A） |

各数据集的主指标定义在 [training/metrics.py](../paclock_bench/training/metrics.py) 的 `PRIMARY_METRIC`。PR-AUC 是对全部测试分数做梯形积分，不是 average precision。

## A6 改变算子的全部选项

下面每个键都在 `model_kwargs` 里，除非注明是顶层键。**代码默认值和主模型取值不是一回事**：`TriAxialPACLock` 的默认是 `tokenizer_mode: raw`、`interaction_mode: product`、`patch_len: 200`、`band_pe: hz`，主模型的配置把它们全部显式写出。

### A6.1 `pac_token_mode`：系数怎么来

默认 `measured`。实现都在 `_pac_interaction()`。

| 取值 | 作用 | 用途 |
|---|---|---|
| `measured` | A2.5 的定义：`α` 用测得的 \|Z\|，方向用测得的共轭相位 | 主模型 |
| `identity` | `u_j` 全部置 1（含频段 0），不旋转；`L_p` 仍占参数但不起作用 | “不旋转”对照 |
| `magnitude` | 保留 `α`，方向因子置 1（丢掉偏好相位） | 只留强度的对照，不引入随机性 |
| `own` | `u_j = p_j`，每个频段用自己的相位，不做跨频对齐 | 无跨频信息的对照 |
| `uniform` | 系数为 `1/j`，不看 `Z` | 等权对照 |
| `scramble` | 保留每个 \|Z\|，把同一行内各边的偏好相位随机互换（每次前向重新抽） | 打乱相位归属 |
| `sample_shuffle` | 把整个 `Z` 张量沿 batch 维滚动一位，每个窗口拿到同 batch 前一个窗口的耦合；权重、包络、波形不变 | 测试时“换别人的耦合”，用于来源归因和机制图 |

除 `measured` 外的模式都不具备源相位偏移不变性。`sample_shuffle` 可以在冻结模型上临时切换（[source_attribution_logits.py](../scripts/experiments/source_attribution_logits.py)）。

### A6.2 其他算子选项

| 键 | 默认 | 取值与作用 | 代码 |
|---|---|---|---|
| `interaction_mode` | `product`（主模型用 `rotation`） | `rotation`：A2.6，只转不缩放。`product`：`h_j = a_j · u_j`，不除以 \|u_j\|，幅度会被一个与标签无关的随机增益缩放。`concat`：把 `[a_j, Re u_j, Im u_j]` 拼起来过线性层（多一个 `concat_proj`），不强制相互作用 | `_pac_interaction()` |
| `coupling_measure` | `pac` | `aac`：把源从单位相位换成“去均值、除以窗口内 RMS 的包络” `a_i`，得到实数矩 `R_ij`（幅度–幅度相关）。同样的窗口、频段对和 `c_Z`；符号当作 0 或 π 的方向。要求 `pac_interaction` + `measured` | `patch_aac_vector()` |
| `relation_injection` | `none` | `add`：不旋转（要求 `pac_token_mode: identity`），把测得的系数 `α·η`（每个目标频段 16 个复数，展开成 32 维）过一个零初始化的线性层（128 × 32）加到 token 上 | `_interaction_tokens()` |
| `pac_patch_len` | 等于 `patch_len` | 整数：单一估计窗（50 = 0.25 s，200 = 1 s，1000 = 5 s）。列表：多窗口，每个窗口各算一遍旋转后的 token，拼接后过 `scale_proj` 线性层（`n·128 → 128`）。代码属性名是 `pac_patch_lens` | `__init__`、`_forward_fp32()` |
| `waveform_modulation` | `none`（主模型用 `quadrature`） | `quadrature`：A2.4 的波形内容 `w_j`。`none`：只旋转包络。`carrier`、`anchored`：早期变体 | 同上 |
| `coupling_self` | `false` | 让频段 j 的对角项 `Z_jj` 也参与，去掉根频段特例 | 同上 |
| `coupling_angle_pool` | `none` | `electrode`：`α` 仍按导联，旋转角度用导联平均的 `Z` | 同上 |

### A6.3 先验特征注入（2026-12-09）

把预先算好的逐导联特征（Tang 的六类特征之一）加进模型，用来检验“哪类先验对哪个数据集有用”。实现在 [data/priors.py](../paclock_bench/data/priors.py) 和 `build.py`，测试在 [tests/test_prior_injection.py](../tests/test_prior_injection.py)。

| 键 | 位置 | 取值与作用 |
|---|---|---|
| `prior_features` | 顶层 | `{root, family, shuffle}`。从 `root/<dataset>/<split>_<family>.npy` 读 `(窗口, 导联, 特征维)` 的 float32 数组，用同目录 `norm.json` 里训练集的均值和标准差归一化。`family` ∈ frequency / time_domain / time_frequency / complexity / cross_frequency / cross_channel。`shuffle: true` 用一个固定的错位排列把特征配给别的窗口（安慰剂） |
| `prior_injection` | `model_kwargs` | `none`（默认）。`early`：特征过零初始化的线性层（`d × prior_dim`），加到该导联的所有 token 上，再进编码器。`late`：同一投影对导联取平均，加到池化并 LayerNorm 之后的向量上（只支持 `head: mean`） |

这组实验用小编码器（`d_model: 64`，`depth: 2`，`pac_token_mode: identity`），配置见 [tuev-prior-tiny.yaml](../configs/model/tuev-prior-tiny.yaml) 及 IIIC、ISRUC、TUSZ 的同名文件。

### A6.4 第二步选项（2026-12-14，提交 `6a05738`）

用于“按机制或来源区别对待耦合”。全部默认关闭，关闭时不分配参数。每个新增参数的初值都让模型等于它的参照模型，新增模块在分叉的随机流上构建，所以与参照共享的张量初值完全相同（[tests/test_coupling_selection.py](../tests/test_coupling_selection.py)）。前三项要求 `pac_interaction` + `rotation` + `measured` + `coupling_measure: pac`。计划见 [coupling-selection-plan-20261214.md](../experiments/audits/coupling-selection-plan-20261214.md)。

| 选项 | 键 | 作用 | 配置 |
|---|---|---|---|
| 频段对门控（pair gate） | `pair_gate: learned` | 每个（目标频段，源频段）一个可学习对数增益（16 × 16，初值 0），在 `α` 归一化之前乘到 \|Z_ij\| 上。不用标签 | [tuev-select-pairgate.yaml](../configs/model/tuev-select-pairgate.yaml) |
| 来源门控（source gate） | `pair_gate: source`；`source_groups`、`source_group_weights`、`source_gate_hidden`（默认 32）；顶层 `source_aux_weight` | 一个小网络读每个导联、每个 patch 的 `log(1 + 1000·\|Z\|)`（256 维 → 32 → 组数），预测窗口的来源组；后验（不回传梯度）加权混合每组一张的增益表。小网络只由辅助交叉熵训练，增益表只由任务损失训练。TUEV 的分组是 `[0,0,0,2,2,1]`（SPSW/GPED/PLED 病理，EYEM/ARTF 非脑，BCKG 正常），组权重 `[1.3417, 0.5717, 1.9776]`，辅助损失权重 1.0 | [tuev-select-sourcegate.yaml](../configs/model/tuev-select-sourcegate.yaml)；迁移到 TUSZ 并冻结：[tusz-select-sourcegate.yaml](../configs/model/tusz-select-sourcegate.yaml)（顶层 `source_gate_checkpoint`） |
| 宽频对齐（broadband alignment） | `broadband_alignment: add` | 每个导联、每个 0.25 s patch 一个标量：全部 120 对“慢 → 快”频段的 `\|Z_ij\| / std_t(A_j)` 的平均（每项在 [0, 1]），只有很多频段对同时耦合时才大，是尖锐瞬态的特征。不回传梯度；乘一个按频段的可学习向量（16 × 128，初值 0）加到 token 上。要求第一个估计窗等于 `patch_len` | [tuev-select-mechanism.yaml](../configs/model/tuev-select-mechanism.yaml) |
| 双窗口，中性起步 | `pac_patch_len: [50, 1000]` + `pac_scale_init: first` | 0.25 s 和 5 s 两个矩各旋转一遍；`scale_proj` 初始化成“只通过第一个窗口”，所以起点等于单窗口模型 | 同上（T2 臂同时开了宽频对齐） |
| 伪迹混入（artifact mix） | 顶层 `artifact_mix: {root, labels, probability, scale}` | 训练增强，不改模型：每个训练窗口以 `probability` 的概率加上一个来自另一数据集、标签在 `labels` 内的训练窗口，幅度乘 `U(scale)`，起点随机，标签不变。TUSZ 上用的是 TUEV 的 EYEM/ARTF（标签 3、4），概率 0.3，幅度 [0.5, 1.5] | [tusz-select-artifactmix.yaml](../configs/model/tusz-select-artifactmix.yaml)；实现 [data/artifact_mix.py](../paclock_bench/data/artifact_mix.py) |

第二步各臂的结果见 [coupling-selection-20261214.md](../experiments/audits/coupling-selection-20261214.md) 和 [3 实验 H1](3-experiments.md#h1)。

### A6.5 其他前端（不是主模型）

`tokenizer_mode` 还有 `raw`、`hybrid`、`fused`、`duplex`（早期把原始 patch token 和耦合 token 并排或融合的方案），以及独立前端 `cfc`（[frontend/cfc.py](../paclock_bench/models/paclock/frontend/cfc.py)，用双谐波 `CFCOperator` 的整段测量替换参考相位，见 [CFC_OPERATOR.md](CFC_OPERATOR.md) 和 [MODEL.md](MODEL.md)）、`cfc_direct`、`measured_pac`、`copula`、`factorized`。对照模型 WavePatch 用原始波形 patch 加同一个编码器（[wave_patch.py](../paclock_bench/models/wave_patch.py)）。这些方案的取舍见 [4 决策](4-decisions.md)。

<a id="a66"></a>

### A6.6 五频带分词器加两轴编码器（2026-12-30，12-31 停用）

> 12-31 起不再作底子，见 [D-099](4-decisions.md#d099)。下面的说明留给 L12–L22 的结果。

`tokenizer_mode: split`、`split: {arm: unsplit}`、`n_bands: 5`、`patch_len: 50`、`band_pe: index`。代码 [frontend/split.py](../paclock_bench/models/paclock/frontend/split.py)，配置 [TUEV](../configs/couplet/split/tuev-unsplit.yaml)、[IIIC、ISRUC、TUSZ](../configs/couplet/base/)。论文稿的主模型仍是 A2，这一版是 [D-097](4-decisions.md#d097) 起下游实验用的底子，不含旋转，也不含外加耦合。

- **切法。** 每个导联切成五个固定频带（0.5、4、8、13、30、45 Hz；上限在 IIIC 是 40 Hz，ISRUC 是 35 Hz），再按 0.25 s 切段。一个 token 是一个导联、一个频带、一段时间，排成（导联，频带，时间，128 维）。
- **token 里有什么。** 这一段的频带波形（50 点）、标准化的包络（25 点），加上包络在整窗上的对数均值和对数标准差。各过一个按频带分开的线性层，相加。
- **编码器。** 与 A3 相同：先在每个导联、每个频带内沿时间做注意力，再在同一时间片内对全部导联 × 频带做注意力。频带之间只在第二步、同一时间片上见面，跨频带关系在这里学到（[3 实验 L22](3-experiments.md#l22)）。
- **参数。** TUEV、IIIC 1,279,238，其中分词器 65,920；TUSZ 1,278,722；ISRUC 1,262,469。训练配方同 A5。
- **`arm` 的另外两个取值。** `real` 把包络拆成跟着慢波走的和不跟的，`wrong` 用打乱的慢波来拆。三者测试分不开（[L13](3-experiments.md#l13)），所以用最简单的 `unsplit`。

**外加整段耦合。** `model_kwargs.couplet`：增强之前在整窗上测 72 列 PAC、AAC，过线性层加到分类分数，代码 [models/couplet.py](../paclock_bench/models/couplet.py)。默认关闭，已停用（[D-098](4-decisions.md#d098)）。

**错开频带。** 训练入口 [couplet_alignment/train.py](../scripts/experiments/couplet_alignment/train.py) 在编码器前平移 token，有“一起平移”和“错开”两个版本，用来检验跨频带的时间对应，不改模型代码。

## A7 论文与代码的差异

以下为 2026-12-14 的实现核对记录。现稿的方法见第 4 节和附录 A。公式、保护常数（`1e-6`、`1e-8`、`1e-6`）、回退分支、根频段、参数量、增强和训练配方都一致。有三处论文没有写或写法与代码不完全相同，都不影响数值：

1. **编码器块里有一个不起作用的 LayerNorm。** `freq_mixer: none` 时频率子层被跳过，但 `n_freq` 仍然分配，每块 256 个参数，6 块共 1,536 个，计入了 1,224,486 的总数。论文只说“pre-LayerNorm、时间注意力、联合注意力、前馈”。
2. **“慢 → 快”按频段下标定义。** 论文写 `i < j`，并说明训练不强制下截止有序；代码同样只看下标。训练后若频段交叉，下标更小不一定频率更低。目前没有检查过训练后的顺序。
3. **AAC 的保护写法。** 论文写 `max(σ_i, 1e-6)`；代码是把均方钳到 `1e-12` 再开方，数值上等价。

另外，[MODEL.md](MODEL.md) 描述的是 `tokenizer_mode: cfc` 的参考变体，不是主模型；它的“Original CfFT”一行才是本页的主模型。

## A8 分析工具

这些工具都作用在**冻结**的模型上，只拟合读出器或做干预，不改 EEG 模型的权重。

**冻结 ridge 读出（Probe）。** 脚本 [pac_real_eeg_probe.py](../scripts/experiments/pac_real_eeg_probe.py)，核心在 [probing/real_eeg.py](../paclock_bench/probing/real_eeg.py)。目标按 Tang et al.（arXiv:2605.11410v2）附录 A/C/D：三个 Tort MI 特征 δ→β、θ→γ、α→γ，固定频段 [0.5,4)、[4,8)、[8,13)、[13,30)、[30,45) Hz，整段矩形 FFT 滤波，18 个相位箱；每个特征对导联取均值、标准差、中位数、q25、q75、最大值，共 6 个目标。表征取分词器输出和各编码器层输出，对所有非隐藏维取平均。目标用训练集的中位数/IQR 缩放，激活用训练集均值/标准差标准化。ridge 的 α 从 {0.1, 1, 10, 100} 里按验证集选；编码器的层也按验证集、逐特征选峰值层，所以“编码器”不等于最后一层。每个目标的 R² 先截到不小于 0 再平均。对照：打乱训练目标、独立高斯目标。它衡量线性可读性，不代表模型用到了。详见 [PAC_PROBE.md](PAC_PROBE.md)。

**擦除（Erase）。** 脚本 [pac_real_eeg_erase.py](../scripts/experiments/pac_real_eeg_erase.py)。在训练集上拟合三组 PAC 目标的联合读出子空间，然后在推理时从每个 token 里减去**样本平均**在该子空间上的投影（保留 token 之间的差异），原模型和分类头不动。挂载点是分词器输出或一个编码器层（TUEV 用第 4 层，按之前记录的验证集 PAC 分数选）。每次同时跑原始、PAC 擦除、打乱目标擦除和 5 个同秩随机擦除。结果见 [cfc-erase-20261122.md](../experiments/audits/cfc-erase-20261122.md)。

**Closure。** 脚本 [pac_real_eeg_closure.py](../scripts/experiments/pac_real_eeg_closure.py)。只用从原始 EEG 提取的 18 维 PAC 汇总（三对频段 × 6 个导联汇总）训练一个加权 L2 逻辑回归，并用 5 组同维高斯特征作对照。Closure =（PAC 分数 − 随机均分）/（完整模型分数 − 随机均分）。它衡量这些信号统计量单独的预测价值，是原文完整版 Closure 的简化（预先固定三组 PAC，而不是用 Probe 和 Erase 逐项确认的特征集）。结果见 [cfc-pac-closure-20261122.md](../experiments/audits/cfc-pac-closure-20261122.md)。

**特征画像读出（feature profile）。** 脚本 [feature_profile_extract.py](../scripts/experiments/feature_profile_extract.py)、[feature_profile_ridge.py](../scripts/experiments/feature_profile_ridge.py)、[feature_profile_compare.py](../scripts/experiments/feature_profile_compare.py)。把读出目标从 3 个 PAC 特征扩到 Tang 的全部 63 个逐导联描述量（频域 16、时域 10、时频 11、复杂度 7、跨频 5、跨通道 14；每个按导联汇总成均值、标准差、最小、最大、中位数、IQR）。对旋转和不旋转的检查点分别读出，比较 ΔR²，回答“PAC 写进去了、别的没掉”。不确定性用成对块自助：连续 368 个测试窗口为一块，2,000 次重采样。假设和判定规则在提取表征之前写入 [预注册](../experiments/audits/feature-profile-preregistration-20261213.md)，结果见 [feature-profile-tuev-20261213.md](../experiments/audits/feature-profile-tuev-20261213.md)。

**来源归因（source attribution）。** 脚本 [source_attribution.py](../scripts/experiments/source_attribution.py)、[source_attribution_logits.py](../scripts/experiments/source_attribution_logits.py)。把 TUEV 六类按来源分成病理（SPSW、GPED、PLED）、正常（BCKG）、非脑（EYEM、ARTF），逐类回答三个问题：Q1 原始信号里有多少 PAC（相对 BCKG 的中位数比值；一对一 AUC）；Q2 冻结 token 里读得出多少（类内 R²，旋转对不旋转）；Q3 模型是否依赖它（真实耦合对 `sample_shuffle` 换来的耦合、对不旋转检查点的召回和 AUC）。后续加了“同类交换”对照：只在同一类别的窗口之间交换耦合。[计划](../experiments/audits/source-attribution-plan-20261213.md)、[结果](../experiments/audits/tuev-source-attribution-20261213.md)。

<a id="structure-metrics"></a>
### PAC 的强度与结构分别测什么

**MI 有标准定义。P、B、H、R 是本项目借鉴已有方法构造的四个描述量。** 下表区分文献依据、实际代码和需要排除的混淆。文献支持各自的测量思路，各指标的辨别能力及其适用条件需要逐项验证。

| 量 | 依据 | 实际计算与解释边界 |
|---|---|---|
| MI，整窗强度 | [Tort 等，2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2941206/)，三对频带与 18 箱沿用 [Tang 等，附录 A 式 34–35](https://arxiv.org/html/2605.11410v2) | 慢相位分箱后，快包络的箱内均值归一化，与均匀分布计算归一化 KL 散度。须检查周期数、空箱和滤波带宽 |
| P，有效片段数 | [Hill，1973](https://doi.org/10.2307/1934352) 的二阶有效数，[Canolty 等，2006](https://pubmed.ncbi.nlm.nih.gov/16973878/) 的复向量思路及 [van Driel 等，2015](https://doi.org/10.1016/j.jneumeth.2015.07.014) 的去偏思路 | 快包络减全窗均值，乘慢相位单位向量，每 0.25 s 求和得 z。各片段沿全窗合向量的正投影 w 给出 P = (Σw)²/Σw²。调换片段顺序后 P 不变，无法区分连续和间断 |
| B，宽频对齐 | [Kovach 等，2018](https://pubmed.ncbi.nlm.nih.gov/29481965/) 讨论如何辨别瞬态与嵌套 | 7 个子带中保留包络达到各自窗内中位数两倍的子带。相位单位向量求和取模，再按逐时刻正投影加权。活跃带数和方向同时影响 B，只有一带活跃时模长也为 1 |
| H，载波锁定 | [Dellavale 等，2020](https://doi.org/10.1016/j.clinph.2020.04.160) 的时间锁定和 [Giehl 等，2021](https://doi.org/10.1016/j.neuroimage.2020.117648) 的谐波分析提供动机 | 每个完整慢周期在快包络峰值处取快载波相位，求单位向量均值的模。周期数 n 小于 4 时缺失。聚类用 H，规则用 nH²。周期少或彼此相关时阈值不能直接解释为显著性 |
| R，滞后相似度峰值 | 本项目将归一化自相关用于投影前的复数 z，见 [patch_statistics](../scripts/experiments/v6_cluster.py) | 比较相隔 2–8 片的向量，复内积实部求和除以全窗片段总能量，取最大值。20 个相同非零 z 在滞后 2 时得 18/20 = 0.90。高 R 可来自持续相似，也可来自规律重复 |

**整窗 MI、片段向量和模型内部的局部矩有何区别？** [机制脚本](../scripts/experiments/mechanism_indicators.py)中的全窗中心化复向量只保留一阶相位关系。理想情况下，相隔半周的对称双峰能使整窗向量抵消，MI 仍可大于零。全窗合向量接近零时 P、B 的投影方向也不稳定。[A2.3](#local-moment) 中 Couplet 在片段内部中心化。[原重复算子](../paclock_bench/models/paclock/frontend/morphology.py)还比较了 120 对频带的局部模式，其合成成绩不能移用到单对 δ→β 的 R。

**旧规则的适用范围。** [G2](3-experiments.md#g2) 仅对 MI 达到训练集第 90 百分位的窗口–导联–频带对应用联合规则。瞬态 T 要求 P ≤ 6、B ≥ 1.2。波形 W 要求 P ≥ 10、nH² ≥ 4.6。嵌套候选 N 要求 P ≥ 10、nH² ≤ 3.0、B ≤ 0.6。其余未归类。阈值来自[合成校准](../experiments/audits/mechanism-grid-plan-20261214.md)。θ→γ 和 α→γ 上 W 的检出较差。R 后来才加入 [J4 聚类](3-experiments.md#j4)，没有参与上述规则。

**[四项为什么可以分开测](../experiments/audits/pbhr-geometry-20261220/proof.md)。** P 衡量正贡献的等效片段数。控制活跃带数后，B 反映同一时点跨频带的相位一致性。H 反映跨周期的载波相位一致性，给定周期数可换算为[成对一致性](https://pubmed.ncbi.nlm.nih.gov/20114076/)。R 对应七次平移中最小的归一化平方误差。5 秒和 10 秒的构造证明，即使功率谱、18 箱均值和片段包络均值固定，四项仍可以各自变化。固定全部四项也可能遗漏非峰值间隔上的差异。

**[L2 校准](../experiments/audits/cfc-structure-20261219/calibration.md)限定了这些量的解释。** 一阶相位方向会在对称双峰中相消，旧 N 命中率不能估计生理嵌套比例。P 对同组片段的排列不敏感，B 会受活跃带数影响，H 要检查可用周期数，R 对连续增强也会响应。保留四项连续值和旧规则的历史记录。

**全窗探针。** [L2](3-experiments.md#l2) 沿用六库频谱 F 的 96 维输入，三对整窗 MI 再加 18 维。每个 δ→β 结构量跨导联取六项统计。训练集按导联窗中位数填补缺失。138 维完整输入对照同维四个 β 子带功率或两条包络各自的变异系数和一阶相关。另测两对整窗有符号 AAC、同步与错位包络相关、θ 与 δ 的 2∶1 相位锁定。[特征代码](../scripts/experiments/cfc_structure_features.py) · [拟合与计分](../scripts/experiments/cfc_structure_probe.py)

**算子本身的合成测量。** 原始滤波器组和局部矩在已知耦合的合成信号上的恢复能力：[pac-measurement/](../experiments/audits/pac-measurement/README.md)。独立的双谐波 `CFCOperator` 的验证记录在 [CFC_OPERATOR.md](CFC_OPERATOR.md)。

## A9 形态算子（未通过分级检验，不属于模型）

> **状态（2026-12-15，[D-079](4-decisions.md)）：两个算子都没有通过分级检验，不属于 Couplet。** Couplet 只有 A2–A3。结果见 [3 实验 H3](3-experiments.md#h3) 和 [报告](../experiments/audits/morphology-operators-20261215.md)。
>
> - **一致性算子（A9.1）：** 合成检验没有通过（AUC 0.443 和 0.531，判据 0.90），没有实现进模型。原因是慢频段滤波器重叠；复数形状码 `s_j` 没有单独测过。
> - **重复算子（A9.2）：** 合成检验通过（0.950、0.980）；相对加了打乱描述量的表示，TUEV −0.0064、IIIC +0.0015。直接对比冻结表示，TUEV −0.0036、IIIC +0.0012，IIIC 冻结附加训练验证 κ 最好 0.5386、参照 0.5388，没有通过。已作为默认关闭的选项实现（`repetition: none | add | scrambled`，`repetition_max_lag` 默认 8）；实现里滞后上限是 8，写入用 τ = ±1…±8 共 32 个实数。
>
> 下面是检验前写下的定义（[D-078](4-decisions.md)），留作记录。其中“待定”“待冻结”是当时的写法；A9.3 的验证方案已由分级检验代替。

出发点是 [机制图](../experiments/audits/tuev-mechanism-grid-20261214.md) 的结果：TUEV 的耦合是尖锐事件处的跨频段相位对齐，集中在周期性放电。A6.4 的“宽频对齐”标量只留了对齐的强度，[冻结附加试验](../experiments/audits/frozen-addon-20261215.md) 里它和功率对照没有差别（κ 0.6758 对 0.6759）。所以两个算子都保留相位。

**共用的量。** 对每个导联、每个 0.25 s patch `p`、每对频段 `i < j`，沿用 A2.3 的局部矩 `Z_ij^(p)`，按 A6.4“宽频对齐”的同一归一化除以目标频段包络在该 patch 内的标准差：

```
Z~_ij^(p) = Z_ij^(p) / max( std_p(A_j), ε )        复数；模长在 [0, 1]（代码里 `_broadband_alignment()` 的 `c_ij` 就是它的模长），辐角是偏好相位
```

`Z_ij` 的辐角是“频段 j 幅度高的时候，频段 i 处在什么相位”，是绝对量，没有任意相位参考。一个对称的尖峰在所有更慢频段上都落在同一相位；极性相反或波形不对称时，这个共同相位随之改变。所以各 `i` 的辐角可以直接相加和比较。

### A9.1 多频段相位一致性（形状码）

目的：把“一个 patch 上所有频段的相位怎样对齐”作为复数写进 token。

```
s_j^(p) = ( Z~_0j^(p), …, Z~_(j−1)j^(p) )                    形状码：目标频段 j 的一行，j 个复数
κ_j^(p) = Σ_{i<j} Z~_ij^(p) / max( Σ_{i<j} |Z~_ij^(p)|, ε )    一致性：复数，|κ_j| ∈ [0, 1]
```

- `|κ_j|` 只有在很多更慢频段以**同一个**偏好相位与 j 耦合时才接近 1（尖锐事件）；只有一对频段耦合（嵌套）或各对相位不一致时它小。`arg κ_j` 编码事件的形状（极性、不对称）。
- A6.4 的宽频对齐标量是 `mean |Z~_ij|`，即这个量丢掉相位之后的版本。
- 写入：把 `s_j` 补零到 16 个复数，和 `κ_j` 一起展开成实部、虚部（34 维），过一个零初始化的线性层加到频段 j 的 token 上（旋转之后、位置嵌入之前）。不回传梯度到 `Z`。根频段 `j = 0` 没有更慢的频段，不加。
- 与 `relation_injection: add` 的区别：那一项注入的是行归一化的 `α·η`，并且要求不旋转；这里保留旋转，用逐对归一化的 `Z~`，并加入跨频段的合量 `κ_j`。
- 对照：相位打乱版。每个 `Z~_ij` 保留模长，辐角换成独立的均匀随机相位（每次前向重抽），其余完全相同。

### A9.2 重复算子

目的：识别“同一种跨频相位模式在几秒内反复出现”，即周期性放电（GPED、PLED）。机制图里病理耦合单元的 83.5% 不属于三行，特征正是重复、宽频对齐、每次波形略有不同。

```
v^(p)   = ( Z~_ij^(p) )_{i<j} ∈ C^120                         一个 patch 的跨频相位模式（全部 120 对）
r^(p)(τ) = ⟨ v^(p), v^(p+τ) ⟩ / ( ‖v^(p)‖ · ‖v^(p+τ)‖ + ε )    复数相似度，τ = ±1, …, ±T
```

- `⟨·,·⟩` 是 Hermitian 内积。同一种相位模式在滞后 τ 处再次出现时，`r(τ)` 接近实数 1；只有强度相似而相位模式不同时模长小。孤立的瞬态在任何滞后上都没有峰；周期为 τ₀ 的放电在 τ₀ 及其倍数处有峰。
- `T` 取覆盖几秒的 patch 数（待定；TUEV 的 5 s 窗口共 20 个 patch，上限是窗内可用的滞后）。超出窗口边界的滞后置 0。
- 写入：每个导联、每个 patch 的滞后谱 `( r(τ) )_τ` 展开成实部、虚部（4T 维），过零初始化的线性层，加到该导联该 patch 的全部频段 token 上。不回传梯度到 `Z`。
- 对照：相位打乱版。每个 patch 的 `v` 保留各项模长、辐角独立随机化后再算 `r`。这样强度模式的重复还在，相位模式的重复没有了。

### A9.3 验证

- 一次只加一个算子（D-068），各配一个相位打乱对照，其余配置与参照模型相同。
- 数据集：标签按形态定义的 TUEV、IIIC、TUSZ。
- 事先写下的预测（待冻结）：算子高于自己的相位打乱对照；重复算子的增益集中在 GPED、PLED。
- 结果出来之前，论文和文档里只写定义，不写效果。


<a id="a10"></a>

## A10 耦合 token（初稿，2026-12-31，已训练）

[D-099](4-decisions.md#d099) 的方案：普通 Transformer，CFC 只在分词器里。本节写的是第一版，训练时叫 share，频带上限改为 40 Hz。结果见 [L23](3-experiments.md#l23)：分词器有用，但涨幅主要来自单频带起伏。同一个普通 Transformer 上还试过旋转（[L25](3-experiments.md#l25)）和 MOSAIC 式 token（[L26](3-experiments.md#l26)），都没过。最终方法还没定，论文稿里的模型仍是 A1–A8 的旋转模型。

**一个 token 是一个导联的一秒。** 五个频带的内容和这一秒的耦合都在里面，没有单独的频带轴。TUEV 每窗 16 × 5 = 80 个，IIIC 16 × 10 = 160 个。

```
token(c, p) = 五个频带这一秒的波形和强弱，过线性层  +  12 个耦合数，过线性层
```

**12 个耦合数怎么来。** 五个频带 0.5、4、8、13、30、45 Hz，只用六对不相邻的慢快频带，每对一个 PAC、一个 AAC。以慢带 i、快带 j 为例，都在整窗上算：

1. 滤波得到慢带的相位 `u_i(t)` 和两个频带的强弱 `A_i(t)`、`A_j(t)`。强弱减均值、除标准差，记作 `a_i`、`a_j`；`u_i` 同样去均值、归一。
2. PAC：`c(t) = u_i(t) · a_j(t)`，整窗平均得到复数 `Z`。`|Z|` 是耦合强度，方向是快波偏好的慢波相位。
3. 把 `c(t)` 转到这个偏好相位上，再按秒平均：`q(p) = 第 p 秒内 Re[c(t) · conj(Z) / |Z|] 的平均`。
4. AAC：`r(p) = 第 p 秒内 a_i(t) · a_j(t) 的平均`。

**为什么这样写。** 每一秒的数是它对整窗耦合的贡献，所有秒平均起来正好等于整窗的耦合强度。整窗才测得准，按秒才放得进 token，这个写法两头都占。它也不受信号大小影响：强弱已经标准化，功率不会混进来。

| 从评测得到的结论 | 写进算子的哪里 |
|---|---|
| 只有 PAC 和 AAC 有用（[L3](3-experiments.md#l3)） | 每对频带各一个，没有别的关系 |
| 0.25 秒测不准，打乱后一样好用（[L4](3-experiments.md#l4)） | 相位、强弱和偏好相位都在整窗上定 |
| 换成占比就变差（[L4](3-experiments.md#l4)） | 不按行归一，保留强度 |
| 相邻频带会漏出假耦合（[L3](3-experiments.md#l3)） | 只用不相邻的六对 |

**对照。** 打乱：同一窗里把快带的强弱剪段重排，其余不变，参数和维数都相同。不加：12 个数置零。

**合成信号检查**（[脚本](../scripts/experiments/coupling_token_check.py)，200 个 10 秒窗，δ–β）。有耦合 0.60，没有 0.07，打乱 0.19。只有前五秒有耦合时，前五秒 0.76，后五秒 0.00。信号放大 7.3 倍，数值不变。

**和旧算子的差别。** A2 在 0.25 秒里测、只有 PAC、按行除掉强度、用旋转写进 token。这里不旋转。

---

# B 数据

## B1 数据集总表

六个临床数据集构成主实验（论文附录 D 表 `tab:app-datasets`）。划分数量同时见 [comparability.md](../papers/icml2027/evidence/comparability.md) 末尾的 manifest 表。

| 数据集 | 任务 | 导联 | 窗长 | 采样率 | 训练 / 验证 / 测试 | 主指标 | 在论文中的位置 |
|---|---|---:|---:|---:|---|---|---|
| TUEV v2.0.1 | 6 类事件 | 16 双极 | 5 s | 200 Hz | 68,445 / 15,487 / 29,421 | Cohen's κ | 主表，对原文数字 |
| TUAB v3.0.1 | 正常 / 异常 | 16 双极 | 10 s | 200 Hz | 297,103 / 75,407 / 36,945 | AUROC | 主表，对原文数字 |
| ISRUC Subgroup I | 5 类睡眠分期 | 6 | 30 s | 200 Hz | 69,420 / 9,360 / 8,700（epoch） | κ | 主表，对原文数字 |
| TUSZ v2.0.6 | 发作检测 | 16 双极 | 10 s | 200 Hz | 326,668 / 156,395 / 46,091 | 梯形 PR-AUC | 同流程对比 |
| IIIC | 6 类 ICU 有害脑活动 | 16 双极 | 10 s | 200 Hz | 73,637 / 15,778 / 15,780 | κ | 同流程对比 |
| CHB-MIT（富集窗口） | 发作检测 | 16 双极 | 10 s | 200 Hz（原 256） | 316,205 / 21,184 / 17,386 | 梯形 PR-AUC | 同流程对比 |

共享缓存的格式：`{train,val,test}_signals.npy`、对应标签和 `manifest.json`；`ACCEPTED.json` 绑定 manifest 和数组清单。**目录名不代表协议**，以 manifest 的 `protocol` 字段为准（[DATA.md](DATA.md)）。

仓库里能直接看到的 manifest 只有 [data_reference/tuab.json](../data_reference/tuab.json) 和 [data_reference/chbmit.json](../data_reference/chbmit.json)。其余四个保留在本机 `.local/legacy/reviews/preprocessing-cbramod-20261002/<dataset>-manifest.json`（ISRUC 在 `.local/workspace/maintenance/cell-audit-tracker-20261022/artifacts/datasets/isruc/manifest.json`），不在 GitHub 上；它们的 SHA-256 和创建时间列在 [comparability.md](../papers/icml2027/evidence/comparability.md)。下文的受试者数和类别计数抄自这些 manifest 的 `splits` 字段。

## B2 逐个数据集

预处理的共同规则（[preprocessing/common.py](../preprocessing/common.py)）：先在原采样率上滤波，再重采样（polyphase）；带通是 4 阶 Butterworth 零相位（`sosfiltfilt`）；陷波是 Q = 30 的零相位 IIR；TUH 系列统一成 16 导联 TCP 双极（[configs/datasets/_shared.yaml](../configs/datasets/_shared.yaml)，顺序 FP1-F7 … P4-O2）。

### TUEV

| 项 | 内容 |
|---|---|
| 任务与标签 | 6 类事件，原始编码 1..6 → 0..5：SPSW、GPED、PLED、EYEM、ARTF、BCKG |
| 来源 | TUH EEG Events v2.0.1；配置 [tuev.yaml](../configs/datasets/tuev.yaml)，读取器 [preprocessing/tuev.py](../preprocessing/tuev.py) |
| 为什么选 | 一个窗口一个标签，标签本身就是来源：三类病理放电（周期性放电、棘慢波）、两类非脑（眼动、伪迹）、一类背景。是唯一能逐类拆开“病理 / 正常 / 非脑”PAC 的数据集，来源图和机制图都在它上面做。有公开协议，可以对原文数字 |
| 划分 | 官方 train 目录按受试者 ID 排序后 80/20 分训练和验证（不按类分层）；官方 eval 作测试。受试者 232 / 58 / 80，记录 297 / 62 / 159 |
| 窗口 | 以事件为中心：标注前 2 s + 约 1 s 标注 + 后 2 s = 5 s；跨记录边界时循环取样，不丢弃。不是滑窗 |
| 滤波 | 0.3–75 Hz 带通，60 Hz 陷波，重采样到 200 Hz |
| 单位 | µV / 100（`div100`） |
| 类别计数（SPSW, GPED, PLED, EYEM, ARTF, BCKG） | 训练 526 / 10,963 / 5,515 / 984 / 10,553 / 39,904；验证 119 / 291 / 669 / 86 / 500 / 13,822；测试 567 / 4,677 / 1,998 / 329 / 2,204 / 19,646 |
| 协议变体 | **shared16**（上面这套，本线全部结果用它）；**native23**：23 个单极导联、另一批受试者，只用于 LaBraM / EEGPT 原生复现，不能和 shared16 放在同一张测试对比里。BIOT 复现用的是另一份缓存，训练 / 验证为 67,515 / 16,417，Q95 归一化 |
| 与原文的差别 | 我们共 113,353 个窗口，CBraMod 等原文写 112,491，各篇都没有给每个划分的数量 |

类别极不平衡（测试集 BCKG 占 19,646 / 29,421，SPSW 只有 567）。不做类别加权（配置里 `class_weight: null`，注明“逆频率加权已撤回”）。

### TUAB

| 项 | 内容 |
|---|---|
| 任务 | 正常 / 异常二分类（记录级标签，切成窗口） |
| 来源 | TUH Abnormal v3.0.1；[tuab.yaml](../configs/datasets/tuab.yaml)，manifest [data_reference/tuab.json](../data_reference/tuab.json) |
| 为什么选 | 有公开协议；异常主要表现为频谱变慢，预期跨频结构贡献小，作为对照任务 |
| 划分 | 官方 train 里正常、异常两类分别按受试者排序 80/20；官方 eval 作测试。受试者 1,655 / 424 / 253 |
| 窗口 | 10 s 不重叠，丢尾 |
| 滤波与单位 | 0.3–75 Hz，60 Hz 陷波，200 Hz，µV / 100 |
| 类别计数（正常, 异常） | 训练 147,894 / 149,209；验证 35,815 / 39,592；测试 19,907 / 17,038 |
| 注意 | 按类分别划分导致 3 个受试者同时出现在训练和验证里（manifest 的 `qc.subject_overlap`）；测试集与两者不相交。[DATA.md](DATA.md) 记录了一个修正版构建（`preprocessing.rebuild_clinical --dataset tuab`，每个病人只分到一边），论文用的是上面这份 |

### ISRUC

| 项 | 内容 |
|---|---|
| 任务与标签 | 5 类睡眠分期，文件编码 0,1,2,3,5 → W、N1、N2、N3、REM |
| 来源 | ISRUC-Sleep Subgroup I；[isruc.yaml](../configs/datasets/isruc.yaml)，[preprocessing/isruc.py](../preprocessing/isruc.py) |
| 为什么选 | 睡眠是文献里节律嵌套（慢波–纺锤波）最明确的场景，是“嵌套型”候选；有公开协议 |
| 划分 | 受试者 1–80 / 81–90 / 91–100。训练集因缺导联排除 8 号和 40 号，实际 78 / 10 / 10 人 |
| 窗口 | 30 s epoch；缓存按 20 个连续 epoch 存成序列（3,471 / 468 / 435 条），每人不足 20 的尾部丢弃。CfFT 用 `flatten_sequences: true` 逐 epoch 独立分类 |
| 导联 | 6 个：F3-A2、C3-A2、O1-A2、F4-A1、C4-A1、O2-A1 |
| 滤波与单位 | 0.3–35 Hz，50 Hz 陷波，原始即 200 Hz，µV / 100 |
| 类别计数（W, N1, N2, N3, REM） | 训练 16,493 / 9,147 / 21,310 / 13,234 / 9,236；验证 2,072 / 1,015 / 3,226 / 1,980 / 1,067；测试 1,348 / 1,031 / 3,120 / 1,808 / 1,393 |
| 与原文的差别 | 共 87,480 个 epoch，原文 89,240。CBraMod、REVE、CSBrain 用 20-epoch 序列编码器（10 分钟上下文），CfFT 没有这段上下文 |

### TUSZ

| 项 | 内容 |
|---|---|
| 任务 | 发作检测二分类；窗口与任一发作区间有重叠即为阳性（`overlap_gt_zero`，半开区间） |
| 来源 | TUH Seizure v2.0.6；[tusz.yaml](../configs/datasets/tusz.yaml)，[preprocessing/tusz.py](../preprocessing/tusz.py) |
| 为什么选 | 大规模发作检测；任务是“发作对其他一切”，眼动和伪迹带来的耦合是潜在捷径，第二步实验用它测对非脑耦合的稳健性 |
| 划分 | 官方目录 train / dev / eval。受试者 579 / 53 / 43，两两不相交 |
| 窗口 | 10 s 不重叠，丢尾；缺任一所需导联的记录整条排除（415 条） |
| 滤波与单位 | 0.3–75 Hz，60 Hz 陷波，200 Hz，µV / 100 |
| 类别计数（阴, 阳） | 训练 313,196 / 13,472；验证 153,259 / 3,136；测试 43,364 / 2,727 |
| 阳性率 | 训练 4.12%，验证 2.01%，测试 5.92%。不对阴性降采样 |
| 协议变体 | LaBraM 复现用 23 单极导联的另一份缓存（测试 42,960 个窗口），只单独列出，不进排名。曾发现 AMD 与 Torch 两份 TUSZ 缓存测试形状和计数相同但信号哈希不同；本线结果来自 AMD 那份（[comparability.md](../papers/icml2027/evidence/comparability.md)） |

TUSZ 与 TUEV 的预处理配置在导联、采样率、带通、陷波和幅度归一化上相同，所以可以把 TUEV 的伪迹窗口加到 TUSZ 窗口上（A6.4 的 `artifact_mix`）。两者都来自 TUH，受试者可能重叠，没有检查。

### IIIC

**患者归属已还原（2026-12-31）。** 处理后的数组不带患者号。用官方发布的窗口编号和 `preprocessing/iiic.py` 自己的划分函数重建，89,415 个训练和验证标签逐一相同，患者名单与清单一致，抽查 48 个原始窗口波形相同。训练 862 位、验证 545 位患者。此前当作独立单位的 368 行块并不独立，862 位里有 827 位跨多个块。以后 IIIC 的分组和区间一律按患者，旧的按块区间偏窄。患者表只在私有环境，不进 Git。

**两处数据特点。** 训练集有 813 个全零窗。在跨库用的三类 42,751 窗里，约 24% 有导联几乎等于同链另外三条的均值，或有整链为零，像是坏导联的替代；约 30% 的窗口左右两条路径的电压差对不上，其中 2,547 窗原因未明。这些都在官方发布的成品数组里就有，不是本仓库的处理。依赖左右或单个导联的分析要单独报剔除这些窗口后的结果。

| 项 | 内容 |
|---|---|
| 任务 | ICU 有害脑活动 6 分类（发作、周期性放电、节律性 δ 活动等发作–间期连续体模式）。保留专家投票最高且无并列的类别，不要求得票过半 |
| 来源 | BDSP SPaRCNet 预处理发布版；[iiic.yaml](../configs/datasets/iiic.yaml)，[preprocessing/iiic.py](../preprocessing/iiic.py) |
| 为什么选 | 四类标签同时标出波形类别和空间分布，可在相同分布内比较周期性放电与节律性 δ 活动 |
| 划分 | 按病人 70 / 15 / 15，**并使各划分的类别比例一致**（贪心分配，不用随机数）。按 ID 排序直接切会让训练集 44% 是第 1 类而测试集只有 8%。发布版自带的测试集没有公开标签，不能用。受试者 862 / 545 / 540 |
| 窗口与导联 | 发布版已切好 10 s、16 导联双极（顺序经对照作者 `runSPaRCNet.py` 确认与本项目一致）、200 Hz |
| 滤波与单位 | 发布版已做 0.5–40 Hz 带通和 60 Hz 陷波；我们只除以 100 |
| 额外处理 | 按样本 key 去重（134,450 行只有 111,095 个不同 key） |
| 类别计数（Other / SZ / LPD / GPD / LRDA / GRDA） | 训练 13,536 / 14,426 / 10,460 / 11,212 / 11,236 / 12,767；验证 2,901 / 3,092 / 2,240 / 2,402 / 2,407 / 2,736；测试 2,900 / 3,091 / 2,244 / 2,402 / 2,407 / 2,736 |
| 注意 | 上限 40 Hz，分词器最高的几个频段（初始中心 47 Hz、65 Hz）基本没有信号。没有逐记录的原始 EDF 哈希 |

**四类标签的读法。** [标签核查](../experiments/audits/v6-iiic.md)确认 LPD、GPD 为周期性放电，LRDA、GRDA 为节律性 δ 活动。L 表示偏侧，G 表示广泛。空间分布与 TUEV 的病理、背景、非脑分组回答不同问题。按其中一项分组也无法控制患者构成或各导联功率。 [K1](3-experiments.md#k1) 只用训练和验证划分。当前缓存保留了划分的受试者名单，无法从名单核验每个窗口对应哪位患者。配对区间沿原始窗口顺序分块。

[预处理](../preprocessing/iiic.py)按样本 key 去重、排除最高票并列，再按患者划分。`manifest.json` 只列出每个划分的患者集合。患者级重采样需要另行核对逐窗对应关系，不能按名单顺序给数组分配患者。

### CHB-MIT

| 项 | 内容 |
|---|---|
| 任务 | 发作检测二分类，重叠即阳性 |
| 来源 | PhysioNet CHB-MIT；[chbmit.yaml](../configs/datasets/chbmit.yaml)，[preprocessing/chbmit.py](../preprocessing/chbmit.py)，manifest [data_reference/chbmit.json](../data_reference/chbmit.json) |
| 为什么选 | 儿科头皮 EEG 的发作检测，是旋转**降低**分数的任务（见 [3 实验](3-experiments.md)），用来说明临床效果取决于任务 |
| 划分 | 训练 chb01–chb19 和 chb21（chb21 与 chb01 是同一人，放在同一侧），验证 chb20、chb22，测试 chb23、chb24。测试只有两个人 |
| 窗口与导联 | 10 s 不重叠；16 导联双极，用现代命名 T7/T8/P7/P8；256 Hz 重采样到 200 Hz |
| 滤波 | **不滤波**，只重采样（manifest 的 `qc.filtering`） |
| 归一化 | Q95：每个窗口、每个导联除以 \|x\| 的 95 分位数 |

两个协议变体，分数**不能互相比较**（[CHBMIT_SCORE_AUDIT.md](CHBMIT_SCORE_AUDIT.md)、[DATA.md](DATA.md)）：

| 变体 | 训练 | 验证（阳性） | 测试（阳性） | 说明 |
|---|---|---|---|---|
| 富集窗口（enriched，历史协议） | 316,205（2,883） | 21,184（150） | 17,386（276） | 在每次发作周围（起点前 1 s 到终点后 1 s）额外加 10 s 窗、5 s 步长的窗口，全部标为阳性，三个划分都加。验证 / 测试分别多出 90 / 162 个以发作为中心的阳性窗口 |
| 自然网格（natural grid，修正协议） | 316,205（2,883） | 21,094（60） | 17,224（114） | 发作增强只留在训练集；验证和测试是规则的 10 s 网格。被去掉的窗口全部是阳性 |

- 论文、同流程对比表和本线的两轴结果用**富集窗口**（2026-11-04 选定），因为已有的基线结果都在这批窗口上。富集窗口上的 PR-AUC 不代表自然患病率下的表现。
- 自然网格上目前只有检查点的重评分，没有在修正协议下完整训练并按修正验证集选模型的结果。
- 早期审计（Erase、Closure、检查点对比）里的 CfFT CHB-MIT 行用的是**三轴**检查点和自然网格，不是本线的两轴模型；两轴模型在富集窗口上的读出见 [2026-12-04 审计](../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md)。

### 只在扩展实验里出现的数据集

论文附录的窗口扫描（`pac_patch_len` 50 对 200）另外用了 TUAR、Sleep-EDF、ADFD、CAUEEG、TUEP，各一次训练。配置在 [configs/datasets/](../configs/datasets/)。

| 数据集 | 任务 | 要点 |
|---|---|---|
| Sleep-EDF（cassette） | 5 类睡眠分期 | 2 导联（Fpz-Cz、Pz-Oz），100 Hz，0.3–35 Hz，不陷波，30 s；按训练集受试者的均值/标准差归一化；滤波器组上限随 Nyquist 降到 49 Hz |
| ADFD | 3 分类（阿尔茨海默 / 额颞叶痴呆 / 对照） | 来自 Medformer 的预处理数据，19 导联，256 → 200 Hz，0.3–75 Hz，50 Hz 陷波，10 s，µV / 100；验收不保证完整的原始 EDF 溯源 |
| TUAR、TUEP、CAUEEG | 伪迹分类、癫痫诊断、痴呆分类 | 存储副本与对比输入分开管理，旧副本不自动算作已验收版本（[DATA.md](DATA.md)） |

台账里还有 Siena、Mumtaz、EEGMAT、APAVA、FACED、BCI-IV-2a、PhysioNet-MI 等数据集的历史记录（[experiments/datasets/](../experiments/datasets/)），多数来自 8–9 月的早期模型版本，不是当前两轴主模型的结果。

## B3 单位与归一化

- TUH 系列、ISRUC、IIIC、ADFD 存的是 µV / 100；CHB-MIT 存的是 Q95 归一化后的值，并另存 float64 的反 Q95 分母。
- 某个基线的加载器需要物理 µV 时，用保存的分母还原，不能随便乘一个系数。
- 某个引擎自己会除以 100 时，要先把缓存还原成物理单位，避免除两次。
- 16 个双极差分不能唯一还原出 23 个单极信号，shared16 和 native23 的结果必须分开列。
- 各基线的单位衔接见 [UPSTREAM.md](UPSTREAM.md)。

## B4 基线

### 比较了哪些模型

- **有监督小模型**：EEGNet、EEGConformer、SPaRCNet、ContraWR、CNN-Transformer、FFCL、ST-Transformer。
- **预训练模型**：BIOT、LaBraM、CBraMod、EEGPT、CSBrain、REVE、TFM-Tokenizer。

### 两种比较方式

**1. 对作者报告的数字（TUEV、TUAB、ISRUC）。** 这三个数据集有公开协议，我们的预处理按 CBraMod 的写法。数字在 2026-12-05 由三个查找任务当天打开原文逐表抄录，出处和完整表格见 [published-baselines.md](../papers/icml2027/evidence/published-baselines.md)：BIOT（NeurIPS 2023 表 2、5、6）、LaBraM（arXiv:2405.18765v1）、EEGPT（NeurIPS 2024）、CBraMod（arXiv:2412.07236v6）、CSBrain（arXiv:2506.23075v1）、REVE（arXiv:2510.21585v1）、TFM-Tokenizer（arXiv:2502.16060v5）。

**2. 同流程复现（TUSZ、IIIC、CHB-MIT 富集窗口）。** 这三个数据集没有可比的已发表数字，只能在我们自己的共享缓存上比。基线取同一训练配方下 seeds 0、1、2 的均值 ± 样本标准差；scratch 和预训练都合格时取测试均值更高的那个。逐格的合格条件和限定见 [comparability.md](../papers/icml2027/evidence/comparability.md)，表格数据在 [main-table.csv](../papers/icml2027/evidence/main-table.csv)。

### 基线行来自两代代码

（[upstream/README.md](../upstream/README.md)，台账里用 `source_ref` 区分）

| 代 | 行 | 代码 |
|---|---|---|
| 2026 年 8–9 月 campaign | 绝大多数基线行，包括比较中用到的所有“最强基线均值” | 项目自己的训练器 + 每个模型一个适配器；2026-10-22 从 `main` 移除，最后版本在提交 `8f00224`。适配器当时没有记录作者代码的提交号（CSBrain 除外） |
| 2026 年 10 月原生重建 | run 名带 `rebuild20261021`、`native20261025`、`official_20261022` 等 | 作者自己的入口，经 [scripts/rebuild/](../scripts/rebuild/) 启动；作者仓库和提交号钉在 [upstream/sources.json](../upstream/sources.json)，逐个模型的改动见 [UPSTREAM.md](UPSTREAM.md) |

FFCL、SPaRCNet、ContraWR、CNN-Transformer、ST-Transformer 是 BIOT 仓库里的实现，不是各自原作者实验的独立复现。

### 可比性注意事项

- **领域惯例本身就不严格。** LaBraM、EEGPT、CBraMod、CSBrain、REVE 的基线行大多照抄更早的论文，预处理并不相同（BIOT 不滤波、16 导联；LaBraM 23 导联、0.1–75 Hz）。CSBrain 表 19 列的 CBraMod TUAB AUROC 是 0.8606，CBraMod 原文表 14 是 0.9227。
- **我们的复现与原文有差距。** ISRUC 上三个两边都有数字的模型（BIOT、LaBraM-Base、CBraMod）复现值都高于原文；TUEV 和 TUAB 上 CBraMod、LaBraM 低于原文，REVE 在 TUAB 上低于原文（[published-baselines.md](../papers/icml2027/evidence/published-baselines.md) 末表）。
- **TUEV**：窗口总数不同（113,353 对 112,491）。主表的 CfFT 是 seed 2 单次结果（用户 2026-12-06 决定），不是均值；三个 seed 列在论文附录。
- **ISRUC**：最强基线 CBraMod 有 20-epoch 的序列上下文，CfFT 没有；我们少两个训练受试者。
- **CHB-MIT**：与已发表数字不可比。原文沿用 BIOT 的脚本，常规窗口只有发作起点或终点落在窗内才算阳性；我们是任何重叠都算，划分也不同。
- **TUSZ**：CfFT 用 2 万个验证窗口选模型，FFCL 用全部 156,395 个；优化器、学习率、增强、早停都不同。差距是描述性的，不能归因于模型本身。
- **输入处理因模型而异**：BIOT 和 TFM 在共享缓存上再做一次 Q95；campaign 版 EEGPT 减导联平均、插值、投影到 19 个虚拟导联；REVE 用自己的坐标约定；LaBraM 的 IIIC 配置可能把已是 µV/100 的数组又除了一次 100。
- **输入字节没有逐次绑定**：历史运行只记录了类别计数和 manifest 时间戳，没有记录读入数组的哈希。计数和时间戳一致是关联证据，不是字节级证明。
- 硬件：旧记录多在 AMD，新实验在 NVIDIA。新实验直接和已有记录比，记录里照实写硬件。

## B5 六个主数据集与历史候选

<a id="cohort-pool"></a>
### 扩大后的候选池与打分（2026-12-21）

普查 123 个候选，21 个队列用同一套协议打分，规则先写后跑。[排序表与建议名单](../experiments/audits/cfc-atlas-20261221/analysis-report.md#6-候选数据集) · [规则与事先预测](../experiments/audits/cfc-atlas-20261221/selection.md)。新整理的队列按患者留出 30% 测试（TUSZ 类型与 TUEP 沿用原划分），尚未读过，代码在 `scripts/experiments/cfc_atlas_cohorts*.py`。

<a id="cohort-selection"></a>
### 选库依据与实测（2026-12-19）

[六库选库检验](../experiments/audits/cfc-structure-20261219/selection.json)中，训练集 δ→β MI 绝对对数比与同一对 MI 在验证集的 AUROC 增量秩相关为 −0.029，逐库剔除后为 −0.300 至 +0.700。保留原六库，按问题分工。五库恢复了验证和测试逐窗患者归属，IIIC 只能按块评估。Siena 完成跨中心复核。[队列、标注与患者证据](../experiments/audits/cfc-structure-20261219/cohort.md)

#### 设计依据

**先按任务、公开使用记录、标签和患者划分选候选，再在开发数据上检验跨频特征的价值。** [TUH](https://isip.piconepress.com/projects/nedc/html/tuh_eeg/) 的 TUEV 有 BCKG 标签。[IIIC](https://www.bdsp.io/content/bdsp-sparcnet/1.1/) 的 Other 表示五种指定模式均未出现。清醒、非发作、正常记录也各有含义。比值只在库内解释。

- **库内富集。** 每窗先跨导联平均 MI，再求目标组中位数与参照组中位数之比。固定频带、窗长和标签，同时列出两组中位数、差值、有效患者数与患者重采样区间。参照接近零时不按比值判断。TUEV [波形等权](../experiments/audits/v6-atlas-coblock.md)使周期放电比值从 3.117 降至 1.999。
- **验证选库规则。** 对同一频带、同一标签对，在训练患者上估计富集，先记录预测，再在不相交的验证患者上测该特征相对频谱的增量。另报全任务成绩。例见[六库图谱](../experiments/audits/v6-atlas.md)，TUSZ 的 δ→β 发作比为 0.935，三对 MI 合用时测试 PR-AUC 仍增 0.0170。单对强度不能替代联合预测。可先检验训练集比值偏离 1 的幅度（对数比绝对值）与验证增量的秩相关，逐库留出检查方向。六库数量少且测试结果已知，分析仅作探索，保留全部队列及无增益结果。
- **扩展候选的依据。** 本轮核查了 [Siena](https://doi.org/10.13026/5d4a-j060) 的患者、导联映射和自然时间窗。[SzCORE](https://epilepsybenchmarks.com/contribute/) 与 [Tang 等](https://arxiv.org/html/2605.11410v2) 均使用过。14 位患者可作小规模跨中心发作迁移检验，不能验证周期性放电。其 [73 条历史记录](../experiments/datasets/siena.md) 在台账中均为 `protocol_not_bound`，本轮单列新协议，在 TUSZ 锁定模型和映射。缺少 [HMS](https://www.kaggle.com/competitions/hms-harmful-brain-activity-classification/data) 与 IIIC 的患者对应表，无法核实两者的独立性，暂不计为外部复现。

### 原六库的研究动机

以下是选择任务时的[研究假设](../papers/icml2027/evidence/pac-origins-20261213.md)，各库的主要生理机制仍待验证。

| 研究假设 | 数据集 | 依据 |
|---|---|---|
| 波形与瞬态型（放电形态的相位指纹） | TUEV、IIIC、TUSZ、CHB-MIT | TUEV、IIIC 有周期性放电富集。TUSZ、CHB-MIT 有发作标签 |
| 嵌套型候选 | ISRUC（睡眠） | 已测慢波–纺锤频段候选，阶段差异未确定 |
| 混合 / 对照 | TUAB | 异常主要是频谱变慢 |

原方案的来源分组限于 TUEV，其他队列按自身标签比较。S1 的六项结果、S2 的睡眠规则及各自适用范围见 B6。

**讨论过的候选清单（约 10 个，2026-12-10 会话中提出，用户未最终确认）。** 思路是“上游先验对应下游任务”：已有的 6 个，加上 Tang et al. 发现擦除跨频特征后下降最大的 4 个任务。

| # | 数据集 | 状态 | 预期角色 |
|---:|---|---|---|
| 1 | TUEV | 已有，协议冻结 | 主数据集；来源和机制归因 |
| 2 | TUAB | 已有 | 对照（频谱变慢为主） |
| 3 | ISRUC | 已有 | 睡眠；Tang 的结果里跨频族在睡眠任务上一次都不是第一 |
| 4 | TUSZ | 已有 | 发作；非脑耦合稳健性 |
| 5 | IIIC | 已有 | 放电形态分类 |
| 6 | CHB-MIT | 已有（富集窗口） | 发作；旋转降分的反例 |
| 7 | Siena | 台账里有早期记录，协议未按当前标准核对 | Tang：CBraMod、LaBraM 上跨频族擦除下降最大 |
| 8 | TUSL | 未准备 | 同上 |
| 9 | MDD | 未准备（台账里的 Mumtaz 是否就是同一数据集未核对） | Tang：LaBraM 上最大 |
| 10 | Stress | 未准备（台账里的 EEGMAT 是否对应未核对） | Tang：LaBraM 上最大 |

Tang 的六个格子是 CBraMod–Siena/TUSL 和 LaBraM–MDD/Siena/TUSL/Stress（[claim-audit.md](../papers/icml2027/evidence/claim-audit.md)）。按当时的设想，跑之前要先冻结预测（哪些任务该涨、哪些是对照），让数据集选择本身成为一次假设检验。后 4 个数据集的预处理协议还没有逐个核对。这份清单是 12 月 10 日“生理耦合先验”定位下提的；12 月 13 日定位改为“放电形态的相位指纹”之后还没有重新过一遍。当前计划见 [5 进度](5-progress.md)。

## B6 v6 测量、表示和预测的口径

| 层面 | 统计单位和方法 | 可解释的结果 |
|---|---|---|
| [六任务图谱](../experiments/audits/v6-atlas.md) | TUEV 5 s，ISRUC 30 s，其他 10 s。统一按通道提取 16 项频谱特征和 3 项 18-bin Tort MI，分别取 6 个通道统计量。训练集标准化并拟合平衡逻辑回归。频谱臂在验证集选 C，全部臂共用 | 同任务中 96 维频谱加 18 维 PAC 的测试增量。TUEV、IIIC、ISRUC 用 κ，TUSZ、富集 CHB-MIT 用梯形 PR-AUC，旧版 TUAB 用 AUROC |
| [规则检出](../experiments/audits/v6-sleep.md) | ISRUC 按窗长和频段对用训练分位数固定 MI 门限。5 s 分段套用短窗规则，整段 30 s 另测慢波–纺锤频段峰值集中度及选择性 | 在对应合成条件下的敏感性和真实数据候选比例。阶段差先在受试者内计算，再对 10 人等权 |
| [无标签分组](../experiments/audits/v6-cluster.md) | TUEV 过 q90 的不同波形–通道，以持续性、宽频对齐、载波锁定和重复性做 k-means。标签只用于分组后描述 | 给出该特征空间里的分组和稳定性 |
| [配对检验](../experiments/audits/v6-bridge.md) | TUEV 双轴模型在 seed 0、2 内分别比较旋转与独立训练的 identity。使用同一标注行的线性探针误差和分类正误。仅在过 q90 的通道上取持续性及慢周期数中位数 | 类内持续性每增加 4 个有效片段，召回率差改变多少个百分点。主结果按标注等权，另做波形等权 |

[重复波形核查](../experiments/audits/v6-support.md)按完整 16 × 1,000 数组的 SHA-256 定义同一波形。保留跨标签的所有标注。P0 与[读出复核](../experiments/audits/v6-readout-sensitivity.md)、[图谱补充](../experiments/audits/v6-atlas-coblock.md)按首次出现的 368 行区块归并副本，留下 77 个有数据的区块。原始图谱按连续 368 行分块。两种分块都只能近似局部依赖，不能提供患者层面的区间。

### IIIC 的三个比较分别回答什么

[K1](3-experiments.md#k1) 在验证集上比较两组波形。偏侧组比较周期性放电（LPD）与节律性 δ 活动（LRDA），广泛组比较 GPD 与 GRDA。两组 AUROC 等权平均。另固定波形种类，比较空间标签。

| 问题 | 怎么量 | 其他类别能否影响这个数 |
|---|---|---|
| 早期表示里能读出波形吗？ | 冻结网络，用同样的频谱和左右功率特征，分别加两种 token，在训练集上拟合成对的线性分类器 | 每次只用所比较的两个真类 |
| 原模型给这两类排的顺序如何？ | 在相同真类窗口上，用原六分类器对应两类的输出分数之差算 AUROC | 即使第三类得分最高，该窗口也计入。排序只用指定两类的分数差 |
| 最终判对了多少窗？ | 六类中得分最高者为预测，按真类统计判对数与误判去向。整体一致性用六分类 κ 衡量 | 六个分数都参与决策，任一其他类都可能胜出 |

[逐类分数复核](../experiments/audits/cfc-centering/analysis-report.md#k1-decision-scores)还计算了两类分数差在零点的错误数。它只比较两类中谁的分数更高。即便整体排序几乎不变，两类分数的相对偏移也可能让更多窗口落在零点的另一侧。对手超过真类和对手赢得六分类的窗口数分别记录。

因此，另一个类别赢得更多窗口可以改变判对数。仅凭误判去向，无法解释两类分数差的排序为何改变。详见[统计附录](../experiments/audits/iiic-shape/stats-appendix.md)。

---

# C 未能核实与不一致之处

1. **第二步结果已出（2026-12-15 更正）。** 审计是 [coupling-selection-20261214.md](../experiments/audits/coupling-selection-20261214.md)，卡片 [3 实验 H1](3-experiments.md#h1)；A6.4 描述的是代码和计划。
2. **IIIC 配置键与实际划分不符。** [iiic.yaml](../configs/datasets/iiic.yaml) 写 `split.mode: sort_subject_ratio`，实际执行的是 `preprocessing/iiic.py` 里的类别均衡病人划分（manifest 的 `qc.note` 也这样写）。以代码和 manifest 为准。
3. **IIIC 类别顺序已核对（2026-12-15）。** [作者代码和独立文件读取器](../experiments/audits/v6-iiic.md)均支持下标 0–5 对应 Other、SZ、LPD、GPD、LRDA、GRDA。公开发布页本身没有逐列说明。
4. **CHB-MIT 配置文件只描述富集协议。** [chbmit.yaml](../configs/datasets/chbmit.yaml) 的 `augment_seizure` 作用于所有划分，并标为 FROZEN；自然网格由 `preprocessing.rebuild_clinical --dataset chbmit` 生成，没有对应的 `configs/datasets/` 文件。
5. **TUAB 有两份构建。** 论文用的 297,103 / 75,407 / 36,945 有 3 个受试者跨训练和验证；DATA.md 提到的修正版构建的划分数量我没有找到记录。
6. **TUEV 窗口总数** 113,353（我们）对 112,491（原文），原因记录为“边界事件循环取样而不丢弃”（manifest `qc.edge_events`）和 881 个时长不是 1 s 的事件，没有逐项对账。
7. **四个 manifest 不在 GitHub 上。** TUEV、TUSZ、IIIC、ISRUC 的 manifest 只在本机 `.local/`，B2 里这四个数据集的受试者数和类别计数无法从仓库网页直接核对；测试集计数可在 [comparability.md](../papers/icml2027/evidence/comparability.md) 的正文里对上。
8. **训练后的频段顺序没有检查过**（A7 第 2 条）。初始频段表是本次从代码读出的，没有入库的记录。
9. **A4 中标“本次核对”的参数量**（各第二步选项、`relation_injection: add`、小编码器、分词器细分）没有入库的出处；主模型及二分类、ISRUC 的总数与论文附录 A 一致。
10. **候选数据集清单**来自 2026-12-10 的会话记录（助手提出），不是用户定稿的决定；Mumtaz / EEGMAT 与 Tang 的 MDD / Stress 是否同一数据集未核对。
11. **campaign 基线的作者代码版本没有记录**（CSBrain 除外），`upstream/sources.json` 的提交号只适用于 10 月的原生重建。
