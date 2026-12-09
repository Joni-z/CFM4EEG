# 基线的原文数字（2026-12-05 核对）

所有数字由三个查找任务在当天打开原文 PDF / arXiv HTML 逐表抄录，没有凭记忆填写。逐篇的完整抄录、协议和未能核实的事项在 `.local/workspace/maintenance/op-published-baselines-20261205/`（`a-biot-labram-eegpt.md`、`b-cbramod-csbrain.md`、`c-reve-tfm.md`）。写进论文前，每个数字仍要对照下列出处再看一遍。

出处：
- BIOT：NeurIPS 2023 proceedings PDF，表 2、5、6
- LaBraM：arXiv:2405.18765v1，表 1、2
- EEGPT：NeurIPS 2024 proceedings PDF，表 2、3
- CBraMod：arXiv:2412.07236v6，表 7、8、13、14
- CSBrain：arXiv:2506.23075v1，表 10、12、18、19
- REVE：arXiv:2510.21585v1，表 13、15、16
- TFM-Tokenizer：arXiv:2502.16060v5，表 1、2

## 三个有公开协议的数据集

CfFT 行来自本仓库台账，1.2M 参数，不预训练。TUEV 是 `tuev-range_twoaxis_measured_20260917` 三个 seed 的均值 ± 样本标准差；TUAB 是 seed 2（`940d4d1fd52af260b58b`）；ISRUC 是 seed 0（`bb3b9758768984586dd5`）。

| 模型（参数量） | TUEV BAcc | TUEV κ | TUEV wF1 | TUAB BAcc | TUAB AUROC | ISRUC BAcc | ISRUC κ | ISRUC wF1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BIOT（原文约 3.3M） | 0.5281 | 0.5273 | 0.7492 | 0.7959 | 0.8815 | 0.7527 | 0.7192 | 0.7790 |
| EEGPT（25M，线性探针） | 0.6232 | 0.6351 | 0.8187 | 0.7983 | 0.8718 | — | — | — |
| TFM-Tokenizer（1.9M，多数据集预训练） | 0.5974 | 0.6189 | 0.8010 | 0.8032 | 0.8870 | — | — | — |
| LaBraM-Base（5.8M） | 0.6409 | 0.6637 | 0.8312 | 0.8140 | 0.9022 | 0.7633 | 0.7231 | 0.7810 |
| LaBraM-Huge（369M） | 0.6616 | 0.6745 | 0.8329 | 0.8258 | 0.9162 | — | — | — |
| CBraMod（4.0M） | 0.6671 | 0.6772 | 0.8342 | 0.8289 | 0.9227 | 0.7865 | 0.7442 | 0.8011 |
| REVE-Base（69M） | 0.6759 | 0.6783 | 0.8451 | 0.8315 | 0.9245 | 0.7819 | 0.7500 | 0.8005 |
| CSBrain（4.9M） | 0.6903 | 0.6833 | 0.8333 | 0.8172 | 0.8957 | 0.7925 | 0.7406 | 0.7990 |
| **CfFT（1.2M，不预训练）** | 0.6184 ± 0.0349 | 0.6988 ± 0.0144 | 0.8419 ± 0.0083 | 0.8039 | 0.8843 | 0.7921 | 0.7680 | 0.8198 |

ISRUC 的 LaBraM、BIOT 两行取自 CBraMod 表 7。TFM-Tokenizer 单数据集设置的 TUAB 是 0.8152 / 0.8897。

## 我们的协议与原文的关系

- **TUEV**：16 导联双极、200 Hz、0.3–75 Hz、60 Hz 陷波、µV/100、从事件起点前 2 秒开始取 5 秒窗口，跨记录边界时循环取样、官方 eval 作测试集，与 CBraMod 和 REVE 的写法一致。我们共 113,353 个窗口（68,445 / 15,487 / 29,421），原文都写 112,491，各篇都没有给出每个划分的数量。训练/验证划分是按受试者排序的 80/20。
- **TUAB**：与 CBraMod 名义上相同，总数 409,455 与原文一致，测试 36,945。
- **ISRUC**：subgroup 1、6 导联、30 秒 epoch、受试者 1–80 / 81–90 / 91–100，与 CBraMod、REVE、CSBrain 相同。我们因缺通道排除了训练集的 8 号和 40 号，共 87,480 个 epoch，原文 89,240。CBraMod、REVE、CSBrain 用 20 个 epoch 的序列编码器，CfFT 逐 epoch 分类。
- **CHB-MIT**：不可比。原文沿用 BIOT 的脚本，常规窗口只有在发作起点或终点落在窗口内时才标为阳性，并在所有划分里加入发作段的重叠窗口。我们的规则是任何重叠都算阳性，划分也不同。所列预训练模型的 AUC-PR 在 0.33–0.52，我们的协议下是 0.6 左右。
- **TUSZ、IIIC**：BIOT、TFM-Tokenizer 的 IIIC 用另一份数据和划分；其余各篇都没有这两个数据集。只能在我们自己的共享流程内比较。

## 这个领域的惯例

LaBraM、EEGPT、CBraMod、CSBrain、REVE 的基线行大多直接照抄更早论文的表，预处理并不相同（BIOT 不滤波、16 导联；LaBraM 用 23 导联、0.1–75 Hz）。CBraMod 仓库的 README 承认它引用 BIOT 和 LaBraM 的数字时没有对方的划分。CSBrain 表 19 列出的 CBraMod TUAB AUROC 为 0.8606，CBraMod 原文表 14 为 0.9227。

## 我们复现的基线与原文的差距

复现值按同一训练配方取 seeds 0、1、2 的均值，另标的原生代码 TUEV 两行仅用 seed 0。`experiments/runs.csv` 的规范行号分别为 CBraMod TUAB 1152/1162/1169、LaBraM ISRUC 814/820/824、CBraMod ISRUC 779/786/794、REVE TUAB 1220/1222/1223。

| 基线 | TUEV κ 复现 / 原文 | TUAB AUROC 复现 / 原文 | ISRUC κ 复现 / 原文 |
|---|---|---|---|
| BIOT | 0.530 / 0.527 | 0.873 / 0.882 | 0.736 / 0.719 |
| EEGPT | 0.574（campaign）或 0.634（原生代码，1 seed）/ 0.635 | 0.903 / 0.872 | 0.700 / — |
| TFM-Tokenizer | 0.652 / 0.619 | 0.879 / 0.887 | 0.710 / — |
| LaBraM-Base | 0.602（原生代码，1 seed）/ 0.664 | 0.877 / 0.902 | 0.737 / 0.723 |
| CBraMod | 0.645 / 0.677 | 0.864 / 0.923 | 0.754 / 0.744 |
| CSBrain | 0.636 / 0.683 | 0.894 / 0.896 | — / 0.741 |
| REVE-Base | 0.685 / 0.678 | 0.894 / 0.925 | — / 0.750 |

ISRUC 上两侧均有记录的三行（BIOT、LaBraM-Base、CBraMod）的复现点估计都高于报告值。TUEV 和 TUAB 上 CBraMod、LaBraM 低于原文，REVE 在 TUAB 上低于原文。
