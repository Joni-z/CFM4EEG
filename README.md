# CFM4EEG: CFM operator line

**Morphology over nesting.** Waveform shape can produce phase–amplitude coupling (PAC). On [TUEV and IIIC](experiments/audits/v6-atlas.md), periodic discharges show stronger δ→β PAC than their respective reference classes. These measurements motivate testing which waveform distinctions a model can use. They do not identify the physiological origin of the coupling.

**Couplet** rotates tokens using local cross-frequency phase relationships. The model uses a two-axis encoder over time and electrode–band combinations. Code and earlier records call it CfFT. [Matched TUEV comparisons](experiments/audits/v6-bridge.md) show better linear PAC readout from rotated tokens. The relationship between coupling persistence and classification gains remains uncertain. On [IIIC validation](experiments/audits/iiic-shape/analysis-report.md), the rotated tokens improved linear discrimination of periodic discharges from rhythmic delta activity. The final logit margins favored the separately trained identity model. See [how the findings informed the design tests](docs/1-motivation.md#design-evidence).

## Current work

*Updated 2027-01-02.* **How much of cross-frequency coupling in scalp EEG belongs to the coupling itself? We measure it on 21 cohorts, then build a tokenizer from the answers and test it in a plain Transformer.**

1. **Which relations matter.** The [cross-frequency atlas](experiments/audits/cfc-atlas-20261221/analysis-report.md) compares four relations on 21 cohorts. PAC and amplitude–amplitude coupling (AAC) carry task information beyond single-band features, most of all for periodic discharges. On lateralized discharges in TUEV, [waveform shape explains about 30%](docs/3-experiments.md#l24) of the gain and the rest stays positive. On IIIC the gain held in validation patients but not in training patients.
2. **Pretrained encoders leave a gap, and coupling fills a small part of it.** Adding coupling to frozen CBraMod and LaBraM [improves the readout](docs/3-experiments.md#l3) in all eight tests. Single-band statistics [gain as much](docs/3-experiments.md#l16); on top of them coupling adds 0.02 to 0.04 κ on TUEV and IIIC.
3. **How to measure them.** Coupling has to be measured on the whole window, keep its strength, and combine PAC with AAC. At 0.25 s, shuffled coupling [works as well as real coupling](experiments/audits/coupling-method-20261222/screens.md).
4. **Why the encoder changes.** Our five-band model with a two-axis encoder is strong (TUEV test κ 0.713 over three runs, 0.685 for our REVE reproduction), but real, wrong and no coupling [score the same in it](docs/3-experiments.md#l13). We now use a plain Transformer without separate axes and put the coupling in the tokenizer.

The first [coupling-token trainings](docs/3-experiments.md#l23) are done. The tokenizer helps a plain Transformer within and across TUEV and IIIC, but most of the gain comes from the fluctuation of single bands. Once that is in the token, real and shuffled coupling cannot be told apart. [Rotation in the plain Transformer](docs/3-experiments.md#l25) did not pass either: in all four settings real rotation scores no better than scrambled rotation, and PAC readout differs by at most 0.005 R². [MOSAIC-style coupling tokens](docs/3-experiments.md#l26) trained on TUEV beat shuffled coupling by 0.098 κ, but tokens built from band amplitudes alone score as well, and 0.187 higher on IIIC. Our earlier five-band model [does not need cross-band timing](docs/3-experiments.md#l27) on IIIC: trained with the bands shifted against each other, it loses only 0.005 κ.

No training is running. The final method has not been chosen, and the rotation model remains the one in the paper draft.

[Progress and next steps](docs/5-progress.md) · [研究主线](docs/1-motivation.md#story) · [决策 D-100](docs/4-decisions.md#d100)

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
