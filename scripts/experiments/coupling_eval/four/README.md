# 从训练患者的评测分到验证患者的读出

[固定规则](../../../../experiments/audits/coupling-evaluation-20261231/plan-3.md)和[预言](../../../../experiments/audits/coupling-evaluation-20261231/prediction-3.md)均在读取新底子验证分数之前入库。只使用训练、验证。下列命令在代码所在的私有运行目录中执行，Python 3.12，需 NumPy、SciPy、PyTorch、scikit-learn 和 PyYAML。首次运行先做合成测试。

```sh
python -B -m unittest check_four check_probe check_order
(cd strict_check && python -B -m unittest check_oof)
```

- 按仓库中的归档目录结构指定环境变量 `ARCHIVE`，把两份已提交文件 `plan-3.md` 与 `prediction-3.json` 放在当前目录。标识、原始波形、权重、分折表、逐窗特征和分数都留在私有环境。命令拒绝覆盖结果文件。每次重放使用新的空目录。
- TUSZ 与 ISRUC 依次运行 `python patients.py tusz`、`python evaluate.py fold tusz 0`（另跑 1、2、3）、`python evaluate.py combine tusz`，ISRUC 换为 isruc。TUSZ 从原接受记录次序核对每份 EDF 和标注。ISRUC 核对日志、清单和已有患者表。TUEV 和 IIIC 的训练评测沿用预言中存档的患者四折结果。
- 四库各运行 `python halves.py tuev`（其余换为 iiic、isruc、tusz）。此步不读模型。先核对验证患者表与标签。按 L15 原规则固定十次分半。所有库都要在预言存档、该库三个种子训练全部结束后才回放。
- 设置 `PROJECT` 和 `PYTHONPATH` 指向该库训练代码。TUEV 在当前目录下按 `l12/seed0` 至 `l12/seed2` 提供 L12 原始不拆版的 best.pt 和 validation_result.json，其他库用归档中对应的两份文件。运行 `python replay.py tuev`，单卡只做验证前向。按原数据加载顺序回放，验证指标绝对误差须低于 0.003。TUSZ 单独核对原 20,000 个选轮窗。全部回放分数保留。
- CPU 运行 `python crossfit.py tuev 0` 至 `python crossfit.py tuev 9`，再运行 `python audit.py tuev`。每个库重复同一过程。计分脚本用独立的 sklearn 实现复核三臂 × 三个种子的损失和原指标，以及每臂第一种子的八次有权重重抽。
- 补充的严格折外两库比较调用 `python strict.py tuev <训练方已完成目录> <第二阶段接收程序目录>`。要求原折表、完整 source.json、三组逐行预测以及第二阶段已验证的评测缓存。只读严格折外真值和打乱分数、同折不加分数。IIIC 使用正式患者折。
- 汇总目录放已锁定的两份方案与预言，在 `confirmed/` 下放四份 *-splits.json，在 `final/<库名>/` 放各自的 *-base.json、*-audit.json 和十份 *-report-*.json。两份 *-strict.json 放在 `final/`。用下方发布脚本生成报告与汇总。逐种子点值保留原精度，排序使用未舍入值。

事后算术核对用 `decompose.py`。在四库首次分半的预测都已保存后调用，生成的四个 *-components.json 放入 `confirmed/`。汇总时逐类贡献之和应等于原有库级点值。此步只解释已冻结的第一次分半。

第二阶段接收程序在 `strict_check/`。把该目录下的脚本复制到含有已核验 *-atlas.npz 与 *-receipt.json 的私有目录。以 `python endpoint.py iiic <训练方已完成目录>` 核对逐行标签、两层分组、三种子三臂、训练方 κ 与原评测，生成 iiic-ranks.json 和 iiic-ranks.md，放进汇总目录。IIIC 使用正式的 862 人折，严禁使用旧分块表。

发布时执行 `python publish.py <汇总目录> <仓库的experiments/audits目录> <训练方汇总目录> <新输出目录>`。训练方汇总目录含两库的 *-source.json 和已到的 *-cross.json。各项核验通过后写入两份 Markdown 和两份 JSON。事后小表从已发布的联合训练、冻结编码器两轮结果和训练方汇总读取。按目标库列换库结果，缺项保留为空。主判据只使用预言中锁定的四库顺序和第一次分半，事后表不参与。
