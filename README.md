# CFM4EEG: CFM operator line

Phase alignment between EEG frequency bands (phase–amplitude coupling, PAC) is structure that power-based EEG tokenizers cannot represent, and its sources are mixed: pathological activity, normal brain activity and non-brain interference. This line uses CfFT to write PAC explicitly into tokens and to separate where it comes from and what it is used for. All models use a two-axis encoder (time / electrode × band).

## Five core documents

| Document | Contents |
|---|---|
| [1 Motivation and goals](docs/1-motivation.md) | Why we do this, the questions to answer, the mechanism × source grid, what is out of scope |
| [2 Method and data](docs/2-method-data.md) | The CfFT algorithm and every configuration switch, encoder and training recipe, datasets, preprocessing, how baselines are compared |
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
