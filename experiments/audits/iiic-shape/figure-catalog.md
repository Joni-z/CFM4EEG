# Figure guide · IIIC validation

[Analysis](analysis-report.md) · [Numerical appendix](stats-appendix.md) · [Aggregate input](report.json)

| File | Quantity and units | How to read it |
|---|---|---|
| [Stage contrasts](figures/stage-contrasts.png) | Paired difference in AUROC | Each column uses the same horizontal scale. The vertical line marks zero. Rows compare changes in input features, frozen-token probes and the trained logit margin. The waveform and spatial columns weight two pairs equally. The primary estimate is the last row of the waveform mean. |
| [Six-class decisions](figures/confusions.png) | Number and percentage of validation windows in each true class | Rows are actual labels. Columns are predictions. Both panels have a 0–100% scale. Compare off-diagonal cells within a row. The two models used the same 15,778 windows. |

The plots use the primary 368-window block scheme and the original probe fits. Recreate them from the repository root with Python, NumPy and Matplotlib. The two PNGs are written to the directory in the final argument.

```bash
python3 scripts/experiments/iiic_shape_figures.py experiments/audits/iiic-shape/report.json .local/workspace/maintenance/iiic-preview
```
