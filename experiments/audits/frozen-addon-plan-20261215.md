# Frozen add-on test of T2's two components: plan (2026-12-15)

Written and pushed before any arm was trained and before any validation or test number of any arm existed. It follows decision D-068 (one component per change, plan before training) and fix (a) of finding F4 in the independent audit of 2026-12-14 (local, `.local/workspace/maintenance/op-mechanism-method-audit-20261214/review.md`; its findings F2, F3, F5 and F8 are used below).

## Question

[Coupling selection](coupling-selection-20261214.md) trained T2 from scratch with two additions to the TUEV reference T0 and measured kappa 0.7022 against 0.6706 (+0.032, 0.001 to 0.065). The run cannot say which addition helped, and the same recipe has differed by 0.043 kappa between runs. Which of the two additions helps, and does it help because of coupling?

## Design

Every arm is the T0 model plus new parameters. All T0 weights are loaded from the T0 checkpoint and frozen; only the new parameters train. Both additions are neutral at their starting value, so each arm starts as T0 exactly, and every change of a test logit is caused by the trained addition.

Reference T0: `tuev-select_reference_torch_20261214`, seed 2, ledger record `10086a63fc0a16499b0e`, checkpoint SHA-256 `f59490a8…f116e7`, test kappa 0.6706.

| Arm | Addition | New parameters (all that train) | Config key |
|---|---|---|---|
| A | Second PAC window of 5 s. Tokens rotated by the 0.25 s moment and tokens rotated by the 5 s moment are concatenated and mixed by `scale_proj`, which starts as "pass the 0.25 s tokens". | `frontend.scale_proj` weight 128×256 and bias 128 (32,896) | `pac_patch_len: [50, 1000]`, `pac_scale_init: first` |
| A-ctrl | Coupling-destroyed twin of A. The 5 s moment is taken after every band's envelope is rotated in time against the phases by one offset per window (between 1.25 s and 3.75 s, from a fixed table indexed by the position in the batch; evaluation loaders are not shuffled, so each validation and test window has a fixed offset). Each band's phase series and envelope distribution are those of the real window; their alignment in time is broken. The 0.25 s moment is untouched. | as A | A plus `pac_window_surrogate: circular_shift` |
| B | Broadband-alignment scalar of T2: per electrode and 0.25 s patch, the mean over the 120 slow-to-fast pairs of \|Z_ij\| / std_t(A_j), detached, added to the tokens through a zero-initialized vector per band. | `frontend.alignment_weight` 16×128 (2,048) | `broadband_alignment: add` |
| B-ctrl | Band-power twin of B. Same path, shape and zero start; the scalar is the mean over the 16 bands of log(1 + mean envelope) in the patch, detached, mapped by a fixed affine map to B's mean and standard deviation. No phase enters. | as B | `broadband_alignment: power`, `alignment_affine` |
| A+B | Both additions: the add-on analogue of T2. | both (34,944) | A and B together |

The affine constants of B-ctrl are measured once, before training, on 512 train windows (fixed seed 20261215) with T0's filters: `scripts/experiments/frozen_addon_step0.py calibrate`. They are written into the config and reported.

Code: `init_checkpoint`, `init_new_parameters`, `trainable_parameters`, `validate_at_start` and `evaluate_test` in the trainer and `paclock_bench/training/addon.py`; the two twins in the frontend. All are off by default. Tests: `tests/test_frozen_addon.py`.

Checks before training, on Torch:
- Loading: the checkpoint must hold exactly the arm's tensors minus the declared new ones; every loaded tensor is compared after loading.
- Step 0: each arm's logits on the first 256 test windows are compared with T0's (maximum absolute difference; no metric is computed). Above 1e-5 the experiment stops.
- The model has no layer with running statistics (no BatchNorm), so frozen modules need no special mode. Dropout and the input augmentation stay active in training, as in T0.

## Recipe

Same data, augmentation, loss (cross-entropy, label smoothing 0.1), batch size 32, gradient clipping 1.0 and seed 2 as T0. AdamW on the new parameters only, cosine schedule to zero without warm-up. Weight decay 0: the starting value of `scale_proj` is the reference model, and decay toward zero would pull it away from that.

Learning rate and epochs come from a pilot that uses the validation split only (the test split is not loaded): arms A and B, each at 1e-3 and 1e-4, 5 epochs.
- Learning rate, per family (A and A-ctrl; B and B-ctrl): the one whose pilot run reaches the higher validation kappa at any of its 5 epochs. A tie gives 1e-4. A+B uses the lower of the two.
- Epochs, per family: 10 if the pilot run at the chosen rate has its best validation kappa in epoch 4 or 5, otherwise 5. A+B uses the larger of the two.

The final arms are trained anew with that recipe. Checkpoint: the epoch with the highest validation kappa. The starting model is validated and recorded (its validation kappa must equal T0's 0.6108) but is not a candidate, so every arm is evaluated at a trained state. Test scores are read once, from that checkpoint. The chosen rates, epochs and affine constants are added to this file, and the final configs committed, before any final arm starts.

## Metrics

TUEV test split, 29,421 windows, T0's own test logits as the reference.

- Cohen's kappa and balanced accuracy at the argmax.
- One-vs-rest AUC of each class from the softmax probability, and their mean.
- Paired log-odds of the true class: for window n and model m, l_m(n) = log p_m(y_n) − log(1 − p_m(y_n)). For two models, d(n) = l_a(n) − l_b(n). Reported per class (mean of d over the windows of the class), as the class-balanced mean (mean of the six class means; primary), and as the mean over all windows.
- Intervals: paired block bootstrap over contiguous test windows, 80 blocks of 368 windows, 2,000 resamples, seed 20261215, the same resampled rows for every arm and quantity, percentile 95%. Resamples missing a class are discarded and counted.

Argmax recall per class is reported as description only (audit F4: it moved as much between two runs of the unchanged recipe as T2 moved it).

Script: `scripts/experiments/frozen_addon_report.py`, committed before any final arm starts.

## Predictions

A prediction is "held" when the point estimate is on the predicted side and the interval excludes zero, "held, not resolved" when the point estimate is on the predicted side and the interval includes zero, and "not held" otherwise. Nulls are reported.

1. **A beats its control.** Class-balanced paired log-odds of A against A-ctrl is above 0.
2. **B beats its control.** Class-balanced paired log-odds of B against B-ctrl is above 0.
3. **Where A's gain is.** The [mechanism grid](tuev-mechanism-grid-20261214.md) found that sustained, repeated coupling marks GPED and PLED. The 5 s moment should therefore help those two classes most: mean over GPED and PLED of the per-class log-odds of A against A-ctrl, minus the mean over SPSW, EYEM, ARTF and BCKG, is above 0.
4. **Where B's gain is.** The grid places transient and broadband coupling in SPSW, EYEM, ARTF and background: mean over those four classes of the per-class log-odds of B against B-ctrl, minus the mean over GPED and PLED, is above 0.
5. **The add-on analogue of T2 helps.** Class-balanced paired log-odds of A+B against T0 is above 0. Its kappa difference is reported beside T2's +0.032, as description.

Every arm against T0 (kappa, balanced accuracy, AUC, log-odds) is reported as description.

Failure conditions:
- If prediction 1 (or 2) is not held with a resolved interval, a gain of that component over T0, if there is one, is not attributed to coupling of that kind. The component is then not written as evidence that the tokenizer separates mechanisms and does not enter the main model (reopen condition of D-014).
- If a component and its control both exceed T0 by a similar amount, the gain belongs to the added path (more parameters, further training on a frozen model, band power), not to coupling.
- If no arm exceeds T0 with a resolved interval, add-on training does not reproduce T2's gain. T2's +0.032 then stays unattributed: joint training of the whole model or run-to-run variation.
- If prediction 1 or 2 holds but 3 or 4 does not, the component helps through coupling but not where the mechanism grid says; the class pattern is then reported without a mechanism reading.

## Limits known in advance

- These are T2's components as built. The audit found that B's scalar is 75% predictable from band power and follows the persistence indicator (F2), and that A's row normalization discards the magnitude that distinguishes sustained from transient coupling (F3). On that evidence the audit expects B to be close to B-ctrl. Predictions 2 and 4 state the claim under test, not that expectation. The redefined components of the audit's revised plan are not tested here.
- The test set is not fresh. T2's pattern on it is known (SPSW, EYEM and PLED recall up, GPED unchanged). Predictions 3 and 4 follow the mechanism grid, not that pattern; prediction 3 disagrees with it for GPED.
- One training run per arm at seed 2. The frozen design makes every arm start as T0, so the paired intervals cover test sampling for a difference caused only by the addition. They do not cover the randomness of the add-on's own training (batch order, dropout, augmentation).
- A trains the whole of `scale_proj`, so the 0.25 s tokens can be remixed too. A-ctrl has the same freedom, so A against A-ctrl isolates the 5 s phase-amplitude alignment; A against T0 does not.
- T0 is its validation-best state from epoch 3 of 20. The add-on trains further on the same train split; a gain from that alone appears in the controls as well.
- A-ctrl: for a strictly periodic slow rhythm a shift in time keeps the size of the 5 s moment and only turns its angle. The offsets depend on the batch position, so they are fixed for the unshuffled validation and test loaders at batch size 32 and vary between epochs in training.
- The learning rate is chosen on A and B, not on their controls.
- Class is not mechanism (audit F6): predictions 3 and 4 are stated on classes because the grid's per-window indicators exist only for the test split and were built on it.

## Compute

Torch only; host 145 is not used. One GPU, 4 CPUs per job; memory and time from a 20-step smoke run (measured memory plus margin, about 1.5 times the measured run time). Account `torch_pr_637_general` on `l40s_public`, with an identical twin under `torch_pr_637_tandon_priority` on the partition its `sbatch --test-only` probe accepts. The twins share a job name and an atomic start lock (`mkdir <run_dir>/.started`): the first to start records its job, cancels the other and runs; the other exits without touching outputs. Each arm runs once. Budget 20 GPU hours.

## Deliverables

`frozen-addon-20261215.md` and `.json` in this directory, a card in `docs/3-experiments.md`, a line in `docs/5-progress.md`, and the five final runs in `experiments/runs.csv`. The manuscript is not changed.

## Addendum: recipe fixed from the pilot (2026-12-15, before any final arm started)

No test number of any arm exists at this point. Smoke, step-0 check and pilot ran on Torch (`torch_pr_637_general`, L40S), source `b1dda15`.

Step-0 check (job 26588440, arms A and B, first 256 test windows): maximum absolute logit difference against T0 0.0; T0 rebuilt against its recorded test scores 0.0. It is repeated for the five final configs; the final arms start only if it passes.

B-ctrl constants (512 train windows): coupling scalar mean 0.3162, standard deviation 0.0535; band-power statistic mean 0.7253, standard deviation 0.3439; Pearson correlation of the two 0.077. `alignment_affine: [0.155677208498833, 0.20333536480814374]`.

Pilot, validation kappa (T0 at the start: 0.6108 in all four runs, equal to T0's recorded value):

| Run | Job | Epoch 1 | 2 | 3 | 4 | 5 | Best |
|---|---|---:|---:|---:|---:|---:|---:|
| A, 1e-3 | 26588788 | 0.6023 | 0.6058 | 0.5811 | 0.5873 | 0.5860 | 0.6058 (epoch 2) |
| A, 1e-4 | 26588790 | 0.6019 | 0.5958 | 0.6012 | 0.5938 | 0.6034 | 0.6034 (epoch 5) |
| B, 1e-3 | 26588793 | 0.6066 | 0.6020 | 0.5982 | 0.5984 | 0.5984 | 0.6066 (epoch 1) |
| B, 1e-4 | 26588795 | 0.6089 | 0.6073 | 0.6059 | 0.6059 | 0.6059 | 0.6089 (epoch 1) |

By the rule above: A and A-ctrl use 1e-3 and 5 epochs; B and B-ctrl use 1e-4 and 5 epochs; A+B uses 1e-4 and 5 epochs.

Noted before the final arms: in the pilot neither addition raised validation kappa above T0's 0.6108. The final arms and the test evaluation proceed as planned; the predictions are unchanged.

Final configs: `configs/model/tuev-addon-{long,long-shift,align,align-power,both}.yaml`. Sizes from the smoke run (jobs 26588441 and 26588442: 0.247 and 0.243 s per step, peak GPU memory 8.8 and 8.6 GB, resident memory 12.2 and 12.7 GB): 20 GB and 1:20 per final arm.
