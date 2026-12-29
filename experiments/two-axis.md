# CFM operator 线的实验

这条线的模型都接双轴编码器（时间 / 电极×频带）。三轴编码器的实验在 demodulation 仓库。本页由 `scripts/experiments/two_axis_index.py` 从 [runs.csv](runs.csv) 生成，分数照抄台账，没有重算。

共 **414** 条本仓库专属记录，其中双轴 **241** 条。基线在各[数据集页面](README.md)。

| 类别 | 记录数 | 数据集 |
|---|---:|---|
| [主模型：双轴 CfFT（measured 旋转）](#main) | 20 | adfd, caueeg, chbmit, iiic, isruc, sleepedf, tuab, tuar, tuep, tuev, tusz |
| [消融与对照（双轴）](#ablation) | 53 | adfd, caueeg, chbmit, iiic, isruc, sleepedf, tuab, tuar, tuep, tuev, tusz |
| [PAC 测量方式的变体（双轴）](#operator) | 17 | chbmit, tuev |
| [早期双轴变体（8 频带 Duplex / 原始频带波形，不是现在的 CfFT）](#history) | 153 | adfd, caueeg, chbmit, iiic, isruc, siena, sleepedf, tuab, tuar, tuep, tuev, tusz |
| [前端迁移：接 BIOT、CBraMod、LaBraM、REVE 自己的编码器（不是双轴编码器）](#host) | 143 | adfd, bci_iv_2a, caueeg, chbmit, iiic, isruc, siena, sleepedf, tuab, tuar, tuep, tuev, tusz |
| [早期网格编码器（时间 / 逐带电极，没有跨带混合，不是双轴）](#grid) | 28 | adfd, caueeg, chbmit, iiic, isruc, siena, sleepedf, tuab, tuar, tuep, tuev, tusz |

## 旋转与不旋转

按数据集和 seed 匹配 20260917 的旋转与两批不旋转运行。差 = 旋转 − 不旋转。“其他配置差异”列出除 `pac_token_mode` 和运行名以外的不同字段。

| 数据集 | 协议 | seed | 主指标 | 旋转 | 不旋转 | 差 | 硬件（旋转 / 不旋转） | 其他配置差异 |
|---|---|---:|---|---:|---:|---:|---|---|
| chbmit | legacy_enriched_17386 | 0 | pr_auc | 0.6047 | 0.6645 | -0.0599 | 145 / 145 | 无 |
| chbmit | legacy_enriched_17386 | 2 | pr_auc | 0.6238 | 0.6504 | -0.0266 | 145 / AMD MI210 | max_hours |
| iiic | protocol_not_bound | 0 | cohen_kappa | 0.4665 | 0.4931 | -0.0266 | AMD MI210 / Torch H100 | group, save_checkpoint |
| isruc | protocol_not_bound | 0 | cohen_kappa | 0.7680 | 0.7580 | +0.0100 | AMD MI210 / Torch H100 | group, save_checkpoint |
| tuev | shared16_29421 | 0 | cohen_kappa | 0.6846 | 0.6164 | +0.0682 | AMD MI210 / AMD MI210 | 无 |
| tuev | shared16_29421 | 2 | cohen_kappa | 0.7134 | 0.6991 | +0.0143 | AMD MI210 / AMD MI210 | 无 |
| tusz | protocol_not_bound | 0 | pr_auc | 0.6581 | 0.6526 | +0.0054 | AMD MI210 / Torch H100 | group, save_checkpoint |

<a id="main"></a>

## 主模型：双轴 CfFT（measured 旋转）

| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |
|---|---|---|---|---:|---|---:|---:|---|---|
| adfd | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 1 | balanced_acc | 0.4764 | 0.4764 | completed_record | `00ad695db26b261ac34e` |
| caueeg | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 2 | balanced_acc | 0.4807 | 0.4807 | completed_record | `ad9386590f6b54d4c00c` |
| chbmit | cfft_original_control_20261104 | CHB-MIT 原版对照 | natural_grid_17224 | 0 | pr_auc | — | — | operator_stopped | `27a336b8a88fcde6cc7a` |
| chbmit | range_twoaxis_measured_20260917 | 2026-09 主实验 | legacy_enriched_17386 | 0 | pr_auc | 0.6047 | 0.5524 | completed_record | `48fea7d9a2325051cf61` |
| chbmit | range_twoaxis_measured_20260917 | 2026-09 主实验 | legacy_enriched_17386 | 2 | pr_auc | 0.6238 | 0.6302 | completed_record | `b9cffac1c80c09aa3090` |
| iiic | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 0 | cohen_kappa | 0.4665 | 0.5522 | completed_record | `5debb59344678e8d4308` |
| isruc | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 0 | cohen_kappa | 0.7680 | 0.7921 | completed_record | `bb3b9758768984586dd5` |
| sleepedf | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 0 | cohen_kappa | 0.6840 | 0.6775 | completed_record | `972ff053166858a0d174` |
| tuab | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 2 | auroc | 0.8843 | 0.8039 | completed_record | `940d4d1fd52af260b58b` |
| tuar | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 0 | cohen_kappa | 0.7048 | 0.8055 | completed_record | `ca32c729c4202cd824d6` |
| tuep | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 0 | auroc | 0.7395 | 0.6459 | completed_record | `827808e38bb8f4fdb1dc` |
| tuep | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 1 | auroc | 0.7614 | 0.5887 | completed_record | `ffb0ba4626f19eb004cb` |
| tuev | cfft_twoaxis_rebuild20261022 | 2026-10 重建，论文摘要的 TUEV 0.693 | shared16_29421 | 0 | cohen_kappa | 0.6932 | 0.6124 | completed_record | `ad7761798165111082e2` |
| tuev | range_twoaxis_measured_20260917 | 2026-09 主实验 | shared16_29421 | 0 | cohen_kappa | 0.6846 | 0.6366 | completed_record | `491c3b552f8c14fbfcad` |
| tuev | range_twoaxis_measured_20260917 | 2026-09 主实验 | shared16_29421 | 1 | cohen_kappa | 0.6985 | 0.5782 | completed_record | `930fc363622fe0f4f996` |
| tuev | range_twoaxis_measured_20260917 | 2026-09 主实验 | shared16_29421 | 2 | cohen_kappa | 0.7134 | 0.6404 | completed_record | `55ab79f81fa6a6377b3e` |
| tuev | select_reference_torch_20261214 | Torch L40S 重训，耦合选择实验的参照（seed 2） | shared16_29421 | 2 | cohen_kappa | 0.6706 | 0.6245 | completed_record | `10086a63fc0a16499b0e` |
| tuev | twoaxis_pac_torch_20261123 | Torch 重训，AAC 对照的 PAC 臂 | shared16_29421 | 2 | cohen_kappa | 0.6736 | 0.6374 | completed_record | `45f54552dcdcf8d5522b` |
| tusz | range_twoaxis_measured_20260917 | 2026-09 主实验 | protocol_not_bound | 0 | pr_auc | 0.6581 | 0.6676 | completed_record | `3a0d527cd2686f53f7ea` |
| tusz | select_reference_torch_20261214 | Torch L40S 重训，耦合选择实验的参照（seed 2） | protocol_not_bound | 2 | pr_auc | 0.6787 | 0.6576 | completed_record | `1fd0b967f42817492afb` |

<a id="ablation"></a>

## 消融与对照（双轴）

| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |
|---|---|---|---|---:|---|---:|---:|---|---|
| adfd | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 1 | balanced_acc | 0.4787 | 0.4787 | completed_record | `eb7ac785e04bd4c9f4d6` |
| caueeg | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 2 | balanced_acc | 0.4263 | 0.4263 | completed_record | `c1513e059f5d5bb2ba92` |
| chbmit | cfft_twoaxis_pac5s_20261203 | PAC 窗口 1000 点（5 秒），其余同对照 48fea7d9 | legacy_enriched_17386 | 0 | pr_auc | 0.5829 | 0.5778 | completed_record | `be29fbaac096105d8a99` |
| chbmit | range_twoaxis_envelope_20260917 | 只保留包络内容 | legacy_enriched_17386 | 2 | pr_auc | 0.5618 | 0.5905 | completed_record | `4b11e341c0f71ff8bc71` |
| chbmit | range_twoaxis_identity_20260917 | 不旋转 | legacy_enriched_17386 | 0 | pr_auc | 0.6645 | 0.5887 | completed_record | `3bcd7d9ff0df48467fed` |
| chbmit | range_twoaxis_identity_20260917 | 不旋转 | legacy_enriched_17386 | 2 | pr_auc | 0.6504 | 0.5977 | budget_truncated | `ac965137018aef2d5c33` |
| chbmit | range_twoaxis_measured_poolangle_20260917 | 耦合角度按电极池化 | legacy_enriched_17386 | 2 | pr_auc | — | — | operator_stopped | `9ee6c23ea05cb1c38174` |
| chbmit | range_twoaxis_own_20260917 | 用目标频带自己的相位旋转 | legacy_enriched_17386 | 2 | pr_auc | 0.5071 | 0.6448 | budget_truncated | `5c06d8b88be1bbc52455` |
| chbmit | twoaxis_aac_torch_20261124 | PAC 换成 AAC | legacy_enriched_17386 | 0 | pr_auc | 0.5768 | 0.5289 | completed_record | `33d4496eb15ae337a2e4` |
| iiic | morph_rep_lr1e-3_torch_20261215 | 冻结参照上只训练重复算子的写入（A9.2），只用验证集，没有测试分数 | protocol_not_bound | 0 | cohen_kappa | — | — | incomplete_status_unknown | `7a3679805dea32eebb8a` |
| iiic | morph_rep_lr1e-4_torch_20261215 | 冻结参照上只训练重复算子的写入（A9.2），只用验证集，没有测试分数 | protocol_not_bound | 0 | cohen_kappa | — | — | incomplete_status_unknown | `a94ad1420b898c58572d` |
| iiic | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 0 | cohen_kappa | — | — | operator_stopped | `ce787cda39f710fb0d2f` |
| iiic | twoaxis_aac_torch_20261124 | PAC 换成 AAC | protocol_not_bound | 0 | cohen_kappa | 0.4852 | 0.5706 | completed_record | `0b4ba305960abca745ae` |
| iiic | twoaxis_identity_torch_20261203 | 不旋转（Torch H100） | protocol_not_bound | 0 | cohen_kappa | 0.4931 | 0.5797 | completed_record | `5c70a5e64af509aed8be` |
| isruc | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 0 | cohen_kappa | — | — | operator_stopped | `656adfd07aed74d9d624` |
| isruc | twoaxis_aac_torch_20261124 | PAC 换成 AAC | protocol_not_bound | 0 | cohen_kappa | 0.7446 | 0.7774 | completed_record | `a6deedcf034e1f887cfa` |
| isruc | twoaxis_identity_torch_20261203 | 不旋转（Torch H100） | protocol_not_bound | 0 | cohen_kappa | 0.7580 | 0.7861 | completed_record | `8d7ac7a2256b3c484606` |
| sleepedf | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 0 | cohen_kappa | 0.6885 | 0.6841 | completed_record | `d6742693db67911f2f9e` |
| tuab | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 2 | balanced_acc | — | — | operator_stopped | `f98d1d44db54e039828b` |
| tuar | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 0 | cohen_kappa | 0.6882 | 0.8002 | completed_record | `2f6953dd9f6b138c70da` |
| tuep | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 1 | auroc | 0.8148 | 0.5000 | completed_record | `002f7317267215953542` |
| tuev | addon-pilot_align_lr1e-3_torch_20261215 | 冻结附加试验的预跑，只用验证集，没有测试分数 | protocol_not_bound | 2 | cohen_kappa | — | — | incomplete_status_unknown | `97145b1a92679468c4e3` |
| tuev | addon-pilot_align_lr1e-4_torch_20261215 | 冻结附加试验的预跑，只用验证集，没有测试分数 | protocol_not_bound | 2 | cohen_kappa | — | — | incomplete_status_unknown | `a0bbae472f8c1f7cfe98` |
| tuev | addon-pilot_long_lr1e-3_torch_20261215 | 冻结附加试验的预跑，只用验证集，没有测试分数 | protocol_not_bound | 2 | cohen_kappa | — | — | incomplete_status_unknown | `7d2b03cce7a3f785f99b` |
| tuev | addon-pilot_long_lr1e-4_torch_20261215 | 冻结附加试验的预跑，只用验证集，没有测试分数 | protocol_not_bound | 2 | cohen_kappa | — | — | incomplete_status_unknown | `46be179029af16355bb5` |
| tuev | addon_align-power_torch_20261215 | 冻结参照上只训练新增参数：宽带功率标量（B 的对照） | shared16_29421 | 2 | cohen_kappa | 0.6759 | 0.6186 | completed_record | `74a42de096bb66a3c9a9` |
| tuev | addon_align_torch_20261215 | 冻结参照上只训练新增参数：宽带对齐标量（B） | shared16_29421 | 2 | cohen_kappa | 0.6758 | 0.6187 | completed_record | `33bcde9ba9218317112b` |
| tuev | addon_both_torch_20261215 | 冻结参照上只训练新增参数：5 s 第二窗口 + 宽带对齐标量（A+B） | shared16_29421 | 2 | cohen_kappa | 0.6796 | 0.6315 | completed_record | `8952619c0b28cf6fcdc9` |
| tuev | addon_long-shift_torch_20261215 | 冻结参照上只训练新增参数：5 s 矩取自包络对相位循环移位后的信号（A 的对照） | shared16_29421 | 2 | cohen_kappa | 0.6723 | 0.6213 | completed_record | `f29bb46e81b79d06bac2` |
| tuev | addon_long_torch_20261215 | 冻结参照上只训练新增参数：5 s 第二窗口（A） | shared16_29421 | 2 | cohen_kappa | 0.6888 | 0.6344 | completed_record | `fd1cc1e46ec2b6fef5ac` |
| tuev | cbramod_tokenizer_twoaxis_20261021 | CBraMod 前端接 CfFT 双轴编码器 | shared16_29421 | 0 | cohen_kappa | 0.7381 | 0.6887 | completed_record | `e6f294c75a922850317b` |
| tuev | cfft_twoaxis_noaug_rebuild20261022 | 去掉输入增强 | shared16_29421 | 0 | cohen_kappa | 0.6846 | 0.5537 | completed_record | `53d07a10fd43943104a0` |
| tuev | cfft_twoaxis_pac5s_20261202 | PAC 窗口 1000 点（5 秒），其余同 2026-10 重建 | shared16_29421 | 0 | cohen_kappa | 0.6964 | 0.5885 | completed_record | `c1c3ed0bc619238e9d4c` |
| tuev | range_twoaxis_envelope_20260917 | 只保留包络内容 | shared16_29421 | 2 | cohen_kappa | 0.7036 | 0.6269 | completed_record | `04d318392c5f3a6b3460` |
| tuev | range_twoaxis_identity_20260917 | 不旋转 | shared16_29421 | 0 | cohen_kappa | 0.6164 | 0.5860 | completed_record | `b9ede9479bf51f079902` |
| tuev | range_twoaxis_identity_20260917 | 不旋转 | shared16_29421 | 2 | cohen_kappa | 0.6991 | 0.5637 | completed_record | `b2b022d79e77cb132bfd` |
| tuev | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | shared16_29421 | 2 | cohen_kappa | 0.7062 | 0.6357 | completed_record | `0035fa1c6db4a0bbf446` |
| tuev | range_twoaxis_measured_poolangle_20260917 | 耦合角度按电极池化 | shared16_29421 | 2 | cohen_kappa | 0.6825 | 0.6401 | completed_record | `ae8220545f4e9e44a635` |
| tuev | range_twoaxis_own_20260917 | 用目标频带自己的相位旋转 | shared16_29421 | 2 | cohen_kappa | 0.6005 | 0.5311 | completed_record | `abd035fcc31537b9e622` |
| tuev | range_twoaxis_weight_20260917 | 只用耦合强度，不对齐相位 | shared16_29421 | 2 | cohen_kappa | 0.6618 | 0.5729 | completed_record | `195d7f4cb940a1233a26` |
| tuev | select_mechanism_torch_20261214 | 耦合选择：0.25 s + 5 s 两个 PAC 窗口，加宽带对齐输入 | shared16_29421 | 2 | cohen_kappa | 0.7022 | 0.6796 | completed_record | `bbdc5f866e65f69beac4` |
| tuev | select_pairgate_torch_20261214 | 耦合选择：可学习的频带对增益 | shared16_29421 | 2 | cohen_kappa | 0.6669 | 0.6133 | completed_record | `bb00a25babbe85432de2` |
| tuev | select_sourcegate_torch_20261214 | 耦合选择：来源监督的门（TUSZ 上加载 TUEV 的门并冻结） | shared16_29421 | 2 | cohen_kappa | 0.6839 | 0.6378 | completed_record | `91c6ba4edb6ae98d96ed` |
| tuev | twoaxis_aac_torch_20261123 | PAC 换成 AAC | shared16_29421 | 2 | cohen_kappa | 0.6421 | 0.5737 | completed_record | `a4b42d8360b7d150f3ce` |
| tuev | twoaxis_inject_add_torch_20261205 | 不旋转，PAC 系数线性加到 token（Torch A100） | shared16_29421 | 2 | cohen_kappa | 0.7041 | 0.6616 | completed_record | `d7b923178841e657ad2b` |
| tuev | twoaxis_inject_identity_torch_20261205 | 不旋转（Torch A100，注入对照） | shared16_29421 | 2 | cohen_kappa | 0.6608 | 0.5638 | completed_record | `063df42c92e5acc1a444` |
| tuev | wave_patch_twoaxis_noaug_rebuild20261022 | 原始波形 patch，双轴编码器（时间 / 电极） | shared16_29421 | 0 | cohen_kappa | 0.6387 | 0.5068 | completed_record | `1b48eb22007145e2a62d` |
| tuev | wave_patch_twoaxis_rebuild20261022 | 原始波形 patch，双轴编码器（时间 / 电极） | shared16_29421 | 0 | cohen_kappa | 0.6378 | 0.5797 | completed_record | `67a2c1b7f63b6e9fb6d8` |
| tusz | range_twoaxis_measured_m200_20260917 | PAC 窗口 200 点（主模型 50 点） | protocol_not_bound | 0 | pr_auc | 0.6461 | 0.6944 | completed_record | `d82efb2ce207b7185258` |
| tusz | select_artifactmix_torch_20261214 | 耦合选择：训练时以 0.3 概率叠加 TUEV 眼动/伪迹窗口 | protocol_not_bound | 2 | pr_auc | 0.5885 | 0.6613 | completed_record | `d59adeb33e75a22ff2e6` |
| tusz | select_sourcegate_torch_20261214 | 耦合选择：来源监督的门（TUSZ 上加载 TUEV 的门并冻结） | protocol_not_bound | 2 | pr_auc | 0.6556 | 0.6319 | completed_record | `411b0fb102efe3081644` |
| tusz | twoaxis_aac_torch_20261124 | PAC 换成 AAC | protocol_not_bound | 0 | pr_auc | 0.6427 | 0.5838 | completed_record | `ca8c8b2ed0c1a0124e1b` |
| tusz | twoaxis_identity_torch_20261203 | 不旋转（Torch H100） | protocol_not_bound | 0 | pr_auc | 0.6526 | 0.6344 | completed_record | `fb38f043c08151b8fe79` |

<a id="operator"></a>

## PAC 测量方式的变体（双轴）

| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |
|---|---|---|---|---:|---|---:|---:|---|---|
| chbmit | c-eval-legacy-20261104 | Candidate C 在 CHB-MIT 上的评估 | legacy_enriched_17386 |  | pr_auc | 0.5346 | 0.6285 | interim_eval | `9313390815cc919aca52` |
| chbmit | c-eval-legacy-20261104 | Candidate C 在 CHB-MIT 上的评估 | natural_grid_17224 |  | pr_auc | 0.3172 | 0.6139 | interim_eval | `9313390815cc919aca52-natural` |
| chbmit | cfft_cfc_h2_twoaxis_20261029 | CFC 算子接入 | natural_grid_17224 | 0 | pr_auc | 0.3345 | 0.5175 | completed_record | `3d4d1e124b13d1ba29eb` |
| chbmit | cfft_cfc_reference_20261030 | CFC 算子接入 | natural_grid_17224 | 0 | pr_auc | 0.3519 | 0.6094 | completed_record | `57b4041ce2301aa7a90e` |
| chbmit | cfft_cfc_residual_twoaxis_20261030 | CFC 算子接入 | natural_grid_17224 | 0 | pr_auc | — | — | incomplete_status_unknown | `1af758065d5560d29361` |
| chbmit | cfft_direct_20261104 | Candidate C 单路径 | natural_grid_17224 | 0 | pr_auc | — | — | operator_stopped | `ab64ce461f4c65cd78e7` |
| tuev | cfft_cfc_h2_twoaxis_20261029 | CFC 算子接入 | shared16_29421 | 0 | cohen_kappa | — | — | operator_stopped | `19a21d498318a626bdc5` |
| tuev | cfft_cfc_h2_twoaxis_20261029 | CFC 算子接入 | shared16_29421 | 0 | cohen_kappa | 0.6126 | 0.6416 | completed_record | `9e46a74f83a2d41d1fac` |
| tuev | cfft_cfc_reference_20261030 | CFC 算子接入 | shared16_29421 | 0 | cohen_kappa | 0.7040 | 0.6272 | completed_record | `80ba96b1cc023e1d1146` |
| tuev | cfft_cfc_residual_twoaxis_20261030 | CFC 算子接入 | shared16_29421 | 0 | cohen_kappa | — | — | incomplete_status_unknown | `b8980215baeb6bbde9f1` |
| tuev | cfft_copula_v1_lenovo_20261025 | copula 前端 | shared16_29421 | 0 | cohen_kappa | 0.6512 | 0.5737 | completed_record | `deaafed29bc9f0e5b4d8` |
| tuev | cfft_direct_20261104 | Candidate C 单路径 | shared16_29421 | 0 | cohen_kappa | 0.6601 | 0.6428 | completed_record | `2069a1e966ee454baa45` |
| tuev | cfft_explicit_pac_identity_20261028 | 显式 PAC 测量前端 | shared16_29421 | 0 | cohen_kappa | — | — | operator_stopped | `d6a86922966695892b66` |
| tuev | cfft_explicit_pac_identity_notch_20261028 | 显式 PAC 测量前端 | shared16_29421 | 0 | cohen_kappa | 0.6834 | 0.6211 | completed_record | `1fbb709702284553518a` |
| tuev | cfft_explicit_pac_measured_20261028 | 显式 PAC 测量前端 | shared16_29421 | 0 | cohen_kappa | — | — | operator_stopped | `01fe6bb7c072e1c35f17` |
| tuev | cfft_explicit_pac_measured_notch_20261028 | 显式 PAC 测量前端 | shared16_29421 | 0 | cohen_kappa | 0.6942 | 0.6185 | completed_record | `2039273e0e7ea0cf3592` |
| tuev | cfft_geo_transport_20261016 | 几何融合 | shared16_29421 | 0 | cohen_kappa | 0.6969 | 0.6366 | completed_record | `4c813e71163a7d59a2a6` |

<a id="history"></a>

## 早期双轴变体（8 频带 Duplex / 原始频带波形，不是现在的 CfFT）

| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |
|---|---|---|---|---:|---|---:|---:|---|---|
| adfd | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4608 | 0.4608 | completed_record | `9c9f7e4b0abe037b83d8` |
| adfd | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | balanced_acc | 0.3814 | 0.3814 | completed_record | `0613972b61e4c1a3378c` |
| adfd | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | balanced_acc | 0.5269 | 0.5269 | completed_record | `9c7f9cbdcffa38bac8d8` |
| adfd | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4661 | 0.4661 | completed_record | `d20be60c24384522037d` |
| adfd | cf2_v1d192_r1 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4241 | 0.4241 | completed_record | `c054e5227d555eb56375` |
| adfd | cf2_v1d192_r2 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4664 | 0.4664 | completed_record | `7015acf67f378076d318` |
| adfd | cf2_v1d192_r3 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4301 | 0.4301 | completed_record | `22cba970b62848aecb9b` |
| adfd | cf2_v1d192_r4 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4293 | 0.4293 | completed_record | `f0b7a0e91346dde1cedb` |
| adfd | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4540 | 0.4540 | completed_record | `e703c23251def22fdc3b` |
| adfd | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.3610 | 0.3610 | completed_record | `5f9efaf91e6c9203f0cc` |
| caueeg | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.5108 | 0.5108 | completed_record | `c2fa56c97d2fb8d8dd69` |
| caueeg | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | balanced_acc | 0.5491 | 0.5491 | completed_record | `9a49bc21e5224b67de68` |
| caueeg | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | balanced_acc | 0.4930 | 0.4930 | completed_record | `13d8b9f0a6f1fa4af48c` |
| caueeg | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4882 | 0.4882 | completed_record | `515f64d4cdb73d6f260d` |
| caueeg | cf2_v1d192_r1 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.5195 | 0.5195 | completed_record | `eed40d824a6ef9097300` |
| caueeg | cf2_v1d192_r2 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.5134 | 0.5134 | completed_record | `acb1d67aeb2f94840cf5` |
| caueeg | cf2_v1d192_r3 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4673 | 0.4673 | completed_record | `0284bef3206e5f981f9e` |
| caueeg | cf2_v1d192_r4 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.5754 | 0.5754 | completed_record | `d71dc21ec748327c18a4` |
| caueeg | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.4753 | 0.4753 | completed_record | `a5cab95d319a75410d40` |
| caueeg | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | balanced_acc | 0.5409 | 0.5409 | completed_record | `b1674448bc9c77a24c26` |
| chbmit | cf2_v1 | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6466 | 0.5163 | completed_record | `78f259525245214ab4b2` |
| chbmit | cf2_v1d192 | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.7163 | 0.5308 | completed_record | `9c4f537ac15f958fa511` |
| chbmit | cf2_v1d192 | CF2 系列 | legacy_enriched_17386 | 1 | pr_auc | 0.6510 | 0.5507 | completed_record | `664c566eead96969cdd9` |
| chbmit | cf2_v1d192 | CF2 系列 | legacy_enriched_17386 | 2 | pr_auc | 0.6400 | 0.5399 | completed_record | `491083e7b68457392add` |
| chbmit | cf2_v1d192_ptR | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6270 | 0.6122 | completed_record | `98bbbdac6a7e789ddbea` |
| chbmit | cf2_v1d192own | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6513 | 0.5706 | completed_record | `0b5b57c729d779e1d828` |
| chbmit | cf2_v1d192own | CF2 系列 | legacy_enriched_17386 | 1 | pr_auc | 0.5849 | 0.5489 | completed_record | `7042f91b210d306a0bb3` |
| chbmit | cf2_v1d192own | CF2 系列 | legacy_enriched_17386 | 2 | pr_auc | 0.6738 | 0.5797 | completed_record | `bf106fe1e8b2935e6e10` |
| chbmit | cf2_v1d192raw | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.5797 | 0.5670 | completed_record | `a880450cf878b0ba7289` |
| chbmit | cf2_v1d192raw | CF2 系列 | legacy_enriched_17386 | 2 | pr_auc | 0.6870 | 0.5742 | completed_record | `ba0645b14b320169e98f` |
| chbmit | cf2_v1d256 | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6077 | 0.5399 | completed_record | `e8566a8b6b6ca073c2e4` |
| chbmit | cf2_v1d256 | CF2 系列 | legacy_enriched_17386 | 1 | pr_auc | 0.6183 | 0.5597 | budget_truncated | `6e27d75a6d5709d5e340` |
| chbmit | cf2_v1d256 | CF2 系列 | legacy_enriched_17386 | 2 | pr_auc | 0.6068 | 0.5724 | completed_record | `61e6f5a2e0c057ac0ef4` |
| chbmit | cf2_v1d256raw | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.5826 | 0.5199 | completed_record | `99457bbc646c527df576` |
| chbmit | cf2_v1d256raw | CF2 系列 | legacy_enriched_17386 | 2 | pr_auc | 0.6558 | 0.5833 | completed_record | `a9e6b50d436624d04506` |
| chbmit | cf2_v1raw | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6606 | 0.5634 | completed_record | `4a21368d05277581fe45` |
| chbmit | cf2_v2 | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6284 | 0.5399 | completed_record | `5aece30171a5c0da3b30` |
| chbmit | cf2_v3 | CF2 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6709 | 0.5380 | completed_record | `86755a84c70070084260` |
| iiic | cf2_v1 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4553 | 0.5465 | completed_record | `2369c77f44646a30758d` |
| iiic | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4468 | 0.5405 | completed_record | `bc54c9991a996e3179f6` |
| iiic | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.4418 | 0.5365 | completed_record | `f58136c73043b55f5c06` |
| iiic | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.4753 | 0.5607 | completed_record | `43860700abf34e962da6` |
| iiic | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4301 | 0.5213 | completed_record | `1f5ab95f90d776fe420a` |
| iiic | cf2_v1d192_r1 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4481 | 0.5376 | completed_record | `d52db626ef287f9bb3b3` |
| iiic | cf2_v1d192_r2 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4390 | 0.5335 | completed_record | `e6adedcf74b53fb4e4e6` |
| iiic | cf2_v1d192_r3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4619 | 0.5520 | completed_record | `8d922f961c2da94107dd` |
| iiic | cf2_v1d192_r4 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4507 | 0.5399 | completed_record | `1a7a41e1170181efcd52` |
| iiic | cf2_v1d192own | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4298 | 0.5227 | completed_record | `edebbbc97c7b3917c5a5` |
| iiic | cf2_v1d192own | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.4330 | 0.5298 | completed_record | `94b3e0a9756e4a3feafa` |
| iiic | cf2_v1d192own | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.4555 | 0.5480 | completed_record | `be04eaea9be7e4afc9d7` |
| iiic | cf2_v1d192raw | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4203 | 0.5159 | completed_record | `97aa53648c8aa4a88cc9` |
| iiic | cf2_v1d192raw | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.4457 | 0.5399 | completed_record | `7ee472aa8092971010fe` |
| iiic | cf2_v1d192raw | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.4347 | 0.5300 | completed_record | `315bb564193c2e7c8921` |
| iiic | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4651 | 0.5550 | completed_record | `92ae40fd9b585cd7f6a3` |
| iiic | cf2_v1d256 | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.4437 | 0.5351 | completed_record | `3265586f3ee1db43836d` |
| iiic | cf2_v1d256 | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.4193 | 0.5139 | completed_record | `3c7754ac3503ec3084b8` |
| iiic | cf2_v1d256raw | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4179 | 0.5133 | completed_record | `4ec314662588b0c97ef1` |
| iiic | cf2_v1d256raw | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.4313 | 0.5231 | completed_record | `f2aa48c85095398c8b69` |
| iiic | cf2_v1d256raw | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.4266 | 0.5223 | completed_record | `3a04a7cb32c3d3ea3c47` |
| iiic | cf2_v1raw | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4534 | 0.5446 | completed_record | `ba80f0d5f3daa95ae4eb` |
| iiic | cf2_v2 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4807 | 0.5707 | completed_record | `9b16e00ac6cb63571916` |
| iiic | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4268 | 0.5237 | completed_record | `dfa4a1e115a3c64c3059` |
| isruc | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6979 | 0.7523 | completed_record | `957528cc4acf489e7236` |
| isruc | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.7125 | 0.7607 | completed_record | `ca5314f5e7f9840cf4d0` |
| isruc | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.6819 | 0.7424 | completed_record | `b25986bd411532e359d3` |
| isruc | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.7514 | 0.7804 | completed_record | `9005f74ffb3f7c428c35` |
| isruc | cf2_v1d192_r1 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6726 | 0.7337 | completed_record | `e5365856cfcc17a36193` |
| isruc | cf2_v1d192_r2 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6909 | 0.7469 | completed_record | `5e5020cb5a78554c30f9` |
| isruc | cf2_v1d192_r3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.7056 | 0.7516 | completed_record | `c3ebc462460c9e6d5b44` |
| isruc | cf2_v1d192_r4 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.7326 | 0.7712 | completed_record | `e125451e7663b56ca950` |
| isruc | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.7003 | 0.7614 | completed_record | `43a87e60bf73821fb9a7` |
| isruc | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6770 | 0.7481 | completed_record | `7a7f512f7495100a961e` |
| siena | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.2009 | 0.5000 | completed_record | `a8644204a6b88408edf3` |
| siena | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | pr_auc | 0.2544 | 0.5000 | completed_record | `38a92e721d6c795d538f` |
| siena | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | pr_auc | 0.2042 | 0.5000 | completed_record | `b8ae5d7719c6e78c23c5` |
| siena | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.3422 | 0.5000 | completed_record | `daa4926616917a1804ce` |
| siena | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.2691 | 0.5000 | completed_record | `4ebfa04426a4ebcedcf3` |
| siena | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.2800 | 0.6779 | completed_record | `b893615861d68c3a624e` |
| sleepedf | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6393 | 0.6094 | completed_record | `e41e57d8261842072731` |
| sleepedf | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.6397 | 0.6210 | completed_record | `f7ca19f3d58800b878ae` |
| sleepedf | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.6193 | 0.6152 | completed_record | `a2cdb42ebdc459b47d01` |
| sleepedf | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6191 | 0.6407 | completed_record | `ddd72bf19c3fbab48490` |
| sleepedf | cf2_v1d192_r1 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6535 | 0.5992 | completed_record | `9da565b44da33e21dec1` |
| sleepedf | cf2_v1d192_r2 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6491 | 0.6082 | completed_record | `8d23d6e0a47aad5dec72` |
| sleepedf | cf2_v1d192_r3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6734 | 0.6155 | completed_record | `ff98c1ac71055aa9f02b` |
| sleepedf | cf2_v1d192_r4 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6611 | 0.6306 | completed_record | `6659df687dbe56110167` |
| sleepedf | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6529 | 0.6243 | completed_record | `1f39bd384cbd88eb77d3` |
| sleepedf | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6325 | 0.6527 | completed_record | `acf19c5ae6511ec72fa5` |
| tuab | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.8839 | 0.8196 | budget_truncated | `4de79bda5dd1681a0c2f` |
| tuab | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.8839 | 0.8196 | completed_record | `5e943785fc1a8d10d4cb` |
| tuab | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | auroc | 0.8763 | 0.8045 | completed_record | `4e2d61eb6ccd0e5a42cb` |
| tuab | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | auroc | 0.8763 | 0.8045 | budget_truncated | `890516d98b8aa393b45d` |
| tuab | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | auroc | 0.8987 | 0.8293 | budget_truncated | `223dc226386e19c939e7` |
| tuab | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | auroc | 0.8877 | 0.8132 | budget_truncated | `f9a85c1ad78f21592c31` |
| tuab | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.8781 | 0.7926 | completed_record | `7249da378e6a94444e4b` |
| tuab | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.8788 | 0.8075 | budget_truncated | `fc6e7470eabf9c8ecb62` |
| tuar | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.5997 | 0.7424 | completed_record | `f2193b2716e7c9f0cf94` |
| tuar | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | cohen_kappa | 0.5778 | 0.7358 | completed_record | `f96a76d00cd44c91e5b3` |
| tuar | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | cohen_kappa | 0.5969 | 0.7425 | completed_record | `0960d3f5fed06c626517` |
| tuar | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4978 | 0.6786 | completed_record | `7dd5ea7b112e7532096d` |
| tuar | cf2_v1d192_r1 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6145 | 0.7517 | completed_record | `a00d6e523cc10d0ccc17` |
| tuar | cf2_v1d192_r2 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6000 | 0.7427 | completed_record | `6e46cbb97778f6b1f4cd` |
| tuar | cf2_v1d192_r3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6109 | 0.7496 | completed_record | `101a1d7dc2b9ee2b0d65` |
| tuar | cf2_v1d192_r4 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6224 | 0.7572 | completed_record | `c8be31d10a176d663523` |
| tuar | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6567 | 0.7821 | completed_record | `938890d32bfbcef580fe` |
| tuar | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | cohen_kappa | 0.5452 | 0.7076 | completed_record | `ffe5ebf4798ff4d43e49` |
| tuep | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.7994 | 0.6482 | completed_record | `aedde67331e56d936f15` |
| tuep | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | auroc | 0.7933 | 0.5000 | completed_record | `9d3ad8b2a853de0012a7` |
| tuep | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | auroc | 0.8034 | 0.6304 | completed_record | `f0bb4a10d818eca8b76d` |
| tuep | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | auroc | 0.7591 | 0.6295 | completed_record | `89c88d0b0c233dd4aa3f` |
| tuep | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.7967 | 0.6197 | completed_record | `bad9ff49a3e0c791a7d6` |
| tuep | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | auroc | 0.8028 | 0.5000 | completed_record | `f2f21fcad0d2bb793821` |
| tuev | cf2_v1 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6478 | 0.6252 | completed_record | `5d7ef1e221a75510c1ed` |
| tuev | cf2_v1d192 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6804 | 0.5831 | completed_record | `70e6523051ca4bb55ba3` |
| tuev | cf2_v1d192 | CF2 系列 | shared16_29421 | 2 | cohen_kappa | 0.6287 | 0.5885 | completed_record | `7d351f3f4e26b9fdf8f0` |
| tuev | cf2_v1d192_ptR | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6406 | 0.5486 | completed_record | `4aa6424d01ae15b4d63a` |
| tuev | cf2_v1d192_r1 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6578 | 0.6157 | completed_record | `3ee3900b3bde488edfb0` |
| tuev | cf2_v1d192_r2 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6894 | 0.6587 | completed_record | `aae7be73b4e80ad50f2a` |
| tuev | cf2_v1d192_r3 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6407 | 0.4901 | completed_record | `25c2a7bae7292bae7c67` |
| tuev | cf2_v1d192_r4 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.5869 | 0.4945 | completed_record | `ba0e5d0161520e247f5b` |
| tuev | cf2_v1d192own | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.5778 | 0.6054 | completed_record | `24184aca062230debb0a` |
| tuev | cf2_v1d192own | CF2 系列 | shared16_29421 | 1 | cohen_kappa | 0.6052 | 0.6124 | completed_record | `99f5e936f0ff2a19d35d` |
| tuev | cf2_v1d192own | CF2 系列 | shared16_29421 | 2 | cohen_kappa | 0.5872 | 0.5511 | completed_record | `37c71e6933d08d5e489f` |
| tuev | cf2_v1d192raw | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.5730 | 0.4786 | completed_record | `4fe116a80ed25a1b5ee6` |
| tuev | cf2_v1d192raw | CF2 系列 | shared16_29421 | 2 | cohen_kappa | 0.5356 | 0.5270 | completed_record | `10ef979b61e42d7623f9` |
| tuev | cf2_v1d256 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6792 | 0.5224 | completed_record | `26c1efda7fe6a13635e9` |
| tuev | cf2_v1d256 | CF2 系列 | shared16_29421 | 2 | cohen_kappa | 0.6661 | 0.6593 | completed_record | `d9d6b6b082b158cc48cd` |
| tuev | cf2_v1d256raw | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6009 | 0.5660 | completed_record | `4b1430a2e43abd31b030` |
| tuev | cf2_v1d256raw | CF2 系列 | shared16_29421 | 1 | cohen_kappa | 0.5809 | 0.6030 | completed_record | `1d36c7cf0cb695544ff8` |
| tuev | cf2_v1d256raw | CF2 系列 | shared16_29421 | 2 | cohen_kappa | 0.5194 | 0.4785 | completed_record | `f2cf9687812c5173aa7b` |
| tuev | cf2_v1raw | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.5456 | 0.4792 | completed_record | `6dbcb8f70ce3c0f8283a` |
| tuev | cf2_v2 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6573 | 0.6354 | completed_record | `fe027e37919a83baf441` |
| tuev | cf2_v3 | CF2 系列 | shared16_29421 | 0 | cohen_kappa | 0.6606 | 0.5371 | completed_record | `c4cbf9a4d9c01f636fae` |
| tusz | cf2_v1 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.6120 | 0.5949 | completed_record | `268851613a07dfb3726a` |
| tusz | cf2_v1d192 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.6979 | 0.6901 | completed_record | `99f4d9f70f1b53f990c0` |
| tusz | cf2_v1d192 | CF2 系列 | protocol_not_bound | 1 | pr_auc | 0.6260 | 0.6103 | completed_record | `e7c7685e3bce4fa0abc6` |
| tusz | cf2_v1d192 | CF2 系列 | protocol_not_bound | 2 | pr_auc | 0.7159 | 0.7167 | completed_record | `1246153c8837fc5e1c96` |
| tusz | cf2_v1d192_ptR | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.5610 | 0.5792 | completed_record | `e7bbf6a0696b4806d767` |
| tusz | cf2_v1d192own | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.5784 | 0.5695 | completed_record | `80eb2cc8e8cc09bd4267` |
| tusz | cf2_v1d192own | CF2 系列 | protocol_not_bound | 1 | pr_auc | 0.6115 | 0.6105 | completed_record | `27d439378acbb56d76c9` |
| tusz | cf2_v1d192own | CF2 系列 | protocol_not_bound | 2 | pr_auc | 0.6419 | 0.6862 | completed_record | `d9c97eec142739ca2e05` |
| tusz | cf2_v1d192raw | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.6347 | 0.6395 | completed_record | `330130d6bff8e030200c` |
| tusz | cf2_v1d192raw | CF2 系列 | protocol_not_bound | 1 | pr_auc | 0.6438 | 0.6185 | completed_record | `eb2b5eab632a7588d67b` |
| tusz | cf2_v1d192raw | CF2 系列 | protocol_not_bound | 2 | pr_auc | 0.6253 | 0.6574 | completed_record | `ff634518a55bcdd9a111` |
| tusz | cf2_v1d256 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.6311 | 0.5991 | completed_record | `be79ef994a3ae5d42ff3` |
| tusz | cf2_v1d256 | CF2 系列 | protocol_not_bound | 1 | pr_auc | 0.5983 | 0.6844 | completed_record | `5e2df7ccdfe9eb353c49` |
| tusz | cf2_v1d256 | CF2 系列 | protocol_not_bound | 2 | pr_auc | 0.5940 | 0.6105 | completed_record | `bb596bdf87b05db8ed39` |
| tusz | cf2_v1d256raw | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.5405 | 0.5728 | completed_record | `417f050669652cd6206a` |
| tusz | cf2_v1d256raw | CF2 系列 | protocol_not_bound | 1 | pr_auc | 0.6781 | 0.5609 | completed_record | `ecb2943cc54790944f08` |
| tusz | cf2_v1d256raw | CF2 系列 | protocol_not_bound | 2 | pr_auc | 0.6430 | 0.5812 | completed_record | `1710f0b829666ae607bd` |
| tusz | cf2_v1raw | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.5340 | 0.6333 | completed_record | `17db88fd8d6967e194e8` |
| tusz | cf2_v2 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.5907 | 0.5414 | completed_record | `460f0038a1acb660b35f` |
| tusz | cf2_v3 | CF2 系列 | protocol_not_bound | 0 | pr_auc | 0.6711 | 0.5570 | completed_record | `3b1a4df77c4823fd80ac` |

<a id="host"></a>

## 前端迁移：接 BIOT、CBraMod、LaBraM、REVE 自己的编码器（不是双轴编码器）

| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |
|---|---|---|---|---:|---|---:|---:|---|---|
| adfd | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | balanced_acc | 0.4693 | 0.4693 | completed_record | `c88e851dddf82b0bf6b7` |
| adfd | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | balanced_acc | 0.4675 | 0.4675 | completed_record | `8b2e2d3298f69a06b18b` |
| adfd | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | balanced_acc | 0.4516 | 0.4516 | completed_record | `7dcc1d78d092a05fb85f` |
| bci_iv_2a | cbramod_pacfe_pac | 前端迁移 | protocol_not_bound | 0 | balanced_acc | 0.2635 | 0.2635 | completed_record | `5b6ce1e882a0a3fda7ab` |
| bci_iv_2a | cbramod_pacfe_raw | 前端迁移 | protocol_not_bound | 0 | balanced_acc | 0.2809 | 0.2809 | completed_record | `adf3e60192b30979cac0` |
| caueeg | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | balanced_acc | 0.4552 | 0.4552 | completed_record | `1e1d2789f927d185cfe2` |
| caueeg | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | balanced_acc | 0.3333 | 0.3333 | completed_record | `5ed5a6626575402056a4` |
| caueeg | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | balanced_acc | 0.4923 | 0.4923 | completed_record | `911cdca98071b327fa1f` |
| chbmit | biot_a128_20260916 | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | — | — | operator_stopped | `b83661a5a08e0a3b1464` |
| chbmit | biot_quad16_20260915 | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.5455 | 0.5415 | completed_record | `55aae66f3b964f004f05` |
| chbmit | biot_quad_range_20260916 | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.4738 | 0.6610 | completed_record | `2f016fd4f2e244e750b1` |
| chbmit | biot_range_identity_sean | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.6852 | 0.5705 | completed_record | `66c32a65ddca3048f00e` |
| chbmit | biot_range_identity_sean | 前端迁移 | legacy_enriched_17386 | 1 | pr_auc | 0.6462 | 0.6502 | completed_record | `2c4bd33bfe0a3ade4a7f` |
| chbmit | biot_range_identity_sean | 前端迁移 | legacy_enriched_17386 | 2 | pr_auc | 0.5545 | 0.6285 | completed_record | `c5863fdfc1595e699e14` |
| chbmit | biot_range_measured_sean | 前端迁移 | legacy_enriched_17386 | 1 | pr_auc | 0.4536 | 0.6412 | completed_record | `10d38891541ca6fbce55` |
| chbmit | biot_range_measured_sean | 前端迁移 | legacy_enriched_17386 | 2 | pr_auc | 0.4651 | 0.6610 | completed_record | `df4ce8cdfbbf29af2308` |
| chbmit | biot_tfm_host_20260918 | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.6177 | 0.6050 | completed_record | `5bf4658a839954227179` |
| chbmit | cbramod_add_cpl | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.4650 | 0.6591 | completed_record | `21a0278531ff93bbf6ea` |
| chbmit | cbramod_add_cpl | 前端迁移 | legacy_enriched_17386 | 1 | pr_auc | 0.4414 | 0.6464 | completed_record | `4f5a405694294f2bc2bd` |
| chbmit | cbramod_add_cpl | 前端迁移 | legacy_enriched_17386 | 2 | pr_auc | 0.3141 | 0.5813 | completed_record | `976ca03f1ce8a58863fa` |
| chbmit | cbramod_add_raw | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.3406 | 0.6151 | completed_record | `838ca07158185527d08c` |
| chbmit | cbramod_add_raw | 前端迁移 | legacy_enriched_17386 | 1 | pr_auc | 0.5137 | 0.6554 | completed_record | `49fd99aec5a4733fd772` |
| chbmit | cbramod_add_raw | 前端迁移 | legacy_enriched_17386 | 2 | pr_auc | 0.4505 | 0.6550 | completed_record | `cb7bf39aaf99109d0e6c` |
| chbmit | cbramod_pacfe_pac | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.5079 | 0.5000 | completed_record | `5c7c3b5b487aef944742` |
| chbmit | cbramod_pacfe_raw | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.5079 | 0.5000 | completed_record | `c1b134c158ca2f9ec475` |
| chbmit | cbramod_range_measured_sean | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.2738 | 0.5832 | completed_record | `8c6d6e24496341fd0a74` |
| chbmit | labram_crofremo | 前端迁移 | legacy_enriched_17386 | 0 | pr_auc | 0.3771 | 0.6355 | budget_truncated | `fc57e525000b0e20f75c` |
| chbmit | labram_crofremo | 前端迁移 | legacy_enriched_17386 | 1 | pr_auc | 0.3189 | 0.5831 | budget_truncated | `a100886e129c69abfb80` |
| chbmit | labram_crofremo | 前端迁移 | legacy_enriched_17386 | 2 | pr_auc | 0.4378 | 0.6085 | budget_truncated | `d14f66d945cdf6837d7c` |
| iiic | biot_quad16_20260915 | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3908 | 0.4954 | completed_record | `b139b85d03b4fbdadb03` |
| iiic | biot_quad_range_20260916 | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3996 | 0.5020 | completed_record | `e4de08593e367d9446ad` |
| iiic | biot_range_identity_sean | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.2786 | 0.3920 | completed_record | `90dbaddcada5b0db60bd` |
| iiic | biot_range_identity_sean | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.2806 | 0.3968 | completed_record | `a00568ad4c6126b714da` |
| iiic | biot_range_identity_sean | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.2443 | 0.3641 | completed_record | `617139f7e9506e36479a` |
| iiic | biot_range_measured_sean | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3665 | 0.4693 | completed_record | `66abd3ae72adf93bc72c` |
| iiic | biot_range_measured_sean | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.3900 | 0.4945 | completed_record | `68d8758b68e5a7e0d0fd` |
| iiic | biot_tfm_host_20260918 | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3456 | 0.4539 | completed_record | `acd40469d0207721b6a7` |
| iiic | biot_tfm_host_20260918 | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3620 | 0.4661 | completed_record | `4e417d669ba42cd3c269` |
| iiic | biot_tfm_host_20260918_s1 | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | — | — | incomplete_status_unknown | `1660d59d6c8ef4cad5e8` |
| iiic | biot_tfm_host_20260918_s2 | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | — | — | incomplete_status_unknown | `4a9465a2ac90ad8f82b1` |
| iiic | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3962 | 0.4919 | completed_record | `faa4236887d6eed4995a` |
| iiic | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3884 | 0.4847 | completed_record | `99331fbd749f31c57738` |
| iiic | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.4074 | 0.5020 | completed_record | `68c0873474d6830eb736` |
| iiic | cbramod_add_raw | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3815 | 0.4798 | completed_record | `1244bad1ae2bc6fd8a36` |
| iiic | cbramod_add_raw | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3968 | 0.4931 | completed_record | `5861f99309db3d7319e7` |
| iiic | cbramod_add_raw | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.3777 | 0.4769 | completed_record | `f3717665f432a39dad8c` |
| iiic | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.2991 | 0.4102 | completed_record | `dd9bc2a831299f33b6fa` |
| iiic | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3108 | 0.4198 | completed_record | `9b424c828cd00a61bc9a` |
| iiic | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.3202 | 0.4297 | completed_record | `36b5cd04873c02ccffd9` |
| iiic | cbramod_ptc_ds4 | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3567 | 0.4606 | completed_record | `c17e8d74f9800b78af35` |
| iiic | cbramod_quad16_20260915 | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.4160 | 0.5160 | completed_record | `6b41cef7061e3d2c344c` |
| iiic | cbramod_quad_range_20260916 | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3780 | 0.4740 | completed_record | `d143030ae0ee3a08829b` |
| iiic | cbramod_range_measured_sean | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3856 | 0.4832 | completed_record | `2cb9f0093b956b3478e8` |
| iiic | cbramod_range_measured_sean | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.3816 | 0.4763 | completed_record | `8c7aeb2c252e184a2556` |
| iiic | labram_crofremo | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.4202 | 0.5183 | completed_record | `319116c948d2cd545a37` |
| iiic | labram_crofremo | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3920 | 0.4896 | completed_record | `9bd5eca8e75a10670850` |
| iiic | labram_crofremo | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.3826 | 0.4853 | completed_record | `3db21930a6651cda6798` |
| iiic | reve_crofremo | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.3774 | 0.4801 | completed_record | `e272064f854b00ea41c0` |
| iiic | reve_crofremo | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.3624 | 0.4697 | completed_record | `bd2a18330d360f5178a1` |
| iiic | reve_crofremo | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.3854 | 0.4874 | completed_record | `af8b1b924a42fffc5aac` |
| isruc | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.5217 | 0.6164 | completed_record | `585b32e3a9a55e2426cb` |
| isruc | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.5300 | 0.6364 | completed_record | `5298b294cb3219513aea` |
| isruc | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.4781 | 0.5920 | completed_record | `5bcdbdb4fe89a8d42ef5` |
| siena | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.0426 | 0.5000 | completed_record | `3d8f3f422b5ccb711026` |
| siena | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | pr_auc | 0.1815 | 0.5000 | completed_record | `e194246d01af691c2988` |
| siena | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | pr_auc | 0.0428 | 0.5000 | completed_record | `7c7eb599d2a2f21fb528` |
| sleepedf | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.6084 | 0.6138 | completed_record | `5df628c6c75889233152` |
| sleepedf | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.6092 | 0.5974 | completed_record | `a6da5e91b4e9e98e4f15` |
| sleepedf | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.6075 | 0.5951 | completed_record | `caca59d6456ab645329f` |
| tuab | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | auroc | 0.8617 | 0.7770 | completed_record | `7832c50aed8a5a69dff1` |
| tuab | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | auroc | 0.8541 | 0.7739 | completed_record | `a1eefc6a5973d0b30d0a` |
| tuab | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | auroc | 0.8563 | 0.7786 | completed_record | `987b9cb1d0a2ff89d9f0` |
| tuar | cbramod_add_cplpre | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.5877 | 0.7374 | completed_record | `6ad34328b4b8b11794f5` |
| tuar | cbramod_add_rawpre | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.6811 | 0.7927 | completed_record | `7f24bc809826a8449a16` |
| tuep | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 0 | auroc | 0.6496 | 0.6129 | completed_record | `290d079cbb533aa4a376` |
| tuep | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 1 | auroc | 0.6692 | 0.6173 | completed_record | `18bfb863f73cd54cf356` |
| tuep | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 2 | auroc | 0.6049 | 0.5958 | completed_record | `05a93b4f820779cca9b6` |
| tuep | cbramod_add_raw | 前端迁移 | protocol_not_bound | 0 | auroc | 0.5929 | 0.6062 | completed_record | `1a9dd5ec3d4dfd2ae582` |
| tuep | cbramod_add_raw | 前端迁移 | protocol_not_bound | 1 | auroc | 0.6645 | 0.6023 | completed_record | `7efaf221f7aed8546835` |
| tuep | cbramod_add_raw | 前端迁移 | protocol_not_bound | 2 | auroc | 0.5762 | 0.5990 | completed_record | `ff95e9768ab5993d0af8` |
| tuep | cbramod_crofremo | 前端迁移 | protocol_not_bound | 0 | auroc | 0.6002 | 0.6198 | completed_record | `7d872c4eb2892ea74a83` |
| tuep | cbramod_crofremo | 前端迁移 | protocol_not_bound | 1 | auroc | 0.6257 | 0.6183 | completed_record | `607a5ea162f0780dcc03` |
| tuep | cbramod_crofremo | 前端迁移 | protocol_not_bound | 2 | auroc | 0.6732 | 0.6081 | completed_record | `98f7c9538c7641036677` |
| tuev | biot_a128_20260916 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5692 | 0.5157 | completed_record | `77c5b3367c3e881d6148` |
| tuev | biot_a128_20260916 | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.6329 | 0.4867 | completed_record | `fce04d2da46ff9ac1e8f` |
| tuev | biot_quad16_20260915 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5560 | 0.5819 | completed_record | `a0bc388f9e10e532a5b8` |
| tuev | biot_quad_range_20260916 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5961 | 0.5171 | completed_record | `c224bf70dfb8f34b0d3c` |
| tuev | biot_range_identity_sean | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.3999 | 0.4317 | completed_record | `a648caa6f8503d41cbfe` |
| tuev | biot_range_identity_sean | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.3850 | 0.3918 | completed_record | `5bb5420d490dbe52ff1c` |
| tuev | biot_range_identity_sean | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.4430 | 0.4173 | completed_record | `58cb1fab54a2e98b0364` |
| tuev | biot_range_measured_sean | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.5829 | 0.5202 | completed_record | `e9622af3887a49819b8b` |
| tuev | biot_range_measured_sean | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.6527 | 0.5521 | completed_record | `57b506accee5e966099b` |
| tuev | biot_tfm_host_20260918 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.4365 | 0.4302 | completed_record | `a39f4b605324eba68bd5` |
| tuev | biot_tfm_host_20260918 | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.4715 | 0.4414 | completed_record | `11490c20ca280e872636` |
| tuev | biot_tfm_host_20260918 | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.4377 | 0.4146 | completed_record | `74eaf6aae711f89121b6` |
| tuev | cbramod_a128_20260916 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6171 | 0.5773 | completed_record | `111a124d6530e7862c01` |
| tuev | cbramod_add_cpl | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6407 | 0.6019 | completed_record | `8aa1ff78da7fbdaf8601` |
| tuev | cbramod_add_cpl | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.6536 | 0.6169 | completed_record | `892d30d79f07273507ab` |
| tuev | cbramod_add_cpl | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.6073 | 0.5899 | completed_record | `9301e09fd193bb5d8a63` |
| tuev | cbramod_add_cplmean | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6419 | 0.5839 | completed_record | `c96b9083065fd1c013f9` |
| tuev | cbramod_add_cplpre | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6233 | 0.6658 | completed_record | `1a0095c615dd04c7d80a` |
| tuev | cbramod_add_raw | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5956 | 0.6075 | completed_record | `b92f3451b71f885d2ca2` |
| tuev | cbramod_add_raw | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.5760 | 0.6033 | completed_record | `c711a90fe7f2424f5a83` |
| tuev | cbramod_add_raw | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.5810 | 0.5603 | completed_record | `7b14054daeb6653edd7f` |
| tuev | cbramod_add_rawpre | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5719 | 0.5949 | completed_record | `a6797db2008f966a3e05` |
| tuev | cbramod_crofremo | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6160 | 0.6220 | completed_record | `94011c2af2e3e6a89ae0` |
| tuev | cbramod_crofremo | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.6065 | 0.5735 | completed_record | `93cef8923fbe97ce4758` |
| tuev | cbramod_crofremo | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.6120 | 0.5864 | completed_record | `fd5912864f19acfa9e30` |
| tuev | cbramod_crofremo_bands | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6322 | 0.6204 | completed_record | `764c2ee16b80f1b08468` |
| tuev | cbramod_crofremo_bands | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.6281 | 0.5535 | completed_record | `a3f9a1dbffc8f835716a` |
| tuev | cbramod_crofremo_bands | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.6054 | 0.6001 | completed_record | `c370b5354f4a349e6a7b` |
| tuev | cbramod_pacfe_pac | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6280 | 0.5719 | completed_record | `fdcc7dcebedb4e2594b0` |
| tuev | cbramod_pacfe_raw | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6040 | 0.5724 | completed_record | `43656b347fe2393690f6` |
| tuev | cbramod_paclockfe | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6280 | 0.5719 | completed_record | `ece74061d434df304559` |
| tuev | cbramod_ptc_ds4 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6536 | 0.5693 | completed_record | `53e136797eb2814b034b` |
| tuev | cbramod_ptc_tuegc_140k_gate | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5855 | 0.5656 | completed_record | `37bcb4ed12970e6349e7` |
| tuev | cbramod_quad16_20260915 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6533 | 0.6264 | completed_record | `55fbfa88edd2064daa2a` |
| tuev | cbramod_quad_range_20260916 | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.6133 | 0.5210 | completed_record | `ffabf1d980267c7e1ecd` |
| tuev | cbramod_range_identity_sean | 前端迁移 | shared16_29421 | 2 | cohen_kappa | — | — | incomplete_status_unknown | `b5e6e96deadd7fa166c3` |
| tuev | cbramod_range_measured_sean | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.5372 | 0.5412 | completed_record | `e8622ac70ec988a0ab71` |
| tuev | cbramod_range_measured_sean | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.6108 | 0.5559 | completed_record | `5941e653b0a08f5cb1c9` |
| tuev | cbramod_rawfe_bands | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5953 | 0.5725 | completed_record | `0d0348bae0a2e97c2f17` |
| tuev | labram_crofremo | 前端迁移 | protocol_not_bound | 0 | cohen_kappa | 0.5220 | 0.3734 | completed_record | `7ef6154d09061dfd8960` |
| tuev | labram_crofremo | 前端迁移 | protocol_not_bound | 1 | cohen_kappa | 0.4827 | 0.3914 | completed_record | `3fa7f7d0aed5655b1879` |
| tuev | labram_crofremo | 前端迁移 | protocol_not_bound | 2 | cohen_kappa | 0.5027 | 0.3715 | completed_record | `729d5989c2d38d95049c` |
| tuev | reve_crofremo | 前端迁移 | shared16_29421 | 0 | cohen_kappa | 0.5437 | 0.5231 | completed_record | `1d318f4cfe9f5dfc9669` |
| tuev | reve_crofremo | 前端迁移 | shared16_29421 | 1 | cohen_kappa | 0.5966 | 0.5859 | completed_record | `9f3467f2d21650e2b0de` |
| tuev | reve_crofremo | 前端迁移 | shared16_29421 | 2 | cohen_kappa | 0.5282 | 0.5153 | completed_record | `114eead9f94dcce7ae06` |
| tusz | biot_range_identity_sean | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.3914 | 0.5503 | completed_record | `4aa12c685b849f03a399` |
| tusz | biot_range_measured_sean | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.3958 | 0.5165 | completed_record | `42cee98bb3a2f133ab23` |
| tusz | biot_tfm_host_20260918 | 前端迁移 | protocol_not_bound | 0 | pr_auc | — | — | incomplete_status_unknown | `afd2c2a57738600ff051` |
| tusz | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.3839 | 0.5335 | completed_record | `c66909241a891980d3fe` |
| tusz | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 1 | pr_auc | 0.4106 | 0.5439 | completed_record | `b337da24bfd3b77d68de` |
| tusz | cbramod_add_cpl | 前端迁移 | protocol_not_bound | 2 | pr_auc | 0.4423 | 0.5617 | completed_record | `dcc1cd7956f2044afcec` |
| tusz | cbramod_add_cplmean | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.3793 | 0.5658 | completed_record | `8ad9543792cc9b1c3758` |
| tusz | cbramod_add_raw | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.4762 | 0.5527 | completed_record | `48ee248b87b0acfe5246` |
| tusz | cbramod_add_raw | 前端迁移 | protocol_not_bound | 1 | pr_auc | 0.4196 | 0.5631 | completed_record | `3f965c73409dc9879b90` |
| tusz | cbramod_add_raw | 前端迁移 | protocol_not_bound | 2 | pr_auc | 0.4744 | 0.6072 | completed_record | `dfa198f2435bdb93819b` |
| tusz | cbramod_crofremo_bands | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.4747 | 0.6564 | completed_record | `bc5f4bde5caf5fe20a4d` |
| tusz | cbramod_crofremo_bands | 前端迁移 | protocol_not_bound | 1 | pr_auc | 0.3950 | 0.5676 | budget_truncated | `a105973e0f5fb9aaa099` |
| tusz | cbramod_crofremo_bands | 前端迁移 | protocol_not_bound | 2 | pr_auc | 0.3931 | 0.5793 | budget_truncated | `21c309262cc2d7ce42f6` |
| tusz | cbramod_range_measured_sean | 前端迁移 | protocol_not_bound | 0 | pr_auc | — | — | incomplete_status_unknown | `1a41fa1a998a0dedff35` |
| tusz | cbramod_rawfe_bands | 前端迁移 | protocol_not_bound | 0 | pr_auc | 0.4223 | 0.5290 | completed_record | `bbc54fae575b8aa250c4` |

<a id="grid"></a>

## 早期网格编码器（时间 / 逐带电极，没有跨带混合，不是双轴）

| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |
|---|---|---|---|---:|---|---:|---:|---|---|
| adfd | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | balanced_acc | 0.4982 | 0.4982 | completed_record | `696b6d3ec04d855a0568` |
| adfd | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | balanced_acc | 0.4667 | 0.4667 | completed_record | `eefe50b98a03bdb7a69e` |
| caueeg | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | balanced_acc | 0.5378 | 0.5378 | completed_record | `ea143af31437ad23db50` |
| caueeg | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | balanced_acc | 0.5407 | 0.5407 | completed_record | `aa3119ed5b06bdfc46aa` |
| chbmit | cf2_v0 | CF2 v0 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.5693 | 0.5362 | completed_record | `fcd5b5d3011e3045cd66` |
| chbmit | cf2_v0d192 | CF2 v0 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.6302 | 0.5000 | completed_record | `dd3dc276ab0e093d3a88` |
| chbmit | cf2_v0d192cs | CF2 v0 系列 | legacy_enriched_17386 | 0 | pr_auc | 0.5133 | 0.5362 | completed_record | `94247f377eaa9ad3223f` |
| iiic | cf2_v0 | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4353 | 0.5268 | completed_record | `c1b36be66d7a492fcf20` |
| iiic | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4577 | 0.5489 | completed_record | `ef185510a22e92bab50e` |
| iiic | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.4475 | 0.5380 | completed_record | `ea7c5baa275eff64788d` |
| isruc | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6959 | 0.7568 | completed_record | `249d8203ae833779e34c` |
| isruc | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6825 | 0.7522 | completed_record | `9428714b530b222ad406` |
| siena | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | pr_auc | 0.2393 | 0.5000 | completed_record | `d649382f928f64048e23` |
| siena | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | pr_auc | 0.3982 | 0.6790 | completed_record | `5daebda59938358438f4` |
| sleepedf | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6099 | 0.5796 | completed_record | `8e9ce7cb9a00c9b0838c` |
| sleepedf | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6144 | 0.5750 | completed_record | `e973b98801f721300aea` |
| tuab | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | auroc | 0.8784 | 0.7953 | completed_record | `c643e8f72a38c08eeeee` |
| tuab | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | auroc | 0.8881 | 0.8123 | completed_record | `033d8b4499a27e956b0d` |
| tuar | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6237 | 0.7612 | completed_record | `df8b184d9d74c727ab1b` |
| tuar | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | cohen_kappa | 0.6261 | 0.7609 | completed_record | `8bc46230211f3499fd5e` |
| tuep | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | auroc | 0.8124 | 0.6998 | completed_record | `5cb6edb331b7b37a6c5c` |
| tuep | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | auroc | 0.8118 | 0.5889 | completed_record | `f9a205494a0af8875bb4` |
| tuev | cf2_v0 | CF2 v0 系列 | shared16_29421 | 0 | cohen_kappa | 0.6584 | 0.5301 | completed_record | `d8d37301a2059784b5d5` |
| tuev | cf2_v0d192 | CF2 v0 系列 | shared16_29421 | 0 | cohen_kappa | 0.6896 | 0.5957 | completed_record | `5459377292707a8cd8be` |
| tuev | cf2_v0d192cs | CF2 v0 系列 | shared16_29421 | 0 | cohen_kappa | 0.7207 | 0.6540 | completed_record | `2f51abf03ac68fa4b857` |
| tusz | cf2_v0 | CF2 v0 系列 | protocol_not_bound | 0 | pr_auc | 0.6438 | 0.5814 | completed_record | `947eb4fdaa7feb6734b0` |
| tusz | cf2_v0d192 | CF2 v0 系列 | protocol_not_bound | 0 | pr_auc | 0.6115 | 0.6152 | completed_record | `05a62c1de050dd303adc` |
| tusz | cf2_v0d192cs | CF2 v0 系列 | protocol_not_bound | 0 | pr_auc | 0.6429 | 0.5875 | completed_record | `315242425c0bc2721c95` |
