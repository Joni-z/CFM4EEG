# Scalp EEG 跨频耦合文献核查

截至 2026-12-21。六类分类和部分属性相关式已有先例。近邻工作已在患者独立的睡眠分期和 Siena 发作检测中使用 PAC/AAC 特征。较明确的空白是同一协议下比较六类、通道内外和短窗有效性，再检验它们相对功率、包络及形态的增量。检索覆盖 PubMed/Europe PMC、期刊全文和 arXiv/OpenReview。未核实项标为 unverified，检索空白仅限本次核查。

## 1. 六类定义与统一形式

令带通后的解析信号 $z_i=A_i e^{j\phi_i}$，瞬时频率 $\nu_i=(2\pi)^{-1}d\,\mathrm{unwrap}(\phi_i)/dt$。索引 $i$ 包含频带和通道。跨频属性对为 PAC $(\phi_L,A_H)$、AAC $(A_L,A_H)$、PPC $(n\phi_L,m\phi_H)$ 的相位差集中度、PFC $(\phi_L,\nu_H)$、AFC $(A_i,\nu_j)$、FFC $(\nu_i,\nu_j)$。下标 $L,H$ 表示低、高载频。把包络换成平方得到功率版本，相关数值可能改变。 [1][r1]

最接近的先例是 Jirsa 与 Müller。他们列出六类，在通道内外用同一相关式计算 AAC、AFC、PFC，另用相位同步类统计量估计 PPC 和 PAC，方法中省略 FFC。Kramer 与 Eden 的 GLM 针对 PAC。Bispectrum 衡量 $f_1,f_2,f_1+f_2$ 的三阶关系，部分 PAC 估计与平滑 bispectrum 有联系，谐波和 FM 也能产生 bicoherence。将六类全部归于同一属性相关统计量的发表先例 **unverified**。线性相关也可漏掉双峰或其他对称依赖。逐类定义相位嵌入、相关形式及零假设才使统一接口可检验。 [1][r1] [2][r2] [3][r3] [4][r4]

## 2. 估计量、5–10 s 偏差与最低长度

| 类型 | 常用或已发表估计量 | 5–10 s 主要限制 |
|---|---|---|
| PAC | Tort MI、MVL、GLM-CFC | MI 的空相位箱和有限样本底噪。MVL 受幅值及相位分布影响。双峰耦合可抵消一阶 MVL。 [5][r5] [6][r6] |
| AAC | 包络 Pearson $r$，可另报功率版 | 包络自相关降低有效样本数。取 $\lvert r\rvert$ 或挑峰提高零分布。漂频可使相邻带包络反相关。 [1][r1] [2][r2] |
| PPC | $n:m$ PLV，即 $\lvert\langle e^{j(n\phi_L-m\phi_H)}\rangle\rvert$ | 短窗、窄带可抬高零基线。频率比接近整数和波形谐波均需控制。 [7][r7] |
| PFC | 有相位–IF 相关先例。建议用 $\sin\phi_L,\cos\phi_L$ 回归 $\nu_H$ | 相位覆盖少，低幅、差分和滤波边缘放大 IF 误差。 [1][r1] [2][r2] |
| AFC | 包络或功率与 IF 的相关 | IF 误差随幅值变，幅值门限会改变抽样。 [1][r1] |
| FFC | 两条 IF 的 Pearson/Spearman 可作为候选 | 两端差分噪声、共漂及频带边缘截断。头皮 EEG 短窗标准 **unverified**。 [1][r1] |

Dvorak 与 Fenton 在海马 LFP 的 MI 分析中给出实用下限约 10 s、最小移位约 1 s。Hülsemann 等的模拟表明数据长度效应取决于估计量与耦合形态。其余五类的通用最低秒数 **unverified**。0.5 Hz 在 5 s 仅 2.5 周期，校准须按滤波裁边后的慢周期数、有效样本和 SNR。对正弦 AM，快带要通过 $f_H\pm f_L$ 两个边带，**总有效带宽至少 $2f_L$**。多谐波或一段调制频率需覆盖对应更远边带，同时检查与慢带重叠。过窄还可把 FM 映成假 PAC。 [5][r5] [6][r6] [2][r2]

## 3. 混杂与 surrogate

| 混杂 | 适用检验与保留量 |
|---|---|
| 非正弦、谐波、尖波 | 单振荡波形与 spike 注入空模型保留形态和瞬态。另按尖度、谐波强度或 spike 有无分层。独立移位或 Fourier phase randomisation 会破坏原有谐波/瞬态结构，因此显著性可由形态产生。 [7][r7] [8][r8] [9][r9] |
| 连续非平稳 | 同状态内移动一条完整属性序列，或只交换两段以近似循环移位，最大限度保留带内自相关。多块置换会破坏慢波动，仅在块可交换时使用。Fourier phase randomisation 保功率谱，适合作平稳线性零假设的补充。 [5][r5] [9][r9] |
| 共同诱发输入 | 同条件、事件对齐的完整 trial shuffle 保留事件锁定结构，检验逐试次配对增量。再显式控制 evoked response 或模拟共同驱动。 [9][r9] |
| PPC 假锁相 | 每次取等长、相位连续的移位或替代片段，单独计算统计量。逐点乱序或先拼接多次 surrogate 会压低零分布。加单波形对照处理谐波。 [7][r7] |
| PFC/AFC/FFC 的 IF | $\nu=\operatorname{Im}(\bar z\dot z)/(2\pi A^2)$，近零幅值时对噪声敏感。预定低幅剔除、平滑和裁边规则，用同样流程测无耦合 FM 和低 SNR 空模型，记录有效覆盖率。 [1][r1] [2][r2] |

## 4. 跨通道与跨脑区

体积传导会混合源，共同参考把同一项带入多通道。双极差分消掉共同参考项，仍有空间混合，相邻双极导联还可共享电极。Hipp 的同载频复信号正交化后相关功率包络，Brookes 等用多变量投影减弱 MEG 线性泄漏。Dimitriadis 等已在 MEG 跨频 PAC 分析前应用 Hipp 式正交化。此类操作会同时丢掉可由瞬时投影解释的真实成分，宜用作 montage 和泄漏敏感性分析。 [10][r10] [11][r11] [12][r12] [13][r13]

Siebenhühner 等在源重建 MEG 和 SEEG 检验 PAC/PPC。PPC 排除与局部 PPC 和低频或高频 1:1 相位同步构成三角 motif 的跨区边。PAC 排除与局部 PAC 和低频相位同步或快带包络的低频相位同步构成三角的边。该保守筛查也会剔除真实边，适用前提是源可分离。头皮结果宜称跨电极关联，并报告参考、距离、共享电极和混合仿真。 [14][r14]

## 5. 临床分类的显式特征

| 任务或数据 | 特征、对照与患者划分 |
|---|---|
| TUEV / IIIC | Jing 等对 IIIC 六分类按患者隔离，训练 SPaRCNet 卷积网络。在这两个数据上，显式 CFC 特征的患者独立增量及匹配对照 **unverified**。 [15][r15] |
| CHB-MIT / Siena | Jiang 等把单通道 PAC MI 用于 preictal/interictal 分类，比较 Welch 谱峰频率和中位频率。按发作相关样本随机十折，患者隔离、直接 band-power/包络及匹配 surrogate **unverified**。Tang 等在 Siena 发作检测加入显式 PAC/AAC 特征字典，按患者切分。 [16][r16] [17][r17] |
| TUSZ | 对指定 TUSZ 的显式 CFC 特征及其患者独立增量 **unverified**。Tang 的 TUSL 为 seizure-type，不能据此填补 TUSZ detection。 [17][r17] |
| 睡眠分期 / ISRUC | Dimitriadis 等在公开 PSG 用 5 s 子窗构造 30 s epoch 的 PAC、AAC 与相对功率候选特征，报告留一受试者。Tang 等在 ISRUC 用 PAC/AAC、相对功率和单带包络统计做探针、擦除与联合特征分类，按受试者切分。其 ISRUC γ 带截为 30–35 Hz，低于 θ 调制所需最小快带宽。Shuffled-target/Gaussian 用于探针对照，专门检验 CFC 特征增量的信号级匹配 surrogate **unverified**。 [18][r18] [17][r17] [5][r5] |
| TUAB abnormal | Wu 等采用 wavelet 单带统计与年龄，使用官方独立测试集。显式 CFC 的患者独立增量 **unverified**。 [19][r19] |

在以上指定数据与任务中，用 PPC、PFC、AFC 或 FFC 作为显式分类输入的先例 **unverified**。

## 6. EEG tokenizer / foundation model（2023–2026）

核查了 LaBraM 的 Fourier 幅度/相位目标、CBraMod 的时空 patch embedding、BandVQ 的逐带 VQ 与功率 token，以及 TFM 的时频 motif tokenizer。其公开方法没有显式 CFC 统计量作为 token 或预训练目标。Tang 等已显式探测 PAC/AAC 并做擦除，属于预训练模型的事后分析。公开的显式 CFC tokenizer／预训练算子先例 **unverified**。 [20][r20] [21][r21] [22][r22] [23][r23] [17][r17]

## 7. V-information 与 conditional probing

Xu 等用预测族 $\mathcal V$ 的最优 log loss 定义 $I_\mathcal V(Z\to Y)=H_\mathcal V(Y)-H_\mathcal V(Y\mid Z)$。Hewitt 等比较同一预测族的 $B$ 与 $[B,Z]$，其 held-out log-loss 降幅估计 $I_\mathcal V(Z\to Y\mid B)$。EEG 可令 $B$ 为功率、单带包络、形态与 SNR，令 $Z$ 为显式 CFC 或冻结 token，分别以任务标签和 CFC 读出为 $Y$。Tang 等用 ridge 探针及擦除，Lahiri 与 Panwar 用冻结表示 ABX。EEG 中严格按 Hewitt 公式报告条件 V-information 的实例 **unverified**。 [24][r24] [25][r25] [17][r17] [26][r26]

## 已有结论 / 有争议 / 没人做过

| 已有结论 | 有争议 | 没人做过（本次未核实先例） |
|---|---|---|
| 六类分类与部分统一相关式。PAC 边带条件和 PPC 短窗零偏差。 | 头皮 CFC 的双源解释。单一短窗阈值及跨类型可比性。 | 一种统计量覆盖六类并对不同属性分别校准。 |
| PAC/AAC 已用于睡眠分期及部分发作分析。已有单带统计与预训练表征参照。 | 控制谱、包络、尖波和患者差异后，CFC 的剩余贡献。 | 在指定任务上同时比较六类、通道内外、匹配信号 surrogate 与条件探针。 |

## 五条改变实验设计的事实

1. Jirsa 与 Müller 已统一部分属性相关式。保留逐类估计器基准，以六类同协议、可比校准作为主要比较。 [1][r1]
2. PAC 必须通过两个调制边带，5–10 s 对慢频只含少数周期。按周期数、SNR 和裁边后覆盖校准，并报告无法估计的窗口。 [5][r5] [6][r6]
3. 谐波、尖波和共同驱动可制造显著耦合。采用保形态的空模型与等长、相位连续的 surrogate，单独检验 IF 的低幅误差。 [7][r7] [8][r8] [9][r9]
4. 跨电极 CFC 对参考和空间混合敏感。做 montage／共享电极与泄漏敏感性检查，跨区结论另需可分离源和 motif 筛查。 [10][r10] [13][r13] [14][r14]
5. 功率和单带包络可解释部分读出。患者隔离地比较同一预测族的 $B$、$B+\mathrm{CFC}$、$B+\mathrm{surrogate}$；表示探针再比较 $B$ 与 $B+\mathrm{token}$ 的 held-out log loss。 [16][r16] [17][r17] [18][r18] [25][r25]

[r1]: https://www.frontiersin.org/journals/computational-neuroscience/articles/10.3389/fncom.2013.00078/full
[r2]: https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2015.00370/full
[r3]: https://pure.johnshopkins.edu/en/publications/assessment-of-cross-frequency-coupling-with-confidence-using-gene/
[r4]: https://arxiv.org/pdf/1705.10435
[r5]: https://pmc.ncbi.nlm.nih.gov/articles/PMC3955271/
[r6]: https://pmc.ncbi.nlm.nih.gov/articles/PMC6592221/
[r7]: https://cdn.elifesciences.org/articles/20515/elife-20515-v2.pdf
[r8]: https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0167351
[r9]: https://arxiv.org/pdf/1405.7965
[r10]: https://pmc.ncbi.nlm.nih.gov/articles/PMC4718991/
[r11]: https://www.markussiegel.net/download/hipp_natn_2012.pdf
[r12]: https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:22484306&resultType=core&format=json
[r13]: https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2016.00163/full
[r14]: https://journals.plos.org/plosbiology/article?id=10.1371%2Fjournal.pbio.3000685
[r15]: https://pmc.ncbi.nlm.nih.gov/articles/PMC10136013/
[r16]: https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2023.1191683/full
[r17]: https://arxiv.org/html/2605.11410v2
[r18]: https://orca.cardiff.ac.uk/id/eprint/108726/1/Dimitriadis.pdf
[r19]: https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2022.943258/full
[r20]: https://proceedings.iclr.cc/paper_files/paper/2024/file/47393e8594c82ce8fd83adc672cf9872-Paper-Conference.pdf
[r21]: https://arxiv.org/html/2412.07236
[r22]: https://arxiv.org/html/2605.24921
[r23]: https://arxiv.org/html/2502.16060
[r24]: https://openreview.net/references/pdf?id=A3NfJ4PQO
[r25]: https://aclanthology.org/2021.emnlp-main.122.pdf
[r26]: https://arxiv.org/html/2612.16910

## 参考文献

| 编号 | 作者 | 年 | 期刊／会议 | DOI／已打开 URL | 阅读范围 |
|---|---|---|---|---|---|
| 1 | Jirsa & Müller | 2013 | Front. Comput. Neurosci. | [10.3389/fncom.2013.00078][r1] | 全文 Fig. 1、CFC 方法 Eq. 12–13 |
| 2 | Hyafil | 2015 | Front. Neurosci. | [10.3389/fnins.2015.00370][r2] | 全文三项方法陷阱 |
| 3 | Kramer & Eden | 2013 | J. Neurosci. Methods | [10.1016/j.jneumeth.2013.08.006][r3] | 摘要 |
| 4 | Kovach, Oya & Kawasaki | 2018 | NeuroImage | [10.1016/j.neuroimage.2018.02.033][r4] | 全文预印本摘要、bispectrum 推导 |
| 5 | Dvorak & Fenton | 2014 | J. Neurosci. Methods | [PMC3955271][r5] | 全文滤波带宽、窗口长度与 shift，Figs. 2、4 |
| 6 | Hülsemann, Naumann & Rasch | 2019 | Front. Neurosci. | [10.3389/fnins.2019.00573][r6] | 全文估计量比较、data length |
| 7 | Scheffer-Teixeira & Tort | 2016 | eLife | [10.7554/eLife.20515][r7] | 全文 Figs. 2–4、surrogate |
| 8 | Gerber et al. | 2016 | PLOS ONE | [10.1371/journal.pone.0167351][r8] | 全文尖瞬态仿真与 Fig. 7 |
| 9 | Aru et al. | 2015 | Curr. Opin. Neurobiol. | [10.1016/j.conb.2014.08.002][r9] | 全文作者稿，common drive 与 surrogate |
| 10 | Trongnetrpunya et al. | 2016 | Front. Syst. Neurosci. | [10.3389/fnsys.2015.00189][r10] | 全文摘要、共同参考与双极差分推导 |
| 11 | Hipp et al. | 2012 | Nat. Neurosci. | [10.1038/nn.3101][r11] | 全文 Fig. 2、正交化公式 |
| 12 | Brookes, Woolrich & Barnes | 2012 | NeuroImage | [10.1016/j.neuroimage.2012.03.048][r12] | Europe PMC 摘要 |
| 13 | Dimitriadis et al. | 2016 | Front. Hum. Neurosci. | [10.3389/fnhum.2016.00163][r13] | 全文 MEG 预处理与动态 CFC |
| 14 | Siebenhühner et al. | 2020 | PLOS Biol. | [10.1371/journal.pbio.3000685][r14] | 全文 Figs. 1–2、MEG 泄漏与 motif 方法 |
| 15 | Jing et al. | 2023 | Neurology | [10.1212/WNL.0000000000207127][r15] | 全文数据划分、模型与类别 |
| 16 | X. Jiang et al. | 2023 | Front. Neurosci. | [10.3389/fnins.2023.1191683][r16] | 全文 Methods 2、Results 3 |
| 17 | Tang et al. | 2026 | arXiv v2 | [2605.11410v2][r17] | 全文 §§3–4、附录 A/C 特征和划分 |
| 18 | Dimitriadis, Salis & Linden | 2018 | Clin. Neurophysiol. | [10.1016/j.clinph.2017.12.039][r18] | 全文作者稿 §§2.2、2.4–2.5 特征和验证 |
| 19 | Wu et al. | 2022 | Front. Hum. Neurosci. | [10.3389/fnhum.2022.943258][r19] | 全文 TUAB、wavelet 特征和实验划分 |
| 20 | W.-B. Jiang, Zhao & Lu | 2024 | ICLR | [LaBraM 论文 PDF][r20] | 全文 tokenizer 与频谱重建 |
| 21 | Wang et al. | 2025 | ICLR | [CBraMod 作者稿][r21] | 全文 §2 patch encoding、masked reconstruction |
| 22 | Sukhbaatar, Imamura & Tanaka | 2026 | arXiv | [2605.24921][r22] | 全文 §§2.2–2.7 分带和 VQ |
| 23 | Pradeepkumar et al. | 2025/26 | arXiv v5 | [2502.16060][r23] | 全文 tokenizer 与训练目标 |
| 24 | Xu et al. | 2020 | ICLR | [OpenReview 论文 PDF][r24] | 全文 Definitions 1–3 |
| 25 | Hewitt et al. | 2021 | EMNLP | [2021.emnlp-main.122][r25] | 全文 §§3–4、conditional V-information |
| 26 | Lahiri & Panwar | 2026 | arXiv | [2612.16910][r26] | 全文冻结表征 ABX 与功率参照 |
