# TUEV：PAC 注入方式对照（Torch A100，seed 2）

四个运行同在 Torch A100、同一配方（20 epoch，AdamW 1e-4，batch 32，cosine，验证集 κ 选模型），数据为 shared16（测试 29,421 窗口）。配置之间只差注入方式。

| 注入方式 | κ | balanced acc | weighted F1 | 记录 |
|---|---:|---:|---:|---|
| 不旋转（无 PAC） | 0.6607 | 0.5638 | 0.8216 | `063df42c92e5acc1a444` |
| AAC 旋转 | 0.6420 | 0.5736 | 0.8145 | `a4b42d8360b7d150f3ce` |
| PAC 旋转（主模型的做法） | 0.6735 | 0.6374 | 0.8283 | `45f54552dcdcf8d5522b` |
| PAC 系数线性加到 token | **0.7040** | **0.6615** | **0.8438** | `d7b923178841e657ad2b` |

“线性加到 token”保持 token 不旋转（`pac_token_mode: identity`），把旋转所用的同一组归一化复系数（每个 token 32 维）经零初始化、无偏置的线性映射（4,096 个权重）加到内容向量上。代码 `relation_injection: add`（提交 `82bfb5c`），配置 [tuev-inject-add.yaml](../../configs/model/tuev-inject-add.yaml)。W = 0 时与不旋转模型逐位一致。

第一次提交的版本直接把未归一化的 Z（量级约 1e-3）送入 W，未开始训练即取消（任务 25725436）。不旋转和加法两臂的源码 SHA-256 分别为 `b8bc69ec…` 和 `239872e1…`，差别只在加法分支内。

单次训练。同一配置在 TUEV 上不同 seed 曾相差 0.04–0.08 κ（见 [two-axis.md](../two-axis.md#旋转与不旋转)）。原始结果、日志和 Slurm 脚本在 `.local/workspace/maintenance/op-inject-20261205/`。
