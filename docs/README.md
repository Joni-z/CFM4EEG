# docs

## 核心文档（日常只看这五个）

1. [背景与目标](1-motivation.md)
2. [方法与数据](2-method-data.md)
3. [实验](3-experiments.md)
4. [决策](4-decisions.md)
5. [进度](5-progress.md)

## 其他页面

下面的页面不再是入口。它们被代码注释、脚本或历史记录引用，所以保留原路径；每页开头写明了内容已并入哪个核心文档。

| 页面 | 状态 | 现在去哪看 |
|---|---|---|
| [UPSTREAM.md](UPSTREAM.md) | 参考，仍维护 | 基线复现的操作手册；比较方式见 [2 方法与数据](2-method-data.md) B4 |
| [AUDIT.md](AUDIT.md) | 参考，仍维护 | 数据验收、配置审查和 checkpoint 检查流程 |
| [CHBMIT_SCORE_AUDIT.md](CHBMIT_SCORE_AUDIT.md) | 记录 | CHB-MIT 两套测试集的审计；结论见 [3 实验](3-experiments.md) 1.3 |
| [DATA.md](DATA.md) | 归档 | [2 方法与数据](2-method-data.md) B |
| [MODEL.md](MODEL.md) | 归档 | [2 方法与数据](2-method-data.md) A |
| [CFC_OPERATOR.md](CFC_OPERATOR.md) | 归档 | [2 方法与数据](2-method-data.md) A6.5、A8；历史见 [4 决策](4-decisions.md) |
| [PAC_PROBE.md](PAC_PROBE.md) | 归档（10–11 月实验流水账） | [3 实验](3-experiments.md)、[4 决策](4-decisions.md) |
| [EXPERIMENTS.md](EXPERIMENTS.md) | 归档 | [3 实验](3-experiments.md)、[台账](../experiments/README.md) |
| [PROJECT_LAYOUT.md](PROJECT_LAYOUT.md) | 归档 | [README](../README.md)、[4 决策](4-decisions.md) |

## 维护规则

- 新结果：原始报告写进 `experiments/audits/`，在 [3 实验](3-experiments.md) 加卡片，在 [5 进度](5-progress.md) 更新结论。
- 新决定或放弃的思路：写进 [4 决策](4-decisions.md)，写明理由、证据和重开条件。
- 方法、配置或数据处理变了：更新 [2 方法与数据](2-method-data.md)。
- 不再新建顶层说明文档。
