# Figure guide · IIIC validation

[Analysis](analysis-report.md) · [Numerical appendix](stats-appendix.md) · [Aggregate input](report.json)

| File | Quantity and units | How to read it |
|---|---|---|
| [Stage contrasts](figures/stage-contrasts.png) | Paired difference in AUROC | Each column uses the same horizontal scale. The vertical line marks zero. Rows compare changes in input features, frozen-token probes and the trained logit margin. The waveform and spatial columns weight two pairs equally. The primary estimate is the last row of the waveform mean. |
| [Six-class decisions](figures/confusions.png) | Number and percentage of validation windows in each true class | Rows are actual labels. Columns are predictions. Both panels have a 0–100% scale. Compare off-diagonal cells within a row. The two models used the same 15,778 windows. |

The [paired decision plot](figures/paired-decisions.png) unpacks the two matrices with [post hoc counts](switches.json). Only one model is correct in each plotted window. The left panel shows cases classified correctly only by identity. The right panel shows cases classified correctly only by the rotated model. Colors encode the other model’s error, and central numbers give the difference in correct counts. Both axes count windows.

The first plot uses the primary 368-window block intervals and the original probe fits. Both decision plots use unweighted validation counts. To reproduce the PNGs from the repository root, use Python, NumPy and Matplotlib.

```bash
python3 scripts/experiments/iiic_shape_figures.py experiments/audits/iiic-shape/report.json .local/workspace/maintenance/iiic-preview --switches experiments/audits/iiic-shape/switches.json
```
