# CFM4EEG: CFM operator line

EEG 不同频段之间的相位对齐（phase–amplitude coupling，PAC）是以功率为主的 EEG tokenizer 表示不了的结构，而且来源混杂：病理、正常脑活动、非脑干扰。本线用 CfFT 把它显式写进 token，并拆清楚它的来源和用处。所有模型都接两轴编码器（时间 / 电极×频带）。

## 五个核心文档

| 文档 | 内容 |
|---|---|
| [1 背景与目标](docs/1-motivation.md) | 为什么做、要回答什么、九宫格框架、不做什么 |
| [2 方法与数据](docs/2-method-data.md) | CfFT 算法与全部配置开关、编码器与训练配方、数据集、预处理、基线比较方式 |
| [3 实验](docs/3-experiments.md) | 每个实验的配置、结果、结论和原始记录链接 |
| [4 决策](docs/4-decisions.md) | 走过的路、每个决定的理由、放弃的思路和重开条件 |
| [5 进度](docs/5-progress.md) | 现在做到哪、在跑什么、下一步、等决定的事 |

## 原始记录

- 实验台账：[按数据集浏览](experiments/README.md) · [runs.csv](experiments/runs.csv) · [工作簿](experiments/Experiment-Records.xlsx)。页面由脚本从 `runs.csv` 生成，不手改。
- 单个实验的报告和预注册：[experiments/audits/](experiments/audits/README.md)。写完不改。
- 论文：[ICML 2027 稿](papers/icml2027/README.md)；汇报：[presentations](presentations/README.md)。
- 其他参考页和已归档页面：[docs/README.md](docs/README.md)。

## 运行代码

```bash
python -m pytest -q
python -m tests.check_preprocessing
```

训练入口和配置见 [2 方法与数据](docs/2-method-data.md)；基线复现的操作手册是 [docs/UPSTREAM.md](docs/UPSTREAM.md)。设置 `PACLOCK_PROC` 为 `processed/` 的上级目录，`CFM_REBUILD_ROOT` 为运行输出目录。Python 包仍叫 `paclock_bench`，以兼容已有的导入和 checkpoint。原始 EEG、权重和环境不进 Git，放在本机 `.local/` 或集群上。

三轴编码器的 waveform + envelope 线是独立仓库 [Joni-z/Demodulation](https://github.com/Joni-z/Demodulation)；拆分前的共同历史在 [`1f1cc1d`](https://github.com/Joni-z/CFM4EEG/tree/1f1cc1d)。
