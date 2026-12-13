# TUEV mechanism grid (2026-12-14)

Indicators, thresholds, the row rule, statistics and reading rules were fixed in [the plan](mechanism-grid-plan-20261214.md), pushed (`cc03c1d`) before any test-set statistic. All values are on the 29,421 TUEV test windows × 16 channels with 95% block-bootstrap intervals (blocks of 368 windows, 2,000 resamples). A unit is a (window, channel, band pair); it is coupled when its Tort MI is at least the train-split 90th percentile. Rows: **N** nested rhythms, **W** non-sinusoidal waveform, **T** sharp transient.

## Result

δ→β is the only pair in which the three rows separated on synthetic signals, so it is the headline. Share of each source's coupled δ→β units per row, and share of all δ→β Tort MI on the test set per cell (%):

| Row | Occupancy: pathological | normal | non-brain | PAC share: pathological | normal | non-brain |
|---|---|---|---|---|---|---|
| N nested | 0.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| W waveform | 6.5 | 0.0 | 0.0 | 2.2 | 0.0 | 0.0 |
| T transient | 9.9 | 79.6 | 32.6 | 3.8 | 9.9 | 0.3 |
| unassigned | 83.5 | 20.4 | 67.4 | 27.9 | 1.5 | 0.7 |

- **Nested coupling is essentially absent in δ→β.** 0.1% of coupled units fall in N, and only 0.3% have low broadband alignment at all (post hoc table below). On synthetic signals N was recovered with recall 0.90, so this is not a detection failure of the row.
- **Most coupled units fit none of the three synthetic rows.** 69.5% overall and 83.5% of pathological units are unassigned; they hold 30.1% of all δ→β MI, more than N, W and T together (16.3%). The rule was not changed after seeing this. Post hoc, these units are sustained or intermediate in time, broadband-aligned, and not carrier-locked from cycle to cycle: repeated broadband events whose waveform is not the same in every slow cycle. The synthetic set had no such class (its W repeats one waveform exactly, its T has one or two events), so the W against T split is unresolved for most TUEV coupling. What the data do say is that it is the broadband-aligned kind, not the nested kind.
- **Where the rows apply:** background coupling is transient (79.6% of its coupled units, 9.9% of all MI: isolated events in windows with a median of two δ cycles). W appears only in pathological windows (6.5% of their coupled units, 2.2% of all MI, almost all GPED). No row dominates the pathological source by the plan's rule; T dominates normal and non-brain.
- **53.6% of δ→β MI lies below the gate**, in units no row is assigned to.
- **Label information is not concentrated in a row.** PAC separates pathological from background at AUC 0.904 on all windows, 0.763 inside T windows, 0.852 inside unassigned windows and 0.857 among windows with no coupled channel. N and W hold too few windows to report (W: 91 pathological windows, no background window). For non-brain against background no row is above chance.
- **Tokens (optional analysis).** Within T windows the tokenizer reads PAC at R² 0.110 / 0.141 with rotation against 0.017 / 0.018 without (seeds 0 / 2; both differences exclude zero); within unassigned windows 0.053 / 0.042 against 0.000. Within W windows (91) the difference is not distinguishable from zero.
- **θ→γ and α→γ:** harmonicity failed on synthetic signals for these pairs, so their N row is "sustained, not locked (N or undetected W)" and coupled noise also lands there. It holds 5.4% and 12.6% of coupled units, mostly in background and non-brain windows; no nested reading is drawn. T and unassigned again hold most coupled units.
- **Same-class swap (post hoc):** each window was given the coupling tensor of another test window of its own class. κ falls from 0.685 / 0.713 (real) to 0.245 / 0.253, only +0.07 above the random swap (0.173 / 0.182; interval excludes zero in both seeds) and far below the identity checkpoint (0.616 / 0.699). The model therefore depends on the window's own coupling; class-typical coupling restores little, so the real − shuffled drop of the source-attribution audit is not explained by class-level PAC statistics. Pathological recall is 0.04 / 0.05 with same-class coupling against 0.50 / 0.55 real; predictions collapse to BCKG (recall 0.97 / 0.99). Same-class coupling helps beyond random in both seeds for GPED and EYEM (recall and AUC) and for PLED (recall only); not for SPSW or ARTF (BCKG: AUC only). A mismatched coupling tensor is an input the model never saw in training, so this measures dependence on window-matched coupling, not how much label information PAC holds. Tables below.

Figure: `presentations/20261211-group-meeting/figures/15_mechanism_grid.png`.

## Synthetic validation

5 s at 200 Hz on 1/f noise, SNR 0–20 dB, 600 signals per class; thresholds set on the calibration split (seed 1), then frozen. Evaluation split (seed 2), coupled units:

| Pair | True class | N | W | T | unassigned | Recall | Precision of the row |
|---|---|---:|---:|---:|---:|---:|---:|
| δ→β | N | 133 | 1 | 0 | 14 | 0.90 | 0.94 |
| δ→β | W | 5 | 44 | 1 | 20 | 0.63 | 0.98 |
| δ→β | T | 0 | 0 | 111 | 5 | 0.96 | 0.99 |
| δ→β | noise | 4 | 0 | 0 | 1 | | |
| θ→γ | N | 204 | 2 | 0 | 8 | 0.95 | 0.65 |
| θ→γ | W | 97 | 35 | 0 | 52 | 0.19 | 0.95 |
| θ→γ | T | 4 | 0 | 34 | 18 | 0.61 | 1.00 |
| θ→γ | noise | 8 | 0 | 0 | 4 | | |
| α→γ | N | 83 | 1 | 0 | 2 | 0.97 | 0.55 |
| α→γ | W | 61 | 74 | 0 | 55 | 0.39 | 0.99 |
| α→γ | T | 3 | 0 | 19 | 19 | 0.46 | 1.00 |
| α→γ | noise | 3 | 0 | 0 | 0 | | |

- δ→β: all three rows validated (accuracy among assigned units 0.96 on both splits). W recall is 0.63; the misses go to unassigned, not to another row.
- θ→γ and α→γ: the harmonicity indicator fails. Most coupled W units are not detected as locked and fall into N (N precision 0.65 and 0.55). W and T assignments stay precise (≥ 0.95).
- A first harmonicity indicator, a time-locked index anchored on the slow phase, did not separate W from N in any pair and was replaced before the plan was frozen by carrier-envelope phase locking.
- Coupled noise is assigned to N in every pair, so N is an upper bound on nested coupling.
- The α→γ pair cannot represent a full nested coupling: the γ band is 15 Hz wide.

## Grid on the test set

The recomputed Tort MI equals the stored X001–X003 (maximum absolute gap 0.0).

### Occupancy, δ→β (% of coupled units)

| Class / source | Coupled units | Coupled, % of units | N | W | T | Unassigned | Largest row | Dominates |
|---|---:|---|---|---|---|---|---|---|
| SPSW | 165 | 1.8 [0.0, 4.7] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 48.5 [0.0, 100.0] | 51.5 [0.0, 100.0] | T | no |
| GPED | 35,496 | 47.4 [36.1, 57.1] | 0.2 [0.0, 0.5] | 7.1 [3.6, 11.4] | 10.1 [5.7, 14.2] | 82.6 [79.7, 85.8] | T | no |
| PLED | 3,828 | 12.0 [9.2, 14.6] | 0.0 [0.0, 0.0] | 1.1 [0.2, 2.1] | 5.9 [2.6, 9.6] | 92.9 [89.7, 95.9] | T | yes |
| BCKG | 11,222 | 3.6 [1.9, 5.6] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 79.6 [68.1, 87.8] | 20.4 [12.2, 31.9] | T | yes |
| EYEM | 22 | 0.4 [0.2, 0.7] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 50.0 [22.2, 76.5] | 50.0 [23.5, 77.8] | T | yes |
| ARTF | 1,469 | 4.2 [1.1, 9.4] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 32.3 [16.3, 73.2] | 67.7 [26.8, 83.7] | T | yes |
| pathological | 39,489 | 34.1 [24.2, 43.3] | 0.2 [0.0, 0.5] | 6.5 [3.3, 10.3] | 9.9 [5.8, 13.4] | 83.5 [81.0, 86.6] | T | no |
| normal | 11,222 | 3.6 [1.9, 5.6] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 79.6 [68.1, 87.8] | 20.4 [12.2, 31.9] | T | yes |
| non-brain | 1,491 | 3.7 [1.0, 8.2] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 32.6 [16.6, 72.3] | 67.4 [27.7, 83.4] | T | yes |
| all | 52,202 | 11.1 [7.1, 15.4] | 0.1 [0.0, 0.3] | 4.9 [2.4, 7.9] | 25.5 [17.6, 35.6] | 69.5 [60.4, 76.4] | T | yes |

### Occupancy, θ→γ (% of coupled units)

| Class / source | Coupled units | Coupled, % of units | N | W | T | Unassigned | Largest row | Dominates |
|---|---:|---|---|---|---|---|---|---|
| SPSW | 1,251 | 13.8 [6.5, 19.8] | 5.4 [0.6, 9.7] | 0.0 [0.0, 0.0] | 16.6 [1.1, 48.4] | 78.0 [46.2, 93.4] | T | no |
| GPED | 38,642 | 51.6 [37.0, 62.2] | 0.4 [0.2, 1.0] | 0.3 [0.1, 0.5] | 22.2 [10.9, 33.4] | 77.0 [65.9, 88.1] | T | yes |
| PLED | 2,862 | 9.0 [7.0, 11.4] | 6.8 [4.4, 9.7] | 0.3 [0.0, 1.2] | 10.6 [6.5, 15.1] | 82.3 [77.0, 87.6] | T | no |
| BCKG | 17,082 | 5.4 [4.3, 6.7] | 14.5 [10.1, 19.3] | 0.4 [0.1, 0.9] | 39.8 [26.5, 51.6] | 45.3 [36.3, 55.4] | T | yes |
| EYEM | 222 | 4.2 [3.0, 5.8] | 5.9 [1.2, 10.9] | 0.9 [0.0, 3.3] | 2.7 [0.0, 5.8] | 90.5 [84.9, 96.4] | N | no |
| ARTF | 2,074 | 5.9 [4.1, 7.8] | 22.1 [10.2, 33.3] | 0.0 [0.0, 0.0] | 10.4 [4.6, 19.7] | 67.5 [57.6, 77.1] | N | no |
| pathological | 42,755 | 36.9 [25.3, 47.4] | 1.0 [0.5, 1.8] | 0.3 [0.1, 0.5] | 21.3 [11.1, 31.0] | 77.4 [67.8, 87.3] | T | yes |
| normal | 17,082 | 5.4 [4.3, 6.7] | 14.5 [10.1, 19.3] | 0.4 [0.1, 0.9] | 39.8 [26.5, 51.6] | 45.3 [36.3, 55.4] | T | yes |
| non-brain | 2,296 | 5.7 [4.1, 7.4] | 20.6 [9.8, 30.9] | 0.1 [0.0, 0.3] | 9.6 [4.3, 17.6] | 69.7 [61.4, 78.5] | N | no |
| all | 62,133 | 13.2 [9.1, 17.9] | 5.4 [3.5, 8.5] | 0.3 [0.2, 0.5] | 26.0 [17.8, 34.2] | 68.3 [59.3, 76.4] | T | yes |

### Occupancy, α→γ (% of coupled units)

| Class / source | Coupled units | Coupled, % of units | N | W | T | Unassigned | Largest row | Dominates |
|---|---:|---|---|---|---|---|---|---|
| SPSW | 1,021 | 11.3 [8.5, 14.2] | 4.1 [0.0, 16.0] | 0.0 [0.0, 0.0] | 4.8 [0.0, 17.4] | 91.1 [71.2, 100.0] | T | no |
| GPED | 24,807 | 33.2 [26.4, 38.6] | 1.7 [0.7, 3.7] | 0.5 [0.3, 0.7] | 23.4 [12.4, 32.0] | 74.4 [65.7, 84.7] | T | yes |
| PLED | 2,558 | 8.0 [6.8, 9.2] | 13.8 [10.5, 17.2] | 0.1 [0.0, 0.4] | 5.7 [3.8, 7.7] | 80.5 [77.0, 83.7] | N | yes |
| BCKG | 23,850 | 7.6 [6.4, 9.0] | 22.5 [17.6, 28.1] | 0.1 [0.0, 0.2] | 27.6 [16.0, 38.1] | 49.8 [42.5, 57.4] | T | no |
| EYEM | 406 | 7.7 [6.4, 9.1] | 23.4 [16.5, 30.9] | 0.0 [0.0, 0.0] | 1.5 [0.0, 3.8] | 75.1 [67.9, 81.9] | N | yes |
| ARTF | 2,516 | 7.1 [5.1, 9.3] | 26.2 [18.1, 34.3] | 1.2 [0.0, 2.6] | 5.3 [2.0, 10.1] | 67.3 [59.5, 75.4] | N | yes |
| pathological | 28,386 | 24.5 [18.6, 30.1] | 2.9 [1.6, 5.1] | 0.4 [0.2, 0.6] | 21.2 [11.5, 28.8] | 75.5 [68.2, 84.5] | T | yes |
| normal | 23,850 | 7.6 [6.4, 9.0] | 22.5 [17.6, 28.1] | 0.1 [0.0, 0.2] | 27.6 [16.0, 38.1] | 49.8 [42.5, 57.4] | T | no |
| non-brain | 2,922 | 7.2 [5.4, 9.1] | 25.8 [18.4, 32.8] | 1.0 [0.0, 2.3] | 4.8 [1.9, 8.8] | 68.4 [61.6, 75.8] | N | yes |
| all | 55,158 | 11.7 [9.3, 14.4] | 12.6 [9.1, 17.1] | 0.3 [0.2, 0.5] | 23.1 [15.8, 29.8] | 64.0 [57.7, 70.1] | T | yes |

### Occupancy, all pairs (% of coupled units)

| Class / source | Coupled units | Coupled, % of units | N | W | T | Unassigned | Largest row | Dominates |
|---|---:|---|---|---|---|---|---|---|
| SPSW | 2,437 | 9.0 [5.8, 11.9] | 4.5 [0.8, 11.2] | 0.0 [0.0, 0.0] | 13.8 [0.9, 41.4] | 81.7 [53.4, 95.7] | T | no |
| GPED | 98,945 | 44.1 [33.8, 51.9] | 0.7 [0.3, 1.3] | 2.8 [1.5, 4.1] | 18.2 [9.8, 25.4] | 78.4 [72.2, 85.4] | T | yes |
| PLED | 9,248 | 9.6 [8.1, 11.2] | 5.9 [4.8, 7.3] | 0.6 [0.2, 1.0] | 7.3 [4.6, 10.2] | 86.2 [83.3, 88.7] | T | no |
| BCKG | 52,154 | 5.5 [4.3, 7.0] | 15.0 [10.9, 20.4] | 0.2 [0.1, 0.4] | 42.8 [28.5, 54.1] | 42.0 [33.9, 51.7] | T | yes |
| EYEM | 650 | 4.1 [3.5, 4.9] | 16.6 [11.2, 21.8] | 0.3 [0.0, 1.1] | 3.5 [1.4, 6.1] | 79.5 [74.1, 84.7] | N | yes |
| ARTF | 6,059 | 5.7 [4.0, 8.2] | 18.5 [10.9, 28.8] | 0.5 [0.0, 1.3] | 13.6 [7.6, 22.0] | 67.5 [56.3, 76.3] | N | no |
| pathological | 110,630 | 31.8 [23.2, 40.0] | 1.2 [0.7, 2.1] | 2.5 [1.4, 3.8] | 17.2 [9.6, 23.5] | 79.1 [73.7, 85.4] | T | yes |
| normal | 52,154 | 5.5 [4.3, 7.0] | 15.0 [10.9, 20.4] | 0.2 [0.1, 0.4] | 42.8 [28.5, 54.1] | 42.0 [33.9, 51.7] | T | yes |
| non-brain | 6,709 | 5.5 [4.0, 7.6] | 18.3 [11.2, 27.4] | 0.5 [0.0, 1.3] | 12.6 [7.3, 19.7] | 68.6 [59.7, 76.6] | N | no |
| all | 169,493 | 12.0 [8.6, 15.8] | 6.1 [4.2, 9.1] | 1.7 [0.9, 2.6] | 24.9 [17.9, 32.1] | 67.3 [60.1, 73.6] | T | yes |

### PAC share, δ→β (% of the test-set sum of Tort MI)

| Class / source | N | W | T | Unassigned | Below the gate |
|---|---|---|---|---|---|
| SPSW | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.1] | 0.0 [0.0, 0.1] | 1.2 [0.4, 2.4] |
| GPED | 0.0 [0.0, 0.1] | 2.1 [1.0, 3.3] | 3.7 [1.5, 5.8] | 25.3 [15.3, 34.2] | 8.4 [5.6, 11.3] |
| PLED | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.1] | 0.2 [0.1, 0.3] | 2.6 [1.3, 4.2] | 4.3 [2.5, 6.3] |
| BCKG | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 9.9 [4.8, 15.7] | 1.5 [0.8, 2.5] | 35.1 [26.9, 45.8] |
| EYEM | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.7 [0.4, 1.0] |
| ARTF | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.3 [0.1, 0.6] | 0.7 [0.1, 1.8] | 3.9 [2.4, 6.1] |
| pathological | 0.0 [0.0, 0.1] | 2.2 [1.1, 3.3] | 3.8 [1.7, 5.9] | 27.9 [18.4, 36.2] | 13.8 [10.6, 17.4] |
| normal | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 9.9 [4.8, 15.7] | 1.5 [0.8, 2.5] | 35.1 [26.9, 45.8] |
| non-brain | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.3 [0.1, 0.6] | 0.7 [0.1, 1.8] | 4.6 [3.0, 6.9] |
| all | 0.0 [0.0, 0.1] | 2.2 [1.1, 3.3] | 14.1 [9.0, 19.6] | 30.1 [21.1, 38.4] | 53.6 [44.5, 64.9] |

### PAC share, θ→γ (% of the test-set sum of Tort MI)

| Class / source | N | W | T | Unassigned | Below the gate |
|---|---|---|---|---|---|
| SPSW | 0.0 [0.0, 0.1] | 0.0 [0.0, 0.0] | 0.2 [0.0, 0.4] | 0.5 [0.1, 1.2] | 1.1 [0.3, 2.4] |
| GPED | 0.1 [0.0, 0.2] | 0.1 [0.0, 0.2] | 7.7 [3.1, 12.4] | 28.4 [15.5, 39.5] | 6.0 [4.3, 7.9] |
| PLED | 0.1 [0.0, 0.1] | 0.0 [0.0, 0.0] | 0.2 [0.1, 0.3] | 1.2 [0.6, 2.1] | 4.0 [2.4, 6.1] |
| BCKG | 1.1 [0.7, 1.6] | 0.0 [0.0, 0.1] | 4.2 [2.4, 6.5] | 3.9 [2.9, 5.0] | 35.3 [26.5, 46.0] |
| EYEM | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.1 [0.1, 0.1] | 0.6 [0.4, 0.9] |
| ARTF | 0.2 [0.1, 0.4] | 0.0 [0.0, 0.0] | 0.2 [0.1, 0.3] | 0.6 [0.3, 1.0] | 4.1 [2.5, 6.4] |
| pathological | 0.2 [0.1, 0.3] | 0.1 [0.0, 0.2] | 8.0 [3.5, 12.6] | 30.2 [17.6, 41.0] | 11.1 [8.6, 14.1] |
| normal | 1.1 [0.7, 1.6] | 0.0 [0.0, 0.1] | 4.2 [2.4, 6.5] | 3.9 [2.9, 5.0] | 35.3 [26.5, 46.0] |
| non-brain | 0.2 [0.1, 0.4] | 0.0 [0.0, 0.0] | 0.2 [0.1, 0.3] | 0.7 [0.4, 1.1] | 4.7 [3.1, 7.1] |
| all | 1.5 [1.0, 2.1] | 0.2 [0.1, 0.3] | 12.4 [7.7, 17.1] | 34.7 [23.2, 44.7] | 51.1 [40.7, 64.0] |

### PAC share, α→γ (% of the test-set sum of Tort MI)

| Class / source | N | W | T | Unassigned | Below the gate |
|---|---|---|---|---|---|
| SPSW | 0.0 [0.0, 0.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.1] | 0.5 [0.1, 1.0] | 1.3 [0.3, 2.6] |
| GPED | 0.3 [0.1, 0.5] | 0.1 [0.0, 0.2] | 4.5 [1.8, 7.2] | 13.1 [7.7, 18.6] | 9.7 [6.4, 13.0] |
| PLED | 0.2 [0.1, 0.4] | 0.0 [0.0, 0.0] | 0.1 [0.0, 0.1] | 1.2 [0.7, 1.7] | 4.6 [2.8, 6.7] |
| BCKG | 3.2 [2.4, 4.2] | 0.0 [0.0, 0.0] | 6.9 [3.5, 10.8] | 6.6 [5.3, 7.9] | 40.4 [33.2, 48.4] |
| EYEM | 0.1 [0.0, 0.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.2 [0.1, 0.2] | 0.7 [0.5, 1.0] |
| ARTF | 0.5 [0.2, 1.0] | 0.0 [0.0, 0.1] | 0.1 [0.0, 0.2] | 1.0 [0.6, 1.6] | 4.8 [3.1, 6.9] |
| pathological | 0.5 [0.3, 0.8] | 0.1 [0.0, 0.2] | 4.6 [2.0, 7.3] | 14.7 [9.5, 20.1] | 15.5 [11.9, 18.8] |
| normal | 3.2 [2.4, 4.2] | 0.0 [0.0, 0.0] | 6.9 [3.5, 10.8] | 6.6 [5.3, 7.9] | 40.4 [33.2, 48.4] |
| non-brain | 0.6 [0.3, 1.1] | 0.0 [0.0, 0.1] | 0.1 [0.0, 0.2] | 1.1 [0.7, 1.8] | 5.5 [3.7, 7.7] |
| all | 4.4 [3.3, 5.5] | 0.1 [0.1, 0.2] | 11.6 [7.4, 16.0] | 22.5 [18.2, 26.9] | 61.4 [55.8, 67.5] |

### Sensitivity: 75th-percentile gate, δ→β (% of coupled units)

| Class / source | Coupled, % of units | N | W | T | Unassigned |
|---|---|---|---|---|---|
| SPSW | 19.8 [13.1, 32.9] | 2.0 [0.0, 5.2] | 1.2 [0.0, 3.4] | 14.8 [1.1, 36.0] | 81.9 [62.3, 95.9] |
| GPED | 72.6 [61.3, 81.3] | 0.5 [0.2, 1.1] | 5.7 [2.7, 8.6] | 8.9 [4.8, 13.0] | 84.9 [82.7, 87.4] |
| PLED | 31.3 [28.1, 34.7] | 1.1 [0.6, 1.7] | 0.6 [0.2, 1.1] | 6.0 [3.6, 8.6] | 92.2 [90.0, 94.5] |
| BCKG | 11.2 [8.5, 14.4] | 2.0 [1.3, 2.9] | 0.0 [0.0, 0.1] | 38.5 [28.0, 47.1] | 59.4 [51.1, 69.4] |
| EYEM | 10.8 [8.6, 13.5] | 2.6 [0.6, 5.4] | 0.0 [0.0, 0.0] | 12.4 [8.1, 17.3] | 84.9 [80.4, 89.1] |
| ARTF | 12.2 [6.9, 19.7] | 0.7 [0.2, 1.6] | 0.2 [0.0, 0.6] | 20.3 [10.7, 34.2] | 78.8 [65.1, 88.6] |
| pathological | 57.1 [46.2, 66.5] | 0.7 [0.3, 1.2] | 4.8 [2.3, 7.3] | 8.6 [5.3, 11.9] | 85.9 [83.9, 88.4] |
| normal | 11.2 [8.5, 14.4] | 2.0 [1.3, 2.9] | 0.0 [0.0, 0.1] | 38.5 [28.0, 47.1] | 59.4 [51.1, 69.4] |
| non-brain | 12.0 [7.4, 18.5] | 0.9 [0.3, 1.9] | 0.1 [0.0, 0.5] | 19.4 [11.0, 30.5] | 79.6 [68.4, 88.2] |
| all | 22.5 [17.3, 28.2] | 1.1 [0.8, 1.6] | 3.0 [1.3, 4.8] | 19.0 [14.1, 24.6] | 76.9 [72.1, 81.0] |

### Post hoc: conditions met by coupled δ→β units (%)

| Source | Persistence brief / intermediate / sustained | Not locked / ambiguous / locked / too few cycles | Broadband low / intermediate / high | Median slow cycles |
|---|---|---|---|---:|
| pathological | 10.4 / 33.7 / 55.9 | 77.1 / 11.5 / 7.3 / 4.1 | 0.2 / 40.0 / 59.8 | 9 |
| normal | 81.8 / 16.1 / 2.1 | 23.5 / 1.2 / 0.2 / 75.1 | 0.8 / 8.5 / 90.7 | 2 |
| non-brain | 35.1 / 52.7 / 12.2 | 43.0 / 3.2 / 0.0 / 53.9 | 0.2 / 47.1 / 52.7 | 3 |
| all | 26.4 / 30.5 / 43.1 | 64.6 / 9.0 / 5.6 / 20.8 | 0.3 / 33.4 / 66.2 | 7 |

### Window rows and label information, δ→β

Share of windows per row (%):

| Class / source | N | W | T | Unassigned | Mixed | No coupled channel |
|---|---|---|---|---|---|---|
| SPSW | 0.0 | 0.0 | 6.5 | 11.5 | 0.0 | 82.0 |
| GPED | 0.0 | 1.4 | 5.8 | 77.3 | 0.0 | 15.5 |
| PLED | 0.0 | 1.3 | 3.4 | 69.2 | 0.0 | 26.2 |
| BCKG | 0.0 | 0.0 | 8.0 | 4.2 | 0.0 | 87.8 |
| EYEM | 0.0 | 0.0 | 2.4 | 3.3 | 0.0 | 94.2 |
| ARTF | 0.0 | 0.0 | 8.3 | 9.0 | 0.0 | 82.7 |
| pathological | 0.0 | 1.3 | 5.2 | 69.9 | 0.0 | 23.6 |
| normal | 0.0 | 0.0 | 8.0 | 4.2 | 0.0 | 87.8 |
| non-brain | 0.0 | 0.0 | 7.5 | 8.3 | 0.0 | 84.2 |
| all | 0.0 | 0.3 | 7.3 | 20.7 | 0.0 | 71.7 |

One-vs-BCKG AUC of the 18 PAC summaries within each row (positive / BCKG windows):

| Positive | All windows | N | W | T | Unassigned | No coupled channel |
|---|---|---|---|---|---|---|
| SPSW | 0.760 [0.542, 0.889] (567 / 19,646) | n/r (0 / 0) | n/r (0 / 0) | n/r (37 / 1,575) | 0.842 [0.724, 1.000] (65 / 817) | 0.718 [0.495, 0.846] (465 / 17,254) |
| GPED | 0.916 [0.864, 0.951] (4,677 / 19,646) | n/r (0 / 0) | n/r (66 / 0) | 0.832 [0.642, 0.940] (272 / 1,575) | 0.894 [0.828, 0.939] (3,616 / 817) | 0.872 [0.837, 0.913] (723 / 17,254) |
| PLED | 0.881 [0.841, 0.916] (1,998 / 19,646) | n/r (0 / 0) | n/r (25 / 0) | 0.581 [0.427, 0.725] (68 / 1,575) | 0.790 [0.687, 0.865] (1,382 / 817) | 0.867 [0.823, 0.911] (523 / 17,254) |
| EYEM | 0.558 [0.494, 0.621] (329 / 19,646) | n/r (0 / 0) | n/r (0 / 0) | n/r (8 / 1,575) | n/r (11 / 817) | 0.662 [0.590, 0.735] (310 / 17,254) |
| ARTF | 0.401 [0.328, 0.497] (2,204 / 19,646) | n/r (0 / 0) | n/r (0 / 0) | 0.630 [0.454, 0.806] (182 / 1,575) | 0.546 [0.341, 0.736] (199 / 817) | 0.451 [0.393, 0.520] (1,823 / 17,254) |
| pathological | 0.904 [0.872, 0.931] (7,242 / 19,646) | n/r (0 / 0) | n/r (91 / 0) | 0.763 [0.605, 0.872] (377 / 1,575) | 0.852 [0.778, 0.906] (5,063 / 817) | 0.857 [0.815, 0.896] (1,711 / 17,254) |
| non-brain | 0.427 [0.359, 0.508] (2,533 / 19,646) | n/r (0 / 0) | n/r (0 / 0) | 0.648 [0.473, 0.815] (190 / 1,575) | 0.472 [0.333, 0.655] (210 / 817) | 0.460 [0.407, 0.518] (2,133 / 17,254) |

### Window rows and label information, θ→γ

Share of windows per row (%):

| Class / source | N | W | T | Unassigned | Mixed | No coupled channel |
|---|---|---|---|---|---|---|
| SPSW | 1.1 | 0.0 | 13.8 | 70.2 | 0.0 | 15.0 |
| GPED | 0.8 | 0.0 | 15.8 | 72.1 | 0.0 | 11.3 |
| PLED | 4.7 | 0.5 | 6.5 | 56.0 | 0.2 | 32.3 |
| BCKG | 8.2 | 0.3 | 7.0 | 23.9 | 0.0 | 60.6 |
| EYEM | 3.0 | 0.0 | 0.3 | 42.9 | 0.6 | 53.2 |
| ARTF | 12.4 | 0.0 | 2.9 | 34.5 | 0.0 | 50.2 |
| pathological | 1.9 | 0.1 | 13.1 | 67.5 | 0.1 | 17.4 |
| normal | 8.2 | 0.3 | 7.0 | 23.9 | 0.0 | 60.6 |
| non-brain | 11.2 | 0.0 | 2.6 | 35.6 | 0.1 | 50.6 |
| all | 6.9 | 0.2 | 8.1 | 35.6 | 0.0 | 49.1 |

One-vs-BCKG AUC of the 18 PAC summaries within each row (positive / BCKG windows):

| Positive | All windows | N | W | T | Unassigned | No coupled channel |
|---|---|---|---|---|---|---|
| SPSW | 0.760 [0.542, 0.889] (567 / 19,646) | n/r (6 / 1,610) | n/r (0 / 53) | 0.755 [0.554, 0.939] (78 / 1,384) | 0.276 [0.177, 0.582] (398 / 4,691) | 0.200 [0.045, 0.394] (85 / 11,908) |
| GPED | 0.916 [0.864, 0.951] (4,677 / 19,646) | n/r (38 / 1,610) | n/r (0 / 53) | 0.774 [0.561, 0.885] (740 / 1,384) | 0.952 [0.919, 0.971] (3,370 / 4,691) | 0.910 [0.858, 0.957] (529 / 11,908) |
| PLED | 0.881 [0.841, 0.916] (1,998 / 19,646) | 0.858 [0.772, 0.939] (93 / 1,610) | n/r (9 / 53) | 0.832 [0.760, 0.908] (129 / 1,384) | 0.887 [0.846, 0.919] (1,118 / 4,691) | 0.925 [0.882, 0.959] (645 / 11,908) |
| EYEM | 0.558 [0.494, 0.621] (329 / 19,646) | n/r (10 / 1,610) | n/r (0 / 53) | n/r (1 / 1,384) | 0.658 [0.576, 0.735] (141 / 4,691) | 0.622 [0.532, 0.704] (175 / 11,908) |
| ARTF | 0.401 [0.328, 0.497] (2,204 / 19,646) | 0.286 [0.156, 0.497] (273 / 1,610) | n/r (0 / 53) | 0.504 [0.328, 0.706] (64 / 1,384) | 0.551 [0.405, 0.722] (760 / 4,691) | 0.558 [0.469, 0.643] (1,107 / 11,908) |
| pathological | 0.904 [0.872, 0.931] (7,242 / 19,646) | 0.782 [0.674, 0.866] (137 / 1,610) | n/r (9 / 53) | 0.706 [0.533, 0.818] (947 / 1,384) | 0.924 [0.889, 0.951] (4,886 / 4,691) | 0.900 [0.858, 0.937] (1,259 / 11,908) |
| non-brain | 0.427 [0.359, 0.508] (2,533 / 19,646) | 0.293 [0.151, 0.528] (283 / 1,610) | n/r (0 / 53) | 0.510 [0.326, 0.717] (65 / 1,384) | 0.596 [0.469, 0.730] (901 / 4,691) | 0.557 [0.480, 0.630] (1,282 / 11,908) |

### Window rows and label information, α→γ

Share of windows per row (%):

| Class / source | N | W | T | Unassigned | Mixed | No coupled channel |
|---|---|---|---|---|---|---|
| SPSW | 2.5 | 0.0 | 3.2 | 81.5 | 0.9 | 12.0 |
| GPED | 5.6 | 0.3 | 15.4 | 73.2 | 0.0 | 5.4 |
| PLED | 10.8 | 0.0 | 2.9 | 52.3 | 0.5 | 33.6 |
| BCKG | 17.5 | 0.1 | 5.6 | 36.3 | 0.0 | 40.6 |
| EYEM | 19.8 | 0.0 | 0.3 | 57.1 | 0.0 | 22.8 |
| ARTF | 18.9 | 0.1 | 1.0 | 38.7 | 0.1 | 41.2 |
| pathological | 6.8 | 0.2 | 11.0 | 68.1 | 0.2 | 13.7 |
| normal | 17.5 | 0.1 | 5.6 | 36.3 | 0.0 | 40.6 |
| non-brain | 19.0 | 0.1 | 0.9 | 41.1 | 0.1 | 38.8 |
| all | 15.0 | 0.1 | 6.5 | 44.5 | 0.1 | 33.8 |

One-vs-BCKG AUC of the 18 PAC summaries within each row (positive / BCKG windows):

| Positive | All windows | N | W | T | Unassigned | No coupled channel |
|---|---|---|---|---|---|---|
| SPSW | 0.760 [0.542, 0.889] (567 / 19,646) | n/r (14 / 3,444) | n/r (0 / 11) | n/r (18 / 1,099) | 0.771 [0.592, 0.867] (462 / 7,125) | 0.462 [0.099, 0.749] (68 / 7,967) |
| GPED | 0.916 [0.864, 0.951] (4,677 / 19,646) | 0.906 [0.818, 0.955] (260 / 3,444) | n/r (15 / 11) | 0.814 [0.657, 0.906] (721 / 1,099) | 0.937 [0.890, 0.966] (3,425 / 7,125) | 0.889 [0.829, 0.940] (254 / 7,967) |
| PLED | 0.881 [0.841, 0.916] (1,998 / 19,646) | 0.876 [0.786, 0.944] (215 / 3,444) | n/r (0 / 11) | 0.606 [0.449, 0.764] (58 / 1,099) | 0.867 [0.810, 0.911] (1,045 / 7,125) | 0.949 [0.912, 0.976] (671 / 7,967) |
| EYEM | 0.558 [0.494, 0.621] (329 / 19,646) | 0.263 [0.141, 0.389] (65 / 3,444) | n/r (0 / 11) | n/r (1 / 1,099) | 0.545 [0.465, 0.631] (188 / 7,125) | 0.680 [0.575, 0.781] (75 / 7,967) |
| ARTF | 0.401 [0.328, 0.497] (2,204 / 19,646) | 0.554 [0.487, 0.614] (417 / 3,444) | n/r (3 / 11) | n/r (22 / 1,099) | 0.568 [0.477, 0.673] (852 / 7,125) | 0.460 [0.406, 0.531] (908 / 7,967) |
| pathological | 0.904 [0.872, 0.931] (7,242 / 19,646) | 0.918 [0.866, 0.953] (489 / 3,444) | n/r (15 / 11) | 0.804 [0.641, 0.893] (797 / 1,099) | 0.918 [0.883, 0.945] (4,932 / 7,125) | 0.909 [0.864, 0.945] (993 / 7,967) |
| non-brain | 0.427 [0.359, 0.508] (2,533 / 19,646) | 0.530 [0.447, 0.603] (482 / 3,444) | n/r (3 / 11) | n/r (23 / 1,099) | 0.593 [0.518, 0.667] (1,040 / 7,125) | 0.471 [0.424, 0.527] (983 / 7,967) |

### Token readout within δ→β window rows (tokenizer R² of X001–X003)

| Row | Windows | Rotation s0 | Identity s0 | Δ s0 | Rotation s2 | Identity s2 | Δ s2 |
|---|---:|---|---|---|---|---|---|
| N | 0 | — | — | — | — | — | — |
| W | 91 | 0.073 [0.012, 0.187] | 0.034 [0.013, 0.106] | +0.039 [-0.016, +0.113] | 0.074 [0.018, 0.180] | 0.053 [0.027, 0.113] | +0.021 [-0.025, +0.082] |
| T | 2,142 | 0.110 [0.055, 0.188] | 0.017 [0.001, 0.049] | +0.093 [+0.033, +0.179] | 0.141 [0.094, 0.187] | 0.018 [0.003, 0.062] | +0.123 [+0.063, +0.162] |
| unassigned | 6,090 | 0.053 [0.028, 0.110] | 0.000 [0.000, 0.000] | +0.053 [+0.028, +0.110] | 0.042 [0.016, 0.090] | 0.000 [0.000, 0.000] | +0.042 [+0.016, +0.090] |
| mixed | 0 | — | — | — | — | — | — |
| uncoupled | 21,098 | 0.000 [0.000, 0.006] | 0.000 [0.000, 0.000] | +0.000 [+0.000, +0.006] | 0.000 [0.000, 0.006] | 0.000 [0.000, 0.001] | +0.000 [+0.000, +0.005] |

## Same-class swap (post hoc control)

Rotation checkpoints rot-s0 and rot-s2; single-class batches of 32, each window receives the coupling of the preceding window of its batch; `random` is the shuffled-coupling arm of the source-attribution audit; `identity` is the checkpoint trained without rotation. Differences carry paired block-bootstrap intervals.

### Seed 0

κ: real 0.685 [0.623, 0.738], same-class 0.245 [0.183, 0.315], shuffled 0.173 [0.108, 0.251], identity 0.616 [0.554, 0.678].
κ differences: real − same-class +0.440 [+0.353, +0.512], same-class − shuffled +0.072 [+0.051, +0.096], same-class − identity -0.372 [-0.451, -0.289]. Batching check: max logit gap 1.4e-06 on 960 windows.

| Class | recall real | same-class | random | identity | real − same-class | same-class − random | same-class − identity |
|---|---:|---:|---:|---:|---|---|---|
| SPSW | 0.042 | 0.002 | 0.000 | 0.143 | +0.041 [+0.000, +0.170] | +0.002 [+0.000, +0.007] | -0.141 [-0.427, -0.018] |
| GPED | 0.770 | 0.080 | 0.017 | 0.602 | +0.690 [+0.598, +0.758] | +0.064 [+0.033, +0.103] | -0.522 [-0.697, -0.364] |
| PLED | 0.681 | 0.031 | 0.006 | 0.697 | +0.650 [+0.553, +0.747] | +0.025 [+0.013, +0.036] | -0.667 [-0.784, -0.525] |
| BCKG | 0.913 | 0.972 | 0.972 | 0.885 | -0.058 [-0.091, -0.029] | -0.001 [-0.003, +0.001] | +0.086 [+0.052, +0.122] |
| EYEM | 0.805 | 0.362 | 0.006 | 0.565 | +0.444 [+0.364, +0.513] | +0.356 [+0.285, +0.429] | -0.204 [-0.335, -0.075] |
| ARTF | 0.608 | 0.498 | 0.494 | 0.623 | +0.110 [+0.023, +0.184] | +0.004 [-0.007, +0.015] | -0.125 [-0.189, -0.056] |
| pathological | 0.498 | 0.037 | 0.008 | 0.481 | +0.460 [+0.412, +0.519] | +0.030 [+0.019, +0.043] | -0.443 [-0.548, -0.373] |
| normal | 0.913 | 0.972 | 0.972 | 0.885 | -0.058 [-0.091, -0.029] | -0.001 [-0.003, +0.001] | +0.086 [+0.052, +0.122] |
| non-brain | 0.707 | 0.430 | 0.250 | 0.594 | +0.277 [+0.223, +0.326] | +0.180 [+0.144, +0.217] | -0.164 [-0.238, -0.092] |

| Class | auc real | same-class | random | identity | real − same-class | same-class − random | same-class − identity |
|---|---:|---:|---:|---:|---|---|---|
| SPSW | 0.807 | 0.466 | 0.505 | 0.882 | +0.341 [+0.080, +0.470] | -0.039 [-0.063, -0.012] | -0.416 [-0.604, -0.049] |
| GPED | 0.970 | 0.654 | 0.569 | 0.958 | +0.316 [+0.219, +0.413] | +0.085 [+0.055, +0.119] | -0.304 [-0.411, -0.201] |
| PLED | 0.946 | 0.754 | 0.738 | 0.936 | +0.192 [+0.132, +0.266] | +0.015 [-0.010, +0.044] | -0.183 [-0.251, -0.126] |
| BCKG | 0.943 | 0.700 | 0.609 | 0.934 | +0.243 [+0.194, +0.288] | +0.091 [+0.060, +0.120] | -0.234 [-0.285, -0.179] |
| EYEM | 0.995 | 0.950 | 0.868 | 0.987 | +0.045 [+0.026, +0.067] | +0.081 [+0.050, +0.115] | -0.037 [-0.059, -0.017] |
| ARTF | 0.851 | 0.842 | 0.851 | 0.813 | +0.009 [-0.020, +0.040] | -0.009 [-0.014, -0.004] | +0.029 [-0.027, +0.084] |
| pathological | 0.908 | 0.624 | 0.604 | 0.926 | +0.283 [+0.190, +0.336] | +0.020 [+0.006, +0.034] | -0.301 [-0.378, -0.166] |
| normal | 0.943 | 0.700 | 0.609 | 0.934 | +0.243 [+0.194, +0.288] | +0.091 [+0.060, +0.120] | -0.234 [-0.285, -0.179] |
| non-brain | 0.923 | 0.896 | 0.860 | 0.900 | +0.027 [+0.011, +0.044] | +0.036 [+0.020, +0.053] | -0.004 [-0.030, +0.023] |


### Seed 2

κ: real 0.713 [0.664, 0.759], same-class 0.253 [0.181, 0.325], shuffled 0.182 [0.108, 0.265], identity 0.699 [0.633, 0.754].
κ differences: real − same-class +0.460 [+0.378, +0.530], same-class − shuffled +0.071 [+0.039, +0.104], same-class − identity -0.446 [-0.523, -0.350]. Batching check: max logit gap 0.0e+00 on 960 windows.

| Class | recall real | same-class | random | identity | real − same-class | same-class − random | same-class − identity |
|---|---:|---:|---:|---:|---|---|---|
| SPSW | 0.210 | 0.009 | 0.004 | 0.048 | +0.201 [+0.093, +0.350] | +0.005 [-0.005, +0.014] | -0.039 [-0.178, +0.008] |
| GPED | 0.790 | 0.130 | 0.034 | 0.887 | +0.661 [+0.592, +0.712] | +0.096 [+0.055, +0.147] | -0.758 [-0.807, -0.694] |
| PLED | 0.640 | 0.012 | 0.003 | 0.625 | +0.629 [+0.479, +0.752] | +0.009 [+0.003, +0.014] | -0.613 [-0.755, -0.450] |
| BCKG | 0.940 | 0.993 | 0.993 | 0.922 | -0.053 [-0.081, -0.028] | +0.000 [-0.002, +0.001] | +0.071 [+0.040, +0.107] |
| EYEM | 0.663 | 0.103 | 0.003 | 0.356 | +0.559 [+0.467, +0.641] | +0.100 [+0.063, +0.145] | -0.252 [-0.368, -0.132] |
| ARTF | 0.599 | 0.434 | 0.447 | 0.545 | +0.165 [+0.098, +0.235] | -0.013 [-0.032, +0.005] | -0.111 [-0.169, -0.049] |
| pathological | 0.547 | 0.050 | 0.014 | 0.520 | +0.497 [+0.438, +0.558] | +0.036 [+0.022, +0.054] | -0.470 [-0.538, -0.409] |
| normal | 0.940 | 0.993 | 0.993 | 0.922 | -0.053 [-0.081, -0.028] | +0.000 [-0.002, +0.001] | +0.071 [+0.040, +0.107] |
| non-brain | 0.631 | 0.269 | 0.225 | 0.450 | +0.362 [+0.302, +0.419] | +0.044 [+0.024, +0.068] | -0.182 [-0.249, -0.109] |

| Class | auc real | same-class | random | identity | real − same-class | same-class − random | same-class − identity |
|---|---:|---:|---:|---:|---|---|---|
| SPSW | 0.978 | 0.889 | 0.907 | 0.923 | +0.088 [+0.041, +0.176] | -0.017 [-0.030, -0.008] | -0.034 [-0.121, +0.028] |
| GPED | 0.977 | 0.791 | 0.700 | 0.967 | +0.186 [+0.095, +0.272] | +0.092 [+0.072, +0.111] | -0.176 [-0.266, -0.083] |
| PLED | 0.945 | 0.653 | 0.591 | 0.924 | +0.292 [+0.237, +0.349] | +0.062 [+0.043, +0.081] | -0.271 [-0.333, -0.207] |
| BCKG | 0.948 | 0.787 | 0.726 | 0.949 | +0.161 [+0.115, +0.207] | +0.061 [+0.047, +0.075] | -0.162 [-0.213, -0.109] |
| EYEM | 0.997 | 0.957 | 0.857 | 0.964 | +0.040 [+0.023, +0.060] | +0.100 [+0.071, +0.132] | -0.007 [-0.032, +0.018] |
| ARTF | 0.846 | 0.839 | 0.851 | 0.886 | +0.007 [-0.018, +0.035] | -0.012 [-0.020, -0.006] | -0.046 [-0.095, -0.001] |
| pathological | 0.967 | 0.778 | 0.732 | 0.938 | +0.189 [+0.158, +0.226] | +0.045 [+0.037, +0.054] | -0.160 [-0.203, -0.125] |
| normal | 0.948 | 0.787 | 0.726 | 0.949 | +0.161 [+0.115, +0.207] | +0.061 [+0.047, +0.075] | -0.162 [-0.213, -0.109] |
| non-brain | 0.922 | 0.898 | 0.854 | 0.925 | +0.024 [+0.011, +0.039] | +0.044 [+0.031, +0.059] | -0.027 [-0.055, -0.001] |

## Execution

- Indicators: `scripts/experiments/mechanism_indicators.py`; synthetic validation: `mechanism_synthetic.py`; statistics and merge: `mechanism_grid.py`; swap logits: `source_attribution_logits.py --coupling same_class` (the `real` and `shuffled` paths are unchanged).
- Thresholds: persistence ≤ 6 brief, ≥ 10 sustained; broadband ≤ 0.6 low, ≥ 1.2 high; Rayleigh ≤ 3.0 not locked, ≥ 4.6 locked. Gate: 0.02387, 0.003612, 0.001480 (train-split 90th percentile of X001–X003). Raw train and validation signals were not available, so no threshold was tuned on TUEV signals.
- Label information is cross-fitted inside the test set (five contiguous fifths, C = 0.1) and is descriptive. The post hoc tables and the same-class swap were not preregistered in the source-attribution plan; the swap was specified in this audit's plan before it was read.
- The swap runs used a snapshot of `paclock_bench` at `48406c7`, because another task was editing the checkout.
- Compute: Mac mini CPU only, **0 GPU hours**. Same-class swap runs: 1.62 h × 3 threads and 1.80 h × 2 threads, about 8.5 core-hours; indicator extraction about 8 minutes on one core; statistics under 0.5 core-hours. All on 2026-12-14.
- Local: `.local/workspace/maintenance/op-mechanism-grid-20261214/` (indicators, logits, receipts, per-stage JSON). All numbers: [`tuev-mechanism-grid-20261214.json`](tuev-mechanism-grid-20261214.json).
