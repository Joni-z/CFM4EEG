# Which repository publishes which record

On 2026-12-02 Joni-z/CFM4EEG (`1f1cc1d`) was divided into `cfm-operator` (two-axis encoder, PAC/CFC operators; stays in Joni-z/CFM4EEG) and `demodulation` (three-axis encoder, waveform and envelope; Joni-z/Demodulation). The two coordinators computed the lists independently and they agreed.

| File | Assigns |
|---|---|
| `ownership-runs.csv` | 2,691 runs: 379 operator, 928 demodulation, 1,384 shared baselines |
| `ownership-files.csv` | 494 tracked files: 145 operator, 38 demodulation, 311 shared |
| `ownership-models`, `-studies`, `-conflicts`, `-checkpoints`, `-source-records` | The other ledger tables |
| `OWNER` | This repository's side |
| `make_ownership.py` | The rules, as run once on the Mac mini at `1f1cc1d` |

- 920 runs record `freq_mixer: attention` without `space_over_bands`. They count as three-axis because the code default is `False`; this is inferred, and `encoder_axes` in `runs.csv` is unchanged.
- The 28 grid-encoder runs (`cf2_v0*`) are neither two-axis nor three-axis. They are listed separately.
- 742 checkpoint locations match no run and stay in both repositories.
- On 2026-12-29 ten interrupted AMD runs (four two-axis, six host-encoder) were added to `ownership-runs.csv` as operator, by the same rules; see `../audits/amd-recovery-20261229.md`. The counts above are those of the split.
- `build_ledger.py` stops on runs and studies that have no owner. Put new results under `.local/workspace/maintenance/op-*` (here) or `dm-*` (demodulation), or add a line to the lists.

The 184 Couplet training receipts from 2026-12-29 through 2026-12-31 are recorded in `ownership-runs.csv` as operator. Their two-axis settings and evaluation scope are described in the [receipt notes](../receipts/README.md).
