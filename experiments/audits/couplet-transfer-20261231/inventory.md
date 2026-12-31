# 跨库现有权重

仅清点，未计算跨库分数。每行都是两轴，采用保存的 best.pt，对应本库六类验证 κ 首个最高点。轮号从 1 起，按种子顺序列出。线性短配方虽然训练时配置为 terminal，也同时保留验证最优权重。表中列的是后者，已与 validation_result.json 逐份比对。L14 的种子 3–5 和 6、7 仅供历史参照，不与 0–2 强配。

| 训练库 | 分词及对照 | 轮数 | 种子 | 验证最高轮 | 验证 κ | 主机与目录 | 拟评分 |
|---|---|---|---|---|---|---|---|
| IIIC | 线性分块 | 3 | 0 / 1 / 2 | 3 / 3 / 2 | 0.5035 / 0.4852 / 0.4997 | torch CFM4EEG-couplet-wave-20261229/recipe/couplet-recipe-iiic-e3-off | 是 |
| IIIC | 线性分块 | 20 | 0 / 1 / 2 | 4 / 9 / 3 | 0.5025 / 0.4889 / 0.5142 | torch CFM4EEG-couplet-wave-20261229/runs/couplet-wave-iiic-off | 是 |
| IIIC | 五带不拆 | 20 | 0 / 1 / 2 | 12 / 13 / 7 | 0.5704 / 0.5687 / 0.5576 | 145 c1-score-20261231/models/couplet-base-iiic | 是 |
| IIIC | 旋转 | 20 | 0 | 17 | 0.5388 | amd …/runs/iiic-range_twoaxis_measured_20260917 | 是 |
| IIIC | 不旋转 | 20 | 0 | 7 | 0.5629 | torch CFM4EEG-identity-20261203/runs/iiic-twoaxis_identity_torch_20261203 | 是 |
| IIIC | 线性分块 | 5 | 0 / 1 / 2 | 4 / 5 / 3 | 0.5081 / 0.5007 / 0.5132 | torch CFM4EEG-couplet-wave-20261229/recipe/couplet-recipe-iiic-e5-off | 仅清点 |
| IIIC | 线性分块 | 10 | 0 / 1 / 2 | 4 / 5 / 3 | 0.5022 / 0.4982 / 0.5143 | torch CFM4EEG-couplet-wave-20261229/recipe/couplet-recipe-iiic-e10-off | 仅清点 |
| IIIC | 线性 L14 | 3 | 3 / 4 / 5 / 6 / 7 | 3 / 3 / 3 / 2 / 3 | 0.4973 / 0.4833 / 0.4933 / 0.5030 / 0.5008 | 145 cross-20261230/models/couplet-recipe-iiic-e3-off | 仅清点 |
| TUEV | 线性分块 | 3 | 0 / 1 / 2 | 2 / 1 / 1 | 0.4717 / 0.4532 / 0.4441 | 145 couplet-wave-20261229/recipe/couplet-recipe-tuev-e3-off | 是 |
| TUEV | 线性分块 | 20 | 0 / 1 / 2 | 2 / 9 / 2 | 0.5124 / 0.4742 / 0.4785 | 145 couplet-wave-20261229/runs/couplet-wave-tuev-off | 是 |
| TUEV | 五带不拆 | 20 | 0 / 1 / 2 | 8 / 2 / 2 | 0.6062 / 0.6367 / 0.6334 | 145 c1-score-20261231/models/couplet-split-tuev-unsplit | 是 |
| TUEV | 旋转 | 20 | 0 / 1 / 2 | 8 / 2 / 6 | 0.6260 / 0.5971 / 0.6387 | amd …/runs/tuev-range_twoaxis_measured_20260917 | 是 |
| TUEV | 不旋转 | 20 | 0 / 2 | 13 / 2 | 0.6024 / 0.6218 | amd …/runs/tuev-range_twoaxis_identity_20260917 | 是 |
| TUEV | 不旋转，另批 | 20 | 2 | 2 | 0.6009 | torch CFM4EEG-inject-20261205/runs/tuev-twoaxis_inject_identity_torch_20261205 | 仅清点 |
| TUEV | 线性分块 | 5 | 0 / 1 / 2 | 2 / 1 / 2 | 0.5075 / 0.4439 / 0.4800 | 145 couplet-wave-20261229/recipe/couplet-recipe-tuev-e5-off | 仅清点 |
| TUEV | 线性分块 | 10 | 0 / 1 / 2 | 2 / 1 / 1 | 0.5218 / 0.4523 / 0.4524 | 145 couplet-wave-20261229/recipe/couplet-recipe-tuev-e10-off | 仅清点 |
| TUEV | 线性 L14 | 3 | 3 / 4 / 5 / 6 / 7 | 3 / 2 / 1 / 3 / 1 | 0.5312 / 0.5157 / 0.4861 / 0.5215 / 0.4896 | 145 cross-20261230/models/couplet-recipe-tuev-e3-off | 仅清点 |

145 从已有重建根目录起算，torch 从 scratch 项目根起算。amd 是本机 amd-recovery-20261229/source/snapshot/GMT-2026.11.01/CFM4EEG-twoaxis-20260917。每处再接 seed 目录和 best.pt。每份的指纹、来源和已有台账号另存本地。台账另有 TUEV 单种子重建旋转 ad7761798165111082e2（κ 0.5865），checkpoints.csv 指向 HF 归档 8da3e24c…，未取回，不替换原成组种子。另批不转 063df42c92e5acc1a444 与已有种子 2 重复，不能当作缺失的种子 1。

按保存的配置比较两个训练库。线性 3 与 20 的网络设置相同，训练总轮数和相应余弦退火跨度不同，统一取验证最高轮。线性 20 与五带 20 的编码器和分类头逐项名称、尺寸一致，增强、学习率、批量、衰减、标签平滑、梯度裁剪、深度、宽度、分块长度和 dropout 一致。线性每导联每块一个向量，新版为五带波形、包络及频带位置编码。分词器改动包括这一整组改变，随机初始化消耗和训练量也会不同。旧旋转与不转额外有年代和算力平台差异。旧配置 max_hours 没触发，均已跑满。只有 TUEV 找到 0–2 齐全的旧旋转。
