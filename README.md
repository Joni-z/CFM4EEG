# CFM4EEG: CFM operator line

**Morphology over nesting.** Waveform shape can produce phase–amplitude coupling (PAC). On [TUEV and IIIC](experiments/audits/v6-atlas.md), periodic discharges show stronger δ→β PAC than their respective reference classes. These measurements motivate testing which waveform distinctions a model can use. They do not identify the physiological origin of the coupling.

**Couplet** rotates tokens using local cross-frequency phase relationships. The model uses a two-axis encoder over time and electrode–band combinations. Code and earlier records call it CfFT. [Matched TUEV comparisons](experiments/audits/v6-bridge.md) show better linear PAC readout from rotated tokens. The relationship between coupling persistence and classification gains remains uncertain. On [IIIC validation](experiments/audits/iiic-shape/analysis-report.md), the rotated tokens improved linear discrimination of periodic discharges from rhythmic delta activity. The final logit margins favored the separately trained identity model. See [how the findings informed the design tests](docs/1-motivation.md#design-evidence).

## Current work

*Updated 2026-12-31.* **Cutting EEG into frequency bands lets a small two-axis encoder learn cross-frequency timing by itself.** We measured which cross-frequency relations matter, tested whether current models expose them, and are now testing how a model should use them.

1. **Which relations matter.** The [cross-frequency atlas](experiments/audits/cfc-atlas-20261221/analysis-report.md) compares four relations on 21 cohorts. PAC and amplitude–amplitude coupling (AAC) carry task information beyond single-band features, most of all for periodic discharges.
2. **Pretrained encoders do not expose them.** Adding coupling to frozen CBraMod and LaBraM features [improves the readout](docs/3-experiments.md#l3) in all eight tests across four datasets.
3. **The present base.** [Five-band tokens](docs/2-method-data.md#a66-五频带分词器当前底子2026-12-30) of 0.25 s with a two-axis encoder, 1.28M parameters, no pretraining. On the TUEV test set the mean κ of three runs is 0.713, against 0.685 for our REVE reproduction. Trained on IIIC and scored on TUEV, it reaches 0.794 on three shared classes, [0.155 above linear patches](experiments/audits/couplet-transfer-20261231/report.md).
4. **It relies on cross-band timing.** Shifting the bands against each other in time [costs 0.08 to 0.18 κ](experiments/audits/couplet-alignment-20261231/report.md) in all four settings, almost entirely in periodic discharges. Adding measured coupling on top [does not help further](docs/3-experiments.md#l18).

Running now: training from scratch with misaligned bands, to test whether this timing is useful and not only used. The test sets of IIIC, ISRUC and TUSZ are still closed for the present base. The rotation model remains the one in the paper draft.

[Progress and next steps](docs/5-progress.md) · [研究主线](docs/1-motivation.md#story) · [决策 D-098](docs/4-decisions.md#d098)

## Five core documents

| Document | Contents |
|---|---|
| [1 Motivation and goals](docs/1-motivation.md) | Why we do this, the morphology-over-nesting argument, the mechanism × source grid, the design principles, what is out of scope |
| [2 Method and data](docs/2-method-data.md) | The Couplet tokenizer, encoder and training recipe, datasets, preprocessing and baseline comparisons. The two morphology operators were evaluated separately and remain outside the model |
| [3 Experiments](docs/3-experiments.md) | Configuration, results, conclusions and links to raw records for every experiment |
| [4 Decisions](docs/4-decisions.md) | The path taken, the reason for each decision, abandoned ideas and the conditions for reopening them |
| [5 Progress](docs/5-progress.md) | Where we are, what is running, next steps, open decisions |

## Raw records

- Experiment ledger: [browse by dataset](experiments/README.md) · [runs.csv](experiments/runs.csv) · [workbook](experiments/Experiment-Records.xlsx). The pages are generated from `runs.csv` by scripts; do not edit them by hand.
- Reports and preregistrations of individual experiments: [experiments/audits/](experiments/audits/README.md). They are not changed once written.
- Paper: [ICML 2027 draft](papers/icml2027/README.md); talks: [presentations](presentations/README.md).
- Other reference pages and archived pages: [docs/README.md](docs/README.md).

## Running the code

```bash
python -m pytest -q
python -m tests.check_preprocessing
```

Training entry points and configurations are described in [2 Method and data](docs/2-method-data.md); the runbook for reproducing baselines is [docs/UPSTREAM.md](docs/UPSTREAM.md). Set `PACLOCK_PROC` to the parent directory of `processed/` and `CFM_REBUILD_ROOT` to the run output directory. The Python package is still named `paclock_bench` to stay compatible with existing imports and checkpoints. Raw EEG, weights and environments are not tracked in Git; they live under the local `.local/` or on the cluster.

The waveform + envelope line with the three-axis encoder is a separate repository, [Joni-z/Demodulation](https://github.com/Joni-z/Demodulation); the shared history before the split is at [`1f1cc1d`](https://github.com/Joni-z/CFM4EEG/tree/1f1cc1d).
