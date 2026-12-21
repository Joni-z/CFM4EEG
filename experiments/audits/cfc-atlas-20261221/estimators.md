# E10 估计量与频带敏感性

0 dB 合成窗中，经典频带与细格对单峰 PAC 和 AAC 的检出一致。双峰 PAC 与单尖峰区分了估计量，PPC 扣除 perm 后检出减弱。实际队列的 E10 仍需比较相同任务、划分和读出下的增益。

## 估计量与出处

同导联，沿用 atlas v2 的 200 Hz 输入、奇反射、100 Hz 解析信号和每端 0.25 s 裁边。快带属性在原时间轴上计算，再用同一 `arrangements` 的索引做 real 或 perm。每种 arrangement 的 `alt_*` 为 360 列，每个估计量与频带组合保留六项导联汇总。Tort MI 的空箱及退化相关保留缺失值。

| 关系 | 读数与复现约定 |
|---|---|
| PAC | Tort MI 将 18 箱内的平均快带振幅归一为概率，计算相对均匀分布的 KL/log(18)。[Tort et al. 2010, Fig. 1 与公式](https://mark-kramer.github.io/JHU-553-696/Readings/Tort_J_Neurophysiol_2010.pdf) |
| PAC | Canolty MVL 用 `abs(mean(A·exp(iφ))) / mean(A)`。分母是本次指定的幅度归一化，原文以 surrogate 标准化向量长度。[Canolty et al. 2006](https://www.nmr.mgh.harvard.edu/~tatiana/Papers/High%20gamma%20power%20is%20phase-locked%20to%20theta%20oscillations%20in%20human%20neocortex.pdf) |
| PAC | Envelope PLV 对快包络再做慢带滤波和 Hilbert phase，取相位差单位向量均值的模。包络再奇反射，返回和 atlas 相同的采样域。Gaussian GLM 用截距、cos(φ)、sin(φ) 回归快包络，输出 sqrt(R²)。[Penny et al. 2008, Eq. 6–7、12–13](https://www.fil.ion.ucl.ac.uk/~wpenny/publications/penny08.pdf) |
| AAC | Spearman 为包络平均秩的 Pearson r。Log-power 为 log(A²) 的 Pearson r。Patch 版先对每个非重叠 0.25 s 的包络取均值，再算 Pearson r，0.25 s 为本协议所定。[Spearman 1904](https://gwern.net/doc/psychology/1904-spearman.pdf) [Hipp et al. 2012, Fig. 1](https://markussiegel.net/download/hipp_natn_2012.pdf) [Bruns et al. 2000](https://pubmed.ncbi.nlm.nih.gov/10841367/) |
| PPC | 令 Δ = kφslow − φfast。PLV 为 abs(mean(exp(iΔ)))，PLI 为 abs(mean(sign(sin Δ)))。PLI 衡量相位差分布的单侧性，对以 0 或 π 为中心的对称锁定趋近于零。[Scheffer-Teixeira & Tort 2016](https://cdn.elifesciences.org/articles/20515/elife-20515-v2.pdf) [Stam et al. 2007, Eq. 6 与脚注](https://onlinelibrary.wiley.com/doi/pdfdirect/10.1002/hbm.20346?download=true) |
| PPC | 六个 distant 组合只含指定的 1:3 与 1:4。两载频的二次 bicoherence 需要 fslow + fslow = ffast。更高倍数需要中间谐波或高阶谱，因此这里省略。[Kim & Powers 1979](https://doi.org/10.1109/TPS.1979.4317207) [Kovach et al. 2018, App. B](https://arxiv.org/pdf/1705.10435) |
| PFC | 用解析信号频率矩算 IF（Hz），做 5 点 median（100 Hz，端点重复），按快包络剔除最低 20% 后做无权重 circular-linear correlation。IF 平滑和门限是本次约定。[Jirsa & Müller 2013，IF 方法](https://pure.mpg.de/rest/items/item_2098538/component/file_2342200/content) [Mardia 1976](https://doi.org/10.2307/2335637) [Jupp & Mardia 1980，圆柱情形公式](https://citeseerx.ist.psu.edu/document?doi=6a3154db7a92a7c87f492eb6d06c5451e331c2ea&repid=rep1&type=pdf) |

## 细频格

慢中心 1–12 Hz，总带宽在 1–3 Hz 为 1 Hz，其余 2 Hz。快候选 14–42 Hz，每 4 Hz 一格，半宽 max(4, 1.25×慢中心)，其上沿按队列裁剪。保留两带间有正间隙、快带通过以慢带上沿计的两个边带的格点。每格沿用 atlas PAC 系数的模和 AAC 的带符号值，各取导联均值。用 `names(dataset)` 获取队列对应列名。[Dvorak & Fenton 2014，边带条件](https://pmc.ncbi.nlm.nih.gov/articles/PMC3955271/)

| 慢中心 Hz | 上限 45 Hz（62 格） | IIIC 40 Hz（47 格） | ISRUC 35 Hz（33 格） |
|---:|---|---|---|
| 1 | 14,18,22,26,30,34,38,42 | 14,18,22,26,30,34,38 | 14,18,22,26,30 |
| 2 | 14,18,22,26,30,34,38,42 | 14,18,22,26,30,34 | 14,18,22,26,30 |
| 3 | 14,18,22,26,30,34,38 | 14,18,22,26,30,34 | 14,18,22,26,30 |
| 4 | 14,18,22,26,30,34,38 | 14,18,22,26,30,34 | 14,18,22,26,30 |
| 5 | 14,18,22,26,30,34,38 | 14,18,22,26,30,34 | 14,18,22,26 |
| 6 | 18,22,26,30,34,38 | 18,22,26,30 | 18,22,26 |
| 7 | 18,22,26,30,34 | 18,22,26,30 | 18,22,26 |
| 8 | 22,26,30,34 | 22,26,30 | 22,26 |
| 9 | 22,26,30,34 | 22,26,30 | 22 |
| 10 | 26,30,34 | 26 | — |
| 11 | 26,30 | 26 | — |
| 12 | 30 | — | — |

## 合成检查

固定 seed 20261221。各组独立生成 200 个 30 s 记录，取中间 10 s，16 导联。背景为独立 1/f noise。加入的信号与噪声逐导联 RMS 相等（0 dB）。PAC、AAC、PFC 预先取 δ–β，PPC 取 δ–α 1:4。细频格指标预先取 3×22 Hz。用导联均值做评分，AAC 保留符号。

ρ 为 200 个机制阳性窗内与 atlas 同关系读数的 Spearman，分别报告 real 和 Δ（real−perm）。检出 AUROC 用对应机制对纯噪声，幅度 AUROC 用独立快包络变化对同载频的无调制双振荡，尖峰 AUROC 用单个 12 ms FWHM 尖峰对纯噪声。最后两项及双峰 PAC 均用 Δ。幅度和尖峰列越远离 0.5，组间差异越大。

| 关系 / 读数 | ρ real | ρ Δ | 检出 real | 检出 Δ | 幅度 Δ | 尖峰 Δ | 双峰 Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| PAC/atlas | 1.000 | 1.000 | 1.000 | 1.000 | 0.459 | 0.310 | 0.494 |
| PAC/tort_mi | 0.987 | 0.765 | 0.951 | 1.000 | 0.530 | 0.013 | 0.995 |
| PAC/canolty_mvl | 0.982 | 0.923 | 0.993 | 0.999 | 0.507 | 0.038 | 0.467 |
| PAC/envelope_plv | 0.971 | 0.974 | 1.000 | 1.000 | 0.523 | 0.894 | 0.520 |
| PAC/glm | 1.000 | 1.000 | 1.000 | 1.000 | 0.459 | 0.313 | 0.495 |
| PAC/fine | 0.982 | 0.968 | 1.000 | 1.000 | 0.341 | 0.454 | 0.553 |
| AAC/atlas | 1.000 | 1.000 | 1.000 | 0.998 | 0.509 | 1.000 | — |
| AAC/spearman | 0.999 | 0.998 | 1.000 | 0.997 | 0.510 | 0.996 | — |
| AAC/log_power | 0.991 | 0.991 | 1.000 | 0.998 | 0.514 | 1.000 | — |
| AAC/patch_pearson | 0.995 | 0.993 | 1.000 | 0.995 | 0.501 | 1.000 | — |
| AAC/fine | 0.974 | 0.974 | 1.000 | 1.000 | 0.558 | 1.000 | — |
| PPC/atlas | 1.000 | 1.000 | 0.993 | 0.753 | 0.512 | 0.493 | — |
| PPC/plv | 1.000 | 1.000 | 0.993 | 0.753 | 0.512 | 0.493 | — |
| PPC/pli | 0.811 | 0.727 | 0.975 | 0.705 | 0.509 | 0.514 | — |
| PFC/atlas | 1.000 | 1.000 | 1.000 | 1.000 | 0.528 | 0.734 | — |
| PFC/circular_linear | 0.997 | 0.998 | 1.000 | 1.000 | 0.522 | 0.463 | — |

双峰 PAC 用快包络的 cos(2φ + 偏移) 调制，对纯噪声。第一谐波读数在近对称双峰下抵消，Tort MI 仍检出。单峰条件下 Tort MI 和 atlas 的 Δ 排序只有 ρ=0.765。PPC 从 raw 到 Δ 的检出降幅在三种读数上都出现。

独立快包络变化对替代方法的 Δ AUROC 为 0.459–0.530。细格 PAC 降至 0.341。单尖峰强烈抬高三种 AAC 及 envelope PLV，Tort MI 和 Canolty MVL 的 Δ 则下降。PFC 的幅度门限加 median 将尖峰 AUROC 从 0.734 降到 0.463，保留本组真 FM 的检出。

PAC 与 AAC 的最大平均 Δ 都在植入的 3×22 Hz，分别为 0.342 与 0.540。次高格分别为 4×22 Hz（0.175）和 3×26 Hz（0.261）。固定 3×22 Hz 的 Δ 排序和经典频带的 ρ 为 0.968、0.974。这个频率布置下，细格可以定位植入频率，同时保留经典带的单峰 PAC 与 AAC 检出。

## 复现与边界

- 在 Apple M1 CPU、Torch 2.14.1、2 线程上，batch=8、16 导联 × 10 s，四个家族合计 15.6 窗/s（3 次各 64 窗，12.3–17.5 窗/s，包含 FFT、置换索引与 NumPy 回传）。合成全程峰值 RSS 0.57 GB。
- 独立 NumPy float64 对照覆盖 4.25、5、10 s 和三个队列上沿。6 项通过，CUDA 用例因本机无 CUDA 跳过。源码按批次和导联维度运行 torch 运算，沿用原版逐窗生成的置换索引。
- atlas v2 的 850 点输入通过长度检查，但原版 `analytic()` 保留 376 点，`_marginal()` 期待 375 点并在 25 点 patch reshape 处报错。本实现按声明的置换长度取 375 点，并做了 float64 对照。本合成审计使用 2,000 点输入。
- 从 `cfm-operator` 运行 `PYTHONPATH=. ../.local/workspace/venv/bin/python -m pytest -q tests/test_cfc_atlas_estimators.py`。合成结果用 `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 ../.local/workspace/venv/bin/python tests/test_cfc_atlas_estimators.py` 复现。
