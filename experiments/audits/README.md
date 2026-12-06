# Experiments by research question

| Question | Evidence | What was compared |
|---|---|---|
| Can the original CfFT operator recover known coupling? | [Synthetic measurement](pac-measurement/README.md) | The original filterbank and local moment on signals with a prescribed coupling relationship, before token construction. |
| Does CfFT make PAC readable from its tokens? | [Two-axis tokenizer ablations](pac-token-readout-twoaxis-20261113.json) | Four token constructions on TUEV, seed 2, with a common reader and the same three PAC readout targets. |
| Does a 5 s local moment measure coupling better, and what does it cost? | [5 s window on TUEV](pac-window-5s-20261203.md) | The same two-axis model with `pac_patch_len` 1000 instead of 50: known-PAC assay, test scores and frozen readout against the same-host seed-0 control. |
| What can we read from other models? | [Released and fine-tuned checkpoints](cfc-stage-comparison-20261116.md) · [fine-tuned scores](finetuned-cfc-readout-20261116.md) | Tokenizer and encoder endpoints, with checkpoint initialization and task fine-tuning recorded separately. |
| Does removing readable PAC change prediction? | [Frozen-model erasure](cfc-erase-20261122.md) | Original predictions, a PAC eraser, a shuffled-target eraser and rank-matched random erasers. |
| How much can PAC predict by itself? | [PAC-only Closure](cfc-pac-closure-20261122.md) | The same classifier fitted to 18 PAC summaries or random features, compared with the full models on the same test windows. |
| Which checkpoint reports the main CfFT model on TUEV? | [Main checkpoint and reproduction](tuev-main-checkpoint-20261123.md) | The two-axis measured seed-2 checkpoint (κ 0.7134), its two sibling seeds, a re-evaluation with current code and a training-code equivalence check. |
| Does PAC add to band power, and more than AAC? | [Feature-level increments](pac-power-increment-20261123.md) | Power, PAC and AAC summaries from raw EEG, alone and combined, with dimension-matched Gaussian controls and the Closure classifier. |
| Does CfFT need PAC specifically, or would AAC do? | [AAC-guided CfFT](cfft-aac-control-20261123.md) | The same model with the PAC moment replaced by an envelope correlation; same parameters, initialization and recipe. TUEV pairs two Torch runs; TUSZ, IIIC, ISRUC and CHB-MIT pair a Torch AAC run with the existing PAC record, and each row also lists the strongest baseline. |
| Does rotation make PAC readable on CHB-MIT with the two-axis model? | [Two-axis CHB-MIT readout, Closure and erasure](pac-readout-chbmit-twoaxis-20261204.md) | Measured and no-rotation checkpoints (seeds 0 and 2) and the 5 s variant on the enriched 17,386-window test set: frozen readout, PAC-only Closure and erasure of the measured seed-0 model. |
| Which CHB-MIT test windows were used? | [Protocol and score audit](../../docs/CHBMIT_SCORE_AUDIT.md) | Legacy seizure-enriched windows and the natural test grid have separate comparisons. |

The TUEV main-model result is the seed-2 checkpoint above. The TUEV tokenizer-ablation table uses seed 2. The CfFT TUEV erasure and Closure comparison uses seed 0. Follow the checkpoint and cohort in each report when combining results.

## Three-axis rows and links in these records

The audit files are kept exactly as recorded before the repository split, so some contain three-axis material:

- In [Erase](cfc-erase-20261122.md), [Closure](cfc-pac-closure-20261122.md) and the [checkpoint comparison](cfc-stage-comparison-20261116.md), the **CfFT CHB-MIT rows** use the three-axis checkpoint `66dbc591…` (`chbmit-quad_range_20260916`, seed 0) on the natural-grid windows. They are not results of this line's two-axis model. For the two-axis model on the enriched windows use the [2026-12-04 audit](pac-readout-chbmit-twoaxis-20261204.md) instead. The same checkpoint supplies the CfFT CHB-MIT rows in `cfc-released-40-20261115.*`, `cfc-tokenizer-pac-20261116.csv`, `pac-guidance-readout-20261110.json`, `real-eeg-pac-20261110.json` and `real-eeg-pac-chbmit-20261110.json`. The TUEV CfFT rows are two-axis.
- `demod-cfc-readout-20261116.*`, linked from the checkpoint comparison, and `papers/demodulation/evidence/baseline-results.json`, linked from the AAC control, moved to the demodulation repository. Versions before the split: [readout](https://github.com/Joni-z/CFM4EEG/blob/1f1cc1d/experiments/audits/demod-cfc-readout-20261116.csv) · [baseline evidence](https://github.com/Joni-z/CFM4EEG/blob/1f1cc1d/papers/demodulation/evidence/baseline-results.json).
