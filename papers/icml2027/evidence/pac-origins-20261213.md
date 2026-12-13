# PAC 的多种成因：文献核实与对故事的影响（2026-12-13）

问题：测到的 PAC 既可能是生理耦合，也可能是一般的信号性质。如果承认这一点，故事和实验要不要改。

## 1. 文献（当天核实；注明只读到摘要的条目）

| 文献 | 核实到的内容 | 核实范围 |
|---|---|---|
| Kovach, Oya, Kawasaki 2018, NeuroImage 173（arXiv:1705.10435） | “second-order measures of PAC may be fundamentally understood as estimators of the bispectrum”；各种 PAC 指标 “amount to different ways of smoothing the true signal bispectrum”；这类结构 “poorly indexed by second-order measures such as power and cross spectra”；伪 PAC 可来自 “spectrally broad signal features” | 正文读到附录 B |
| Aru et al. 2015（arXiv:1405.7965） | 表观 CFC 可来自 “spectral correlations due to common non-stationarities”，且可出现在 “the total absence of interactions between neural frequency components”；文中有一份实践建议清单 | 仅摘要；清单未读到 |
| Giehl, Noury, Siegel 2021, NeuroImage 227 | 双相干、向量长度 PAC、跨频幅度耦合和相位耦合合用，可区分谐波型与非谐波型 PAC；“we found no evidence for non-harmonic local PAC in resting-state MEG”；测到的 PAC “driven by harmonic signals” | 正文读到讨论中段 |
| Cole et al. 2017, J Neurosci 37(18) | 帕金森患者 M1 的 β 波形尖锐度与 β–高 γ PAC “nearly perfectly correlated (r = 0.94)”；DBS 使波形变平滑；波形特征 “may reflect near-synchronous excitatory synaptic inputs” | 仅摘要 |
| Jackson et al. 2019, eNeuro | 头皮 EEG，15 名帕金森患者：停药时感觉运动区 β 的尖锐度不对称和陡度不对称更大；陡度能区分停药患者与对照（FDR p = 0.033），PAC 不能（p = 0.236） | 正文（结果部分） |
| Vaz et al. 2017, NeuroImage 148 | 记忆形成时皮层 PAC 下降 “reflect two distinct underlying mechanisms that are anatomically segregated”：嵌套振荡与尖锐波形 | 仅摘要；区分标准未读到 |
| Dellavale et al. 2020, Clin Neurophysiol | TLI 用来 “quantify the degree of harmonicity between frequency bands”；谐波型 PAC 是 “an emergent property of the periodic non sinusoidal waveform”；非谐波型 “associated with the ictal core”，用于划定发作起始区 | 仅摘要 |
| Ueda et al. 2025, Clin Neurophysiol 174 | 9 名患者 SEEG：致痫区 MI 更高；“Both authentic and spurious PAC were present during all periods and bands”；最佳 F1 出现在 “the 'fast' period and spurious PAC”；“Care should be taken when interpreting MI as a measure of authentic PAC” | 仅摘要 |
| Gunawardena & He 2026（arXiv:2603.08866，预印本） | 用非线性系统辨识（NARX）识别二次相位耦合，排除谐波和互调造成的伪 PAC | 读到约 14% |

未能核实：Jensen, Spaak & Park 2016（eNeuro）的判别标准；Bénar et al. 2010 “false ripples” 的摘要原文；Idaji et al. 2022（Harmoni）的方法细节；睡眠慢波–纺锤波耦合的头皮 EEG 一手来源。引用前需补核。

## 2. 归纳

1. **数学上**，PAC 指标估计的是双谱（三阶统计量）：不同频率成分之间的相位是否对齐。功率谱和互谱（二阶）不能刻画它。任何非线性、非高斯的信号都可能有，不限于大脑。
2. **在 EEG 里至少三类成因**：两个节律的嵌套（非谐波型）；单个节律的非正弦波形（谐波型）；尖锐瞬态和伪迹（宽带相位对齐）。另有共同非平稳性。
3. **后两类不是无用噪声**：帕金森中 PAC 几乎由 β 波形尖锐度解释，尖锐度本身是病理指标；癫痫中两型并存，哪一型对定位更有用，Dellavale 2020 与 Ueda 2025 的结论不一致，但都说明“类型”本身带信息。
4. **静息 MEG 的局部 PAC 以谐波型为主**（Giehl 2021），因此在头皮 EEG 上声称测到生理嵌套耦合的证据门槛很高。

## 3. 我们已有的结果

- **窗口长度**（`experiments/audits/pac-window-5s-20261203.md`，各一次训练）：0.25 s 模型区分合成的持续耦合与独立包络起伏的 AUC 为 0.525 / 0.662 / 0.723，5 s 模型为 0.909 / 0.981 / 0.994；TUEV 测试 κ 为 0.6932 与 0.6964。CHB-MIT PR-AUC 为 0.6047 与 0.5829。
- **分类别召回**（论文附录，TUEV，PAC / AAC）：PLED 0.654 / 0.379，EYEM 0.775 / 0.635，ARTF 0.661 / 0.577，GPED 0.802 / 0.790，SPSW 0.042 / 0.145，BCKG 0.891 / 0.916。
- **探索性核对**（2026-12-13，只用训练集和验证集；脚本与输出在 `.local/workspace/maintenance/op-pac-origins-20261213/`）：
  - 训练集各类的整段 Tort MI（通道均值的类内中位数）相对背景的倍数，δ–β / θ–γ / α–γ：GPED 3.2 / 2.1 / 1.5，PLED 2.6 / 1.3 / 1.1，ARTF 1.7 / 1.5 / 1.3，SPSW 1.3 / 1.3 / 1.2，EYEM 1.2 / 1.2 / 1.1。
  - 用其他特征族线性预测 PAC 汇总量的验证集 R²：时频族 0.31–0.38，时域族 0.00–0.21，频域族 0.00–0.05，复杂度族约 0，五族合用 0.30–0.37。

读法：TUEV 上 PAC 最高的是周期性放电（重复的尖锐复合波），PAC 相对 AAC 提升最大的也是 PLED；0.25 s 算子对持续嵌套耦合不敏感而临床分数不变。两者都指向 TUEV 上起作用的主要是波形与瞬态型。这是相关性证据，未做类型分解。

## 4. 对故事的影响

- **定位**：从“生理耦合先验”改为“跨频相位结构”：以功率谱为主的 token 表征不到的三阶结构；生理和病理文献说明其中包含三类疾病相关信号。不声称测到的是嵌套耦合。
- **数据集**：按主导类型选和解释。波形与瞬态型：TUEV、CHB-MIT、IIIC、TUSZ；嵌套型候选：睡眠（ISRUC）；混合：TUAB。
- **验证**：除“PAC 可读性上升、其他特征不降”外，增加类型归因。

## 5. 建议的改动

1. **文字（必做）**：改 intro 的定义段和“which coupling”段，把三类成因写成框架；局限性里对应调整。
2. **类型归因分析（CPU）**：对每个数据集，把 PAC 按谐波 / 非谐波（双相干或 TLI）、短窗 / 长窗、分类别拆开，报告标签信息来自哪一型，以及旋转写进 token 的是哪一型。
3. **多尺度窗口（需训练，可选）**：`pac_patch_lens` 已支持多窗口。预期睡眠任务受益于长窗、TUEV 无差别；若成立，是算子层面的分离证据。目前只有 TUEV 与 CHB-MIT 的 5 s 单次结果，没有 ISRUC 的长窗结果。
