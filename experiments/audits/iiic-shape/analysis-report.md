# IIIC · Waveform discrimination from signals to decisions

16 December 2026 · Exploratory validation analysis · [Frozen plan](../iiic-shape-plan-20261215.md) · [Statistics and checks](stats-appendix.md) · [Figure guide](figure-catalog.md) · [Fixed fits](report.json) · [Probe refits](refit.json)

**Rotation improved the linear readout of waveform labels from tokens. The advantage reversed at the six-class output.** For the two waveform comparisons, the average AUROC difference between the rotated and identity models was +0.0603 at the token probe and −0.0158 for the final logit margins. Among the four focal classes, the largest error category was a prediction of Other or SZ. We kept the model unchanged under [D-087](../../../docs/4-decisions.md#d087).

## What the earlier signal study motivated

[Source attribution](../tuev-source-attribution-20261213.md) found higher δ→β MI in TUEV periodic discharges than in background. Adding PAC to spectral features improved AUROC against background by 0.021 for GPED and 0.024 for PLED. [The mechanism analysis](../tuev-mechanism-grid-20261214.md) described sustained, repeated patterns. A comparison against background leaves open whether the model can distinguish two types of repeated activity. The [IIIC atlas](../v6-atlas.md) suggested separate tests for lateralized and generalized patterns.

Here we compare periodic discharges (PD) with rhythmic delta activity (RDA) within each spatial label. The spatial controls compare lateralized (L) and generalized (G) labels within each waveform category. These are annotated classes. They do not establish a physiological origin for the coupling.

Both models used seed 0. They were trained separately on different hardware and selected on the same validation split used here. A previous test-set summary motivated the question. We froze the analysis before this replay, used 73,637 training windows and 15,778 validation windows, and left the test partition untouched.

## Where the separation appears

Each cell is validation AUROC. The two means weight their respective label pairs equally. The first six rows use separately fitted binary logistic probes. The last two use the original six-class networks.

| Score | LPD vs LRDA | GPD vs GRDA | Waveform mean | LPD vs GPD | LRDA vs GRDA | Spatial mean |
|---|---:|---:|---:|---:|---:|---:|
| Spectral features (F) | 0.7598 | 0.9139 | 0.8369 | 0.9413 | 0.7102 | 0.8258 |
| F + left–right power differences (B) | 0.7567 | 0.9048 | 0.8307 | 0.9457 | 0.8308 | 0.8883 |
| B + whole-window δ→β MI | 0.8357 | 0.9403 | 0.8880 | 0.9606 | 0.8308 | 0.8957 |
| B + identity tokens | 0.8295 | 0.9272 | 0.8784 | 0.9460 | 0.8506 | 0.8983 |
| B + content before rotation | 0.8305 | 0.9299 | 0.8802 | 0.9467 | 0.8503 | 0.8985 |
| B + rotated tokens | 0.9030 | 0.9743 | 0.9387 | 0.9542 | 0.8451 | 0.8997 |
| Identity logit margin | 0.9628 | 0.9724 | 0.9676 | 0.9862 | 0.8709 | 0.9285 |
| Rotated logit margin | 0.9350 | 0.9687 | 0.9518 | 0.9803 | 0.8712 | 0.9258 |

![Signal controls, frozen token probes and final logit contrasts by label pair](figures/stage-contrasts.png)

**Signal.** Adding left–right log-power differences to F improved the spatial mean by 0.0625. Adding the six whole-window modulation index (MI) summaries to B improved the waveform mean by 0.0573. The long-window MI and the local rotation measure different quantities. The experiment does not show that they encode the same feature.

**Representation.** The rotated-token advantage was +0.0734 for LPD vs LRDA and +0.0471 for GPD vs GRDA. The mean advantage over the spatial controls was +0.0589 [0.0344, 0.0886]. With the rotated model's own weights fixed, comparing its post-rotation tokens with its pre-rotation content gave a waveform gain of +0.0585 [0.0381, 0.0831]. This isolates the change in linear accessibility at the rotation step for the chosen pooling and probe.

**Training-sample sensitivity.** We also [refitted the probes](stats-appendix.md#refits) on 2,000 training resamples and evaluated each on its paired validation resample. The median waveform difference was +0.0610 [+0.0363, +0.0907] against identity and +0.0594 [+0.0361, +0.0884] against the same model before rotation. Both neural checkpoints stayed fixed. This checks whether the probe fitting sample accounts for the result.

**Final scores.** For each true pair we ranked every window by the difference of its two logits, irrespective of the class predicted. The primary paired difference was **−0.0158 [−0.0276, −0.0064]**. The larger gap was lateralized, −0.0278 [−0.0517, −0.0099]. For generalized patterns the estimate was −0.0037 [−0.0096, +0.0021]. Both models' mean final AUROCs exceed their own token-probe means. The probes and final classifiers solve different problems. These comparisons cannot locate a loss of information inside the encoder.

## What the classifiers got wrong

![Full six-class confusion matrices, with counts and percentages for each true label](figures/confusions.png)

Six-class Cohen κ was 0.5388 with rotation and 0.5629 with identity, a paired difference of −0.0241 [−0.0413, −0.0070]. In the table below, each true focal class contributes one quarter of its row percentages. The denominator in each row includes correct predictions. Differences are percentage points, calculated before rounding.

| Outcome | Identity | Rotated | Rotated minus identity, 95% block interval |
|---|---:|---:|---:|
| Correct | 66.79% | 62.69% | −4.10 [−6.01, −2.36] |
| Wrong waveform only | 4.78% | 5.57% | +0.79 [−0.24, +1.98] |
| Wrong spatial label only | 6.73% | 7.62% | +0.89 [−0.36, +2.24] |
| Both wrong | 0.68% | 1.05% | +0.37 [−0.03, +0.93] |
| Other or SZ | 21.02% | 23.08% | +2.05 [+0.43, +3.78] |

A closer look at the [counts](stats-appendix.md#errors) explains why the pooled result alone is insufficient.

- For LPD and LRDA, the rotated classifier had **576 fewer correct predictions**. Other/SZ accounted for 323 additional errors, spatial swaps for 169, both attributes for 47 and waveform swaps for 37.
- For GPD and GRDA there were **228 more correct predictions**, including a net gain of 249 for GRDA. Across all true classes the rotated model predicted GRDA 666 more times, including 417 additional false positives.
- Across the four focal rows, Other predictions fell by 51 and SZ predictions rose by 217. These are net changes in counts. The two matrices alone cannot identify individual prediction switches.

### Which windows accounted for the net difference?

We matched decisions on the same validation windows after examining the original matrices. This [post hoc check](stats-appendix.md#paired) separates cases in which only one classifier was correct from those in which both made different errors.

![Numbers of windows correctly classified by only one model, with the other model's prediction grouped by error type](figures/paired-decisions.png)

For the two lateralized classes, only identity was correct on 785 windows and only the rotated model on 209. Of the 785, the rotated model predicted Other or SZ on 421 and the opposite waveform at the same spatial label on 125. For GRDA, only the rotated model was correct on 389 windows, including 187 labeled Other by the identity model. The net differences conceal substantial disagreement in both directions.

## Decision and remaining question

The [planned conditions](../iiic-shape-plan-20261215.md#decision-before-any-model-change) on token readout, within-weight agreement and final scores were met. The condition on actual mistakes failed. Same-spatial waveform errors ranked third under rotation, behind Other/SZ and spatial errors. Doubling the block length or excluding windows with a flat channel left the decision unchanged. **We did not implement or fit a waveform auxiliary head.**

This study supports keeping the phase representation as a way to expose waveform distinctions early. It gives no evidence that emphasizing the PD–RDA boundary during training would resolve the main six-class errors. The first question for a future matched comparison is whether the excess LPD/LRDA errors into SZ, Other and generalized classes persist when the training conditions are held constant. The present results remain specific to two selected checkpoints and this validation cohort.
