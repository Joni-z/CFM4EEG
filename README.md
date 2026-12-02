# CFM4EEG: CFM operator line

This repository studies cross-frequency coupling in EEG tokens: can we measure phase–amplitude coupling (PAC), make it readable from EEG tokens, and determine whether a classifier uses it? **Every model of this line uses the two-axis encoder** (time / electrode × band).

| Part | Where |
|---|---|
| Original CfFT and model variants | [Model guide](docs/MODEL.md) |
| Standalone CFC operator | [Operator guide](docs/CFC_OPERATOR.md) |
| Measurement, readout, Erase, Closure, AAC control | [Experiments by question](experiments/audits/README.md) |
| This line's runs: main model, ablations, earlier variants | [Two-axis index](experiments/two-axis.md) |
| Manuscript, editable figures, talk | [ICML 2027 draft](papers/icml2027/README.md) · [earlier CVPR draft](papers/pac/README.md) · [presentation](presentations/pac.pptx) |

The waveform-and-envelope line, which uses the three-axis encoder, is a separate repository, [Joni-z/Demodulation](https://github.com/Joni-z/Demodulation). The two lines shared this repository until [`1f1cc1d`](https://github.com/Joni-z/CFM4EEG/tree/1f1cc1d) (2026-12-02); both keep the full history. [How the records were divided](experiments/ownership/README.md).

## Find an experiment

- [Browse results by dataset](experiments/README.md) or [download the workbook](experiments/Experiment-Records.xlsx).
- [Browse experiments by research question](experiments/audits/README.md), [inspect model versions](experiments/models.csv), or [look up checkpoint records](experiments/checkpoints.csv).
- [Compare data protocols](docs/DATA.md), including the [two CHB-MIT test grids](docs/CHBMIT_SCORE_AUDIT.md).
- [Find earlier implementations and manuscripts](docs/PROJECT_LAYOUT.md) and [the editable talk](presentations/README.md).

## Run the code

The [model guide](docs/MODEL.md#training) describes the CfFT trainer. The [baseline guide](docs/UPSTREAM.md#execution) lists each author's entrypoint, the [reference repositories](upstream/README.md) and the required [environments](environments/README.md). Set `PACLOCK_PROC` to the parent of `processed/` and `CFM_REBUILD_ROOT` to the run-output directory. The [audit guide](docs/AUDIT.md) explains data acceptance, configuration review and checkpoint checks.

```bash
python -m pytest -q
python -m tests.check_preprocessing
```

Use `main` for code, configurations, documentation, experiment records, manuscripts and talks. The Python package retains the name `paclock_bench` for existing imports and checkpoints. Raw EEG, weights and machine-specific environments are stored separately; see the [artifact guide](docs/PROJECT_LAYOUT.md).
