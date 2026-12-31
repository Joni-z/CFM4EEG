# Verified completion receipts

These are existing post-run approval records, not newly trained runs or invented raw result files. The ledger labels them `verified_completion_receipt` to distinguish them from original `result.json` documents.

- `chbmit/cbramod-scratch/result.json`: CBraMod scratch row from `cell-audit-tracker-20261022/approved-cells.json`.
- `chbmit/cbramod-pretrained/result.json`: existing `status-later-20261026/chb-cbramod-pre/approval.json`.

Both refer to the corrected 17,224-window natural-grid test set. Metrics, checkpoint hashes and evaluation settings are preserved as recorded. These receipts do not certify current online availability of their historical paths.

The [geometric-fusion pilot](../originals/tuev/geometric-fusion/seed0/result.json) is a recovered original training result and is indexed as a clinical run. The editable recipes and the implementation for that run are linked in the [historical sources](../../docs/PROJECT_LAYOUT.md#historical-sources).

## Couplet 两轴模型，2026-12-29 至 31 日

[训练收据](couplet-20261231.jsonl)按一次训练一行，共 184 条。来源为 145 和 Torch 的 154 份 `validation_result.json` 与 30 份 `complete.json`。每条附原文件路径及摘要、配置、验证记录与选轮规则。模型由随机初始化开始。五频带模型使用 `freq_mixer=none` 和 `space_over_bands=true`，轴为时间与电极×频带。

- 171 条 `completed_validation_only` 的测试列为空。L12 的 13 个模型通过拆分方式及种子关联 [L13 公开汇总](../audits/tokenizer-split-20261230/test-tuev.json)，状态为 `completed_with_test_summary`。测试指标按原汇总精度保留，未读测试样本或重新打分。
- `diagnostic.value` 是按该组规则计分的结果，`scope` 指明患者和窗口范围。除 TUSZ 为固定 20,000 个验证窗上的梯形 PR-AUC 外，其余均为未加权 Cohen κ。L9 包含 18 次选训练长度的预试验及 30 次新种子比较。L9 和 L10 取末轮，`best_val` 仍保留原验证峰值，`peak_index` 从 0 开始。分数见[双轴索引](../two-axis.md#couplet)。
- L17 每次训练在第 3 轮比较平均权重和原权重，`best_val` 与 `diagnostic.value` 均为固定平均权重分数，`raw_epoch3` 为同一步原权重分数。没有选峰，`peak_index` 留空。全量模型在原验证集上计分。折模型在训练患者的留出折上计分。全量 TUEV 另有到第 20 轮的诊断记录，保留在收据中。
- L18 在原验证集选轮。TUEV 为 58 人，IIIC 为 545 人。`outer_holdout_kappa` 是该权重在训练患者中未参加拟合的一折上的 κ，取自[两库的折外对照](../audits/couplet-trunk-20261231/report.md)。L17、L18 折号均从 0 起，`p`、`w` 分别表示患者数、窗口数。IIIC 使用恢复患者映射后的四折。折号、拟合窗数、剔除窗数与留出规模见 `diagnostic`。四折的 κ 不作算术平均。
- `source_release` 记录训练提交、配置及其摘要、主机和 Torch 的 Slurm 作业号。145 从主机直接启动，无 Slurm 编号。L17、L18 的专用入口在基础提交上另行部署，附实际入口脚本 SHA256。`recipe_id` 沿用台账配置摘要算法。完整文件路径和 SHA256 见 `checkpoint_ref`、`checkpoint_sha256`。L17 的 24 个折模型只保留参数摘要和评分，未保存权重文件，二列留空。收据未给出精确参数总数或数据清单时间，保留清单 SHA256。
- 重建台账时跳过临时工作目录 `op-goal-20261231` 内的仓库副本和未纳入的任务。已完成的训练通过本批收据导入，相同配置和种子的进度文件不重复计入。

在项目根目录运行 `python3 scripts/experiments/verify_couplet_ledger.py` 可离线核对本批导入、旧台账前缀、各组分数和页面。标准重建命令见[台账入口](../README.md)。若在干净快照执行四步重建，可将 `CFM_LEDGER_INPUT_ROOT` 设为保留历史输入的原仓库绝对路径，输出仍写在快照内。
