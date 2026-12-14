# CFM4EEG: CFM operator line

**Morphology over nesting.** Neuroscience treats phase–amplitude coupling produced by non-sinusoidal waveforms as spurious; in clinical scalp EEG this morphology-driven coupling is the diagnostic signal: cross-band phase alignment at sharp, often periodically repeated discharges, which tokenizers that keep only per-band power destroy. This line measures what cross-frequency coupling in clinical EEG is (mechanism × source), shows when it matters for downstream tasks, and derives a tokenizer from that, **Couplet**, which writes the coupling phase into the tokens. Couplet is the model called CfFT in the code, configurations and earlier records; all models use a two-axis encoder (time / electrode × band).

## Five core documents

| Document | Contents |
|---|---|
| [1 Motivation and goals](docs/1-motivation.md) | Why we do this, the morphology-over-nesting argument, the mechanism × source grid, the design principles, what is out of scope |
| [2 Method and data](docs/2-method-data.md) | The Couplet algorithm (CfFT in the code) and every configuration switch, the two planned morphology operators, encoder and training recipe, datasets, preprocessing, how baselines are compared |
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
