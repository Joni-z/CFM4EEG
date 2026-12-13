# Feature-profile readout: preregistration (2026-12-13)

Written before any representation was extracted.

## Question

Does PAC-guided rotation write PAC into CfFT tokens while leaving the other
EEG descriptor families as readable as without rotation?

## Models

TUEV two-axis CfFT, trained from scratch (runs `tuev-range_twoaxis_*_20260917`).

| Tag | Mode | Seed | Checkpoint SHA-256 |
|---|---|---:|---|
| rot-s0 | measured (rotation) | 0 | e6529e504aeb76b5… |
| id-s0 | identity (no rotation) | 0 | bcf7c8a9e9613766… |
| rot-s2 | measured (rotation) | 2 | 1fb2b132f935d890… |
| id-s2 | identity (no rotation) | 2 | 79a451680753c0df… |

## Targets

The 63 per-channel descriptors of Tang et al. (arXiv:2605.11410v2,
Appendix A) in six families: frequency 16, time domain 10, time–frequency 11,
complexity 7, cross-frequency 5 (X001–X003 PAC, X004–X005 AAC), cross-channel
14. The arrays were extracted on Torch on 2026-12-08
(`/scratch/zz5070/CFM4EEG-priors-20261209/features/tuev`) from TUEV data whose
signal SHA-256 matches the 145 copy. Each descriptor is summarized across
channels by mean, std, min, max, median and IQR and robust-scaled with train
statistics.

## Readout

Mean-pooled frozen representations at the tokenizer and encoder layers 1–6.
Affine ridge with alpha ∈ {0.1, 1, 10, 100}, fit on train. Per descriptor,
alpha (tokenizer scope) or alpha and layer (encoder-peak scope) are chosen on
validation. Test R² clips each summary at zero before averaging the six. A
permuted-train-target ridge gives a chance floor.

## Hypotheses (tokenizer scope, each seed separately)

- **H1, PAC written in.** The mean ΔR² (rotation − identity) over X001–X003 is
  positive and its 95% bootstrap lower bound exceeds 0.
- **H2, other information preserved.** For each of frequency, time domain,
  time–frequency, complexity and cross-channel, the family-mean ΔR² has a 95%
  lower bound above −0.02 (non-inferiority margin 0.02).

Encoder-peak scope, the AAC descriptors X004–X005 and single descriptors are
reported as exploratory.

## Uncertainty

TUEV test windows (29,421) are stored in recording order without per-window
subject identifiers. Intervals use a paired block bootstrap over contiguous
blocks of 368 windows (≈ test windows per test subject), 2,000 resamples,
applied identically to both models of a pair.

## What would count against the claim

H1 failing for both seeds, or any family failing H2 in both seeds.
