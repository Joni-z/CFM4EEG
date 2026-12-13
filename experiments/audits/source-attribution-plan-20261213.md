# TUEV source attribution: plan (2026-12-13)

Written and pushed before any test-set number for Q1–Q3 was computed. Test
labels had been used only to pick the two windows of the operator trace figure
(`presentations/20261211-group-meeting/operator_trace.py`).

## Question

Measured PAC in EEG mixes three sources: pathological brain activity, normal
brain activity and non-brain physical structure (eye movement, muscle,
electrode artifacts). TUEV labels one source per window. For each class:

- **Q1 signal.** How much PAC does the raw EEG carry?
- **Q2 token.** How much of it do the frozen CfFT tokens hold, with and without rotation?
- **Q3 use.** How much does the trained rotation model rely on it?

## Classes and sources

| Label index | Class | Source |
|---:|---|---|
| 0 | SPSW | pathological |
| 1 | GPED | pathological |
| 2 | PLED | pathological |
| 3 | EYEM | non-brain |
| 4 | ARTF | non-brain |
| 5 | BCKG | normal |

Every class is reported separately, then the three source groups. A group
value is the unweighted mean of its classes' values unless stated otherwise.

## Data, models, uncertainty

- TUEV processed arrays (train 68,445, validation 15,487, test 29,421 windows)
  and the Tang descriptors of the feature-profile readout
  (`feature-profile-preregistration-20261213.md`): X001–X003 Tort MI for
  δ→β, θ→γ, α→γ; X004–X005 AAC; six channel summaries per descriptor.
- Models: the four checkpoints of the feature-profile preregistration
  (rot-s0, id-s0, rot-s2, id-s2).
- Every interval is a 95% percentile interval from a block bootstrap over
  contiguous blocks of 368 test windows, 2,000 resamples, seed 20261213. Within
  a comparison the same draw is applied to both arms. A resample in which a
  required class is absent is discarded and counted.
- A class with fewer than 300 test windows is reported with its n and flagged
  as unstable.

## Q1 signal (raw EEG)

- **Strength.** For each band pair, the median over a class's test windows of
  the channel-mean Tort MI (original units), divided by the same median over
  BCKG test windows.
- **Label information.** One-vs-BCKG ROC AUC of a class-weighted L2 logistic
  regression (`class_weight="balanced"`), fit on the train windows of the two
  classes, inputs z-scored with train statistics, using (a) the 18 PAC summary
  columns, (b) the 96 frequency-family columns, (c) both. C is chosen from
  {0.001, 0.01, 0.1, 1} by validation AUC, separately for each class and input
  set. Reported on test: (a), (b) and the increment (c) − (b). For the source
  groups the positive class pools the group's classes.

## Q2 token (frozen representations)

From the ridge outputs of the feature-profile readout (`test_predictions.npz`,
`test_targets.npy`; nothing is refit): the mean readout R² of X001–X003 within
each class's test windows, tokenizer scope and encoder-peak scope, rotation and
identity, seeds 0 and 2, and the difference rotation − identity. R² uses the
class's own target variance and, as in the readout, clips each of the six
summaries at zero before averaging.

## Q3 use (trained model)

On the TUEV test set, for each seed:

- **Real coupling:** the rotation checkpoint as trained.
- **Shuffled coupling:** the same checkpoint with
  `pac_token_mode="sample_shuffle"`. Test windows are placed in one fixed
  random order (NumPy `default_rng(20261213).permutation`), run in batches of
  32, and each window receives the coupling tensor Z of the preceding window of
  its batch (the first receives the last). Outputs are returned to the original
  order. Weights, filters, envelopes and waveform content are unchanged.
- **No rotation:** the identity checkpoint of the same seed.

Checks before reading any difference: the real-coupling run in the permuted
order reproduces the natural-order logits, and its Cohen's κ matches the
recorded test score of the checkpoint.

Per class: recall (argmax prediction) and one-vs-rest ROC AUC (softmax
probability); differences real − shuffled and rotation − identity. Overall κ
and balanced accuracy for reference.

## Interpretation rule

A class **uses PAC** only if real − shuffled is positive with a 95% interval
excluding zero in **both** seeds, for recall or for AUC (the same metric in
both seeds). A source uses PAC only if the mean over its classes meets the same
rule. Every class is reported, including nulls and opposite signs. Q1 and Q2
describe presence and readability; they are not evidence of use.

## Compute

CPU only: 145 (at most 16 cores) and small Torch `cs` jobs.
