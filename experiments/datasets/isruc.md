# ISRUC 实验记录

[返回总入口](../README.md)

共 90 条记录。[完整精度及来源 CSV](isruc.csv)。
同一表中的数据协议、模型版本和训练配置可能不同，请先核对协议；本页不选择最佳 seed、不合并跨协议成绩。
空白表示原记录缺失；没有测试结果的训练记录保留空白。显示六位小数，CSV 保留原始精度。

## protocol_not_bound（87 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `249d8203ae833779e34c` | Duplex<br>isruc-cf2_v0d192 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.695901 |  |  |  | 0.756802 | 0.753905 |
| `9428714b530b222ad406` | Duplex<br>isruc-cf2_v0d192cs | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.682542 |  |  |  | 0.752164 | 0.743337 |
| `43a87e60bf73821fb9a7` | Duplex<br>isruc-cf2_v1d256 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.700262 |  |  |  | 0.761389 | 0.766791 |
| `9005f74ffb3f7c428c35` | Duplex-F192<br>isruc-cf2_v1d192_ptR | checkpoint_loaded | 0 | completed_record<br>clinical_run | 0.751418 |  |  |  | 0.780431 | 0.807365 |
| `957528cc4acf489e7236` | Duplex-F192<br>isruc-cf2_v1d192 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.697929 |  |  |  | 0.752288 | 0.757421 |
| `ca5314f5e7f9840cf4d0` | Duplex-F192<br>isruc-cf2_v1d192 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.712519 |  |  |  | 0.760685 | 0.769763 |
| `b25986bd411532e359d3` | Duplex-F192<br>isruc-cf2_v1d192 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.681874 |  |  |  | 0.742412 | 0.745654 |
| `e5365856cfcc17a36193` | Duplex-F192<br>isruc-cf2_v1d192_r1 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.672623 |  |  |  | 0.733700 | 0.734364 |
| `5e5020cb5a78554c30f9` | Duplex-F192<br>isruc-cf2_v1d192_r2 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.690903 |  |  |  | 0.746911 | 0.749992 |
| `c3ebc462460c9e6d5b44` | Duplex-F192<br>isruc-cf2_v1d192_r3 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.705592 |  |  |  | 0.751604 | 0.762416 |
| `e125451e7663b56ca950` | Duplex-F192<br>isruc-cf2_v1d192_r4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.732601 |  |  |  | 0.771166 | 0.789845 |
| `7a7f512f7495100a961e` | Duplex-F192<br>isruc-cf2_v3 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.677020 |  |  |  | 0.748118 | 0.740354 |
| `bb3b9758768984586dd5` | Quad-Range<br>isruc-range_twoaxis_measured_20260917 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.768046 |  |  |  | 0.792112 | 0.819753 |
| `656adfd07aed74d9d624` | Quad-Range<br>isruc-range_twoaxis_measured_m200_20260917 | not_explicitly_recorded | 0 | operator_stopped<br>training_progress |  |  |  |  |  |  |
| `a6deedcf034e1f887cfa` | Quad-Range<br>isruc-twoaxis_aac_torch_20261124 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.744620 |  |  |  | 0.777425 | 0.799741 |
| `8d7ac7a2256b3c484606` | Quad-Range / identity<br>isruc-twoaxis_identity_torch_20261203 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.758049 |  |  |  | 0.786136 | 0.815451 |
| `5fec6ede9c349fe58ada` | biot<br>isruc-biot_prest16 | checkpoint_loaded | 0 | completed_record<br>clinical_run | 0.738166 |  |  |  | 0.767614 | 0.786622 |
| `abebf42fc7516567b10b` | biot<br>isruc-biot_prest16 | checkpoint_loaded | 1 | completed_record<br>clinical_run | 0.730014 |  |  |  | 0.769031 | 0.784270 |
| `41d1bddf6540be97eb6a` | biot<br>isruc-biot_prest16 | checkpoint_loaded | 2 | completed_record<br>clinical_run | 0.740946 |  |  |  | 0.776725 | 0.788930 |
| `eb74f7134de5520a04c9` | biot<br>isruc-biot_hop50 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.729722 |  |  |  | 0.762608 | 0.781242 |
| `1535ee4860ad59857532` | biot<br>isruc-biot_hop50 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.736666 |  |  |  | 0.773487 | 0.791685 |
| `020364bd27dbc7da3acd` | biot<br>isruc-biot_hop50 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.736671 |  |  |  | 0.758994 | 0.798368 |
| `5806e33124609497651e` | biot<br>isruc-biot_scratch | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.736123 |  |  |  | 0.762226 | 0.790563 |
| `de41450d2d22b60535f8` | biot<br>isruc-biot_scratch | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.742145 |  |  |  | 0.773720 | 0.795438 |
| `b9e71ff85fb57922bdd5` | biot<br>isruc-biot_scratch | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.735225 |  |  |  | 0.756678 | 0.796900 |
| `31586bed735024cb425b` | biot<br>isruc-biot_tok100 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.726004 |  |  |  | 0.762057 | 0.782264 |
| `85504b34d984ba840a2c` | biot<br>isruc-biot_tok100 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.745787 |  |  |  | 0.773066 | 0.804430 |
| `86b30987573a8b49754b` | biot<br>isruc-biot_tok100 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.728113 |  |  |  | 0.760775 | 0.785878 |
| `e4eb2b3e3e27b5b79ca9` | cbramod<br>isruc-cbramod_pac | pretrained | 0 | completed_record<br>clinical_run | 0.726076 |  |  |  | 0.763516 | 0.786986 |
| `60d3dd18a4b5cf9d13b6` | cbramod<br>isruc-cbramod_pac | pretrained | 1 | completed_record<br>clinical_run | 0.717004 |  |  |  | 0.760843 | 0.780281 |
| `fbb58cc8b36905d64d9a` | cbramod<br>isruc-cbramod_pac | pretrained | 2 | completed_record<br>clinical_run | 0.711920 |  |  |  | 0.772267 | 0.771352 |
| `00427143de4317f314b1` | cbramod<br>isruc-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.747596 |  |  |  | 0.777935 | 0.805923 |
| `e1d8e2dc51ee9b4eb3a2` | cbramod<br>isruc-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.749752 |  |  |  | 0.767085 | 0.806385 |
| `f0f82edab9f62c7801d9` | cbramod<br>isruc-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.760874 |  |  |  | 0.795330 | 0.816125 |
| `189dc623d1fc3014376d` | cbramod<br>isruc-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.762525 |  |  |  | 0.792167 | 0.816771 |
| `6023bebd91fe7e44a778` | cbramod<br>isruc-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.751270 |  |  |  | 0.778300 | 0.810035 |
| `f4540723978abca55ca8` | cbramod<br>isruc-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.755813 |  |  |  | 0.785712 | 0.810331 |
| `291b6041f43e8b6e3418` | cbramod<br>isruc-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.735900 |  |  |  | 0.774934 | 0.796099 |
| `3c508278c9e30654c479` | cbramod<br>isruc-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.751929 |  |  |  | 0.782593 | 0.808907 |
| `f6f509ebe0b6192dd185` | cbramod<br>isruc-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.725072 |  |  |  | 0.767876 | 0.790552 |
| `b2c5c99d18eb1986bfbe` | cbramod<br>isruc-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.659141 |  |  |  | 0.704186 | 0.723319 |
| `c86c0c8e0804d403405b` | cbramod<br>isruc-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.694742 |  |  |  | 0.744740 | 0.757993 |
| `ddb35adef5ad10729add` | cbramod<br>isruc-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.708817 |  |  |  | 0.735905 | 0.769049 |
| `68c64e224de7f4553dc9` | cbramod<br>isruc-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.685853 |  |  |  | 0.729336 | 0.756540 |
| `6f5b57e05395f8aeba0a` | cbramod<br>isruc-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.701396 |  |  |  | 0.731586 | 0.762212 |
| `e576174982d1f41025a4` | cbramod<br>isruc-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.693025 |  |  |  | 0.739852 | 0.755556 |
| `4a0ab38691266c4a5cdd` | cbramod<br>isruc-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.704912 |  |  |  | 0.743890 | 0.770780 |
| `7a0672574729080f2943` | cbramod<br>isruc-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.718871 |  |  |  | 0.754624 | 0.782112 |
| `e1f8318960d93f949d05` | cbramod<br>isruc-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.653218 |  |  |  | 0.708589 | 0.729143 |
| `585b32e3a9a55e2426cb` | cbramod_paclockfe宿主转接<br>isruc-cbramod_crofremo | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.521702 |  |  |  | 0.616411 | 0.631125 |
| `5298b294cb3219513aea` | cbramod_paclockfe宿主转接<br>isruc-cbramod_crofremo | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.530036 |  |  |  | 0.636412 | 0.627913 |
| `5bcdbdb4fe89a8d42ef5` | cbramod_paclockfe宿主转接<br>isruc-cbramod_crofremo | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.478055 |  |  |  | 0.591974 | 0.591052 |
| `3b0b5c54a54e2134e3af` | cnn_transformer<br>isruc-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.759500 |  |  |  | 0.794149 | 0.809595 |
| `316d64d13d3b9b34c74d` | cnn_transformer<br>isruc-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.745557 |  |  |  | 0.789757 | 0.801783 |
| `f613fc7102f109d8ed9c` | cnn_transformer<br>isruc-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.754394 |  |  |  | 0.791637 | 0.806024 |
| `05fd148a3014ab2e53c6` | contrawr<br>isruc-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.758402 |  |  |  | 0.795853 | 0.813422 |
| `f3cafbd77e0e396e45d3` | contrawr<br>isruc-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.749453 |  |  |  | 0.793910 | 0.803766 |
| `3bbad71c41a0b602cc60` | contrawr<br>isruc-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.748207 |  |  |  | 0.794433 | 0.801625 |
| `7030120e76033360ed3c` | eegpt<br>isruc-eegpt_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.711128 |  |  |  | 0.748616 | 0.770606 |
| `13e03541be3de1fb9895` | eegpt<br>isruc-eegpt_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.712698 |  |  |  | 0.757240 | 0.772419 |
| `afb45b76e5a754c014d8` | eegpt<br>isruc-eegpt_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.676589 |  |  |  | 0.710154 | 0.733529 |
| `9ba79eaf53972f1d8ee1` | ffcl<br>isruc-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.725223 |  |  |  | 0.765711 | 0.778953 |
| `315da6715de92e418f54` | ffcl<br>isruc-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.724349 |  |  |  | 0.767304 | 0.787614 |
| `d26bd74393d869f5a256` | ffcl<br>isruc-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.751580 |  |  |  | 0.783877 | 0.800454 |
| `23781ea386c6870e1efe` | labram<br>isruc-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.737618 |  |  |  | 0.766805 | 0.794156 |
| `860b1673adc9d250d998` | labram<br>isruc-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.735192 |  |  |  | 0.765839 | 0.792238 |
| `25048aa76ce70e60a42b` | labram<br>isruc-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.746179 |  |  |  | 0.774948 | 0.798884 |
| `abadb78ba1acef02f6c9` | labram<br>isruc-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.753758 |  |  |  | 0.783587 | 0.805576 |
| `0dbd26655ae974305832` | labram<br>isruc-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.748797 |  |  |  | 0.779241 | 0.805013 |
| `d97d853c8894e56e1062` | labram<br>isruc-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.718283 |  |  |  | 0.754546 | 0.778517 |
| `cca2d9f34c249129cc2b` | labram<br>isruc-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.597207 |  |  |  | 0.647543 | 0.671698 |
| `ec75ec8444fcb444c9b3` | labram<br>isruc-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.630137 |  |  |  | 0.674302 | 0.706661 |
| `ffcb7025a7d28fec3a1f` | labram<br>isruc-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.597987 |  |  |  | 0.646401 | 0.675211 |
| `0dedafe5e754315cfc54` | labram<br>isruc-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.600862 |  |  |  | 0.651604 | 0.685333 |
| `aacf740ce648ffca517d` | labram<br>isruc-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.608429 |  |  |  | 0.645781 | 0.681637 |
| `01fa220a515babde03b3` | labram<br>isruc-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.596632 |  |  |  | 0.644563 | 0.676045 |
| `48894953be4636352689` | labram<br>isruc-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.632179 |  |  |  | 0.678034 | 0.705512 |
| `4e7fbeb8a99776c51199` | reve<br>isruc-reve_scratch_rebuild20261021 | scratch | 0 | completed_record<br>clinical_run | 0.684936 |  |  |  | 0.748701 | 0.753360 |
| `0998ebadfb159cb2a476` | sparcnet<br>isruc-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.728605 |  |  |  | 0.772233 | 0.786026 |
| `53615e6990d03f204b16` | sparcnet<br>isruc-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.718465 |  |  |  | 0.773131 | 0.779390 |
| `fdba8939b8455ac89289` | sparcnet<br>isruc-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.756460 |  |  |  | 0.791732 | 0.805951 |
| `e35a6df2724e43741462` | st_transformer<br>isruc-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.548803 |  |  |  | 0.617938 | 0.638609 |
| `df3bcc55e97806596324` | st_transformer<br>isruc-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.321679 |  |  |  | 0.481912 | 0.417673 |
| `6897f4e28f2b6da2f3d6` | st_transformer<br>isruc-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.307623 |  |  |  | 0.471297 | 0.421500 |
| `25a9f6a8a60e7a586b15` | tfm<br>isruc-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.714368 |  |  |  | 0.747510 | 0.779427 |
| `915e12ec0bf5d637020c` | tfm<br>isruc-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.708439 |  |  |  | 0.731172 | 0.769254 |
| `8a9a1099ff991ae24a9f` | tfm<br>isruc-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.707658 |  |  |  | 0.741185 | 0.772188 |

## validation_10p_9360w_validation_best（3 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `5f717436298d08f9a9d6` | Couplet 五频带 / unsplit<br>couplet-base-isruc | scratch | 0 | completed_validation_only<br>validation_receipt<br>L19 验证 cohen_kappa (validation_best) 0.758705 |  |  |  |  |  |  |
| `986642d3312a730aeed0` | Couplet 五频带 / unsplit<br>couplet-base-isruc | scratch | 1 | completed_validation_only<br>validation_receipt<br>L19 验证 cohen_kappa (validation_best) 0.769239 |  |  |  |  |  |  |
| `a8f6ea5002fbc7c96f23` | Couplet 五频带 / unsplit<br>couplet-base-isruc | scratch | 2 | completed_validation_only<br>validation_receipt<br>L19 验证 cohen_kappa (validation_best) 0.765137 |  |  |  |  |  |  |
