# Proof-checker run01 — main.tex (icml2027-v4), 2026-12-15

Scope: Proposition 1 (`prop:invariance`) and its proof (`app:impl`); `sec:morph-ops` and `app:morph-ops`; figure `fig:nesting-morphology` and its text. Pending operator results are not findings.

**Verdict: WARN.** No FATAL, CRITICAL or MAJOR issue. Eight MINOR issues: statements that are false as worded or need a qualification. All proofs and bounds are correct.

Numerical checks were run with python3/numpy (closed-form signals of the figure at 2 kHz over four slow periods; a 16-band brick-wall log-spaced filterbank at 200 Hz with 50-sample patches for the repetition checks). The T2 scalar was compared against `paclock_bench/models/paclock/frontend/triaxial.py::_broadband_alignment` at the current checkout.

---

## 1. Proposition 1 and its proof — correct

**(i) Norm bound and preservation.** `|h_jk|^2 = |q_jk|^2 |u_jk|^2 / max(|u_jk|, eps)^2` follows from eq:rotation coordinate by coordinate. The ratio `|u|/max(|u|, eps)` lies in [0, 1], which gives the bound. For `|u| >= eps` the ratio is exactly 1, including the guard equality `|u| = eps`, and multiplication by a unit complex number is a rotation of `(a, w)` in SO(2). For `|u| < eps` the factor is `|u|/eps < 1`; at `u = 0`, `h = 0`. The root band is covered because (i) makes no assumption on how `u_j` is built. No counterexample exists.

**(ii) Source-phase invariance.** Every step checks:
- `p_i' = e^{i delta_i} p_i` implies `vp_i' = e^{i delta_i} vp_i` because `L_p` is real, linear, bias-free and applied identically to real and imaginary parts. The expansion in the proof is correct.
- `Z_ij' = e^{i delta_i} Z_ij` because eq:local-moment is linear in `p_i` and `A_j`, `bar A_j` are held fixed; the shift is constant over all of `W_p`.
- `|Z_ij'| = |Z_ij|`, so `D_j' = D_j > eps_z` (branch preserved), `alpha' = alpha`, and the guard `max(|Z|, eps_z)` is unchanged. `eta' = e^{-i delta_i} eta` holds on guarded edges (`|Z| <= eps_z`, where `eta = Z^*/eps_z`) and at `Z = 0`.
- Term-by-term cancellation gives `u_j' = u_j`; `h_j` is then invariant for fixed `q_j`, including coordinates in the attenuated regime `|u_jk| < eps`.

**Boundary cases, all handled consistently by the statement.**
- Root band `j = 0`: excluded from (ii); `u_0' = e^{i delta_0} vp_0`, as the proof states.
- Fallback `D_j <= eps_z`: excluded; counterexample confirming the exclusion is needed: `j = 1`, `Z_01 = 0`, `u_1 = vp_0`, shift gives `e^{i delta_0} vp_0 != u_1`. The equality case `D_j = eps_z` is assigned to fallback in both eq:reference and the proposition (strict `>`), so there is no gap.
- Hypothesis realizability: shifting `p_i` with `A_j` and `q_j` fixed is a statement about intermediate features, and the proof says so. Rephasing the target band changes `w_j`, also stated.
- `p ⊂ W_p` is needed (content patch inside the estimation window) and is assumed.

Only cosmetic remark: "a patch `p ⊂ W_p`" uses `p` both as index and as set. Not an error.

---

## 2. Morphology operators

### 2.1 Bound `|c_ij| <= 1` — correct
`c_Z` in eq:norm-coeff cancels the `1/c_Z` in eq:local-moment, so `c_ij = L^{-1} sum (A_j - bar A_j) p_i / max(sigma_j, eps_a)`. Cauchy–Schwarz gives `|sum (A_j - bar A_j) p_i| <= (L sigma_j^2)^{1/2} (sum |p_i|^2)^{1/2}` with the population standard deviation; dividing by `L` gives `sigma_j (L^{-1} sum |p_i|^2)^{1/2} <= sigma_j`, and `sigma_j / max(sigma_j, eps_a) <= 1`. eq:norm-bound is exact. With a sample (L-1) standard deviation the bound would still hold. It is consistent with the AAC paragraph ("`|Z_ij|` bounded by `sigma_j/100`").

Notes, not errors: equality needs `p_i` real up to a constant phase (`p_i = ±e^{i phi}`) and `|A_j - bar A_j|` constant; for a phase advancing uniformly over full cycles the supremum is `1/sqrt(2)` (panel (a) gives exactly 0.707). On white noise through a 16-band log-spaced filterbank with 50-sample patches the mean `|c_ij|` is about 0.34, so the modulus has a large finite-sample floor.

**Issue 6 (MINOR).** Main text defines `sigma_j^{(p)}` as "the within-patch standard deviation"; the appendix uses the population standard deviation over `W_p`. Also "slow band `i`" and "fast band `j`" assume `i < j` orders centre frequencies, which holds at initialization only (sec:filterbank: "without enforced ordering").
Fix: "With `sigma_j^{(p)}` the population standard deviation of `A_j` over `W_p`, define" and "`arg c_ij^{(p)}` is the phase of source band `i` (the slower band at initialization) at which target band `j`'s envelope concentrates within the patch".

### 2.2 `arg c_ij` — correct as the standard reading
`arg c_ij = arg sum_t (A_j(t) - bar A_j) e^{i phi_i(t)}` is the circular mean of the source phase weighted by the envelope deviation, the usual preferred phase. The sentence is acceptable.

### 2.3 `|R(tau)| <= 1` — correct
Triangle inequality and `|c| <= 1`; zero-padded terms are zero. Also `|R| <= R_mag <= (mean|c^{(p)}|^2 mean|c^{(p+tau)}|^2)^{1/2}`, so "large only when both patches carry strong coupling" is true.

**Issue 3 (MINOR).** "agreeing phase patterns, and `arg R` is their weighted mean phase difference". `R = (1/120) sum |c||c'| e^{i(theta_ij^{(p)} - theta_ij^{(p+tau)})}`. `|R|` is large when the per-pair phase differences agree with each other, i.e. the two patterns agree up to one common offset; they need not be equal. `arg R` is the circular mean of the differences, with weights `|c^{(p)}||c^{(p+tau)}|`, and is undefined at `R = 0`.
Fix: "it is large only when both patches carry strong coupling and their phase patterns agree up to a common offset, and `arg R^{(p)}(tau)` is that offset: the circular mean of the per-pair phase differences `arg c_ij^{(p)} - arg c_ij^{(p+tau)}`, weighted by `|c_ij^{(p)}||c_ij^{(p+tau)}|`."

### 2.4 Periodic discharge and lags
**Issue 1 (MINOR).** "raises `|R(tau)|` at lags nearest `kT/0.25 s`" is false in general. Two discharges `kT` apart fall in patches whose index difference is `floor(kT/0.25)` or `ceil(kT/0.25)`, depending on where the first one sits in its patch. Counterexample: `T = 0.6 s`, first discharge 0.2 s into patch 0, next at 0.8 s in patch 3; `kT/0.25 = 2.4`, nearest lag is 2. Simulation (spike train, 16 bands, 0.25 s patches), mean `|R(tau)|` for tau = 1..10:
- `T = 0.6`: 0.019, **0.038**, **0.028**, 0.019, **0.060**, 0.020, **0.051**, **0.028**, 0.022, **0.040** (both 2 and 3; both 7 and 8).
- `T = 0.625` (2.5): lags 2 and 3 raised equally (0.029, 0.032).
- `T = 0.75`: lags 3, 6, 9 only. `T = 1.1` (4.4): lags 4 and 5.
The nearer lag receives the larger share (fraction `1 - frac(kT/0.25)` of patch pairs). Also needs `kT <= 2.5 s`; for `T <= 0.25 s` every patch holds a discharge and no lag stands out.
Fix: "A discharge repeating with period `T > 0.25 s` raises `|R^{(p)}(tau)|` at the integer lags adjacent to `kT / 0.25 s` (`kT <= 2.5 s`), most at the nearer one."

### 2.5 Controls
**Concordance, phase-scrambled.** "moduli and parameter count fixed" and "removing the cross-band phase pattern" are true.

**Issue 7 (MINOR, qualification).** Scrambling does more than remove the phase pattern. `M` is complex-linear, so with independent uniform phases `M c~` has zero mean given the moduli and `E|(M c~)_k|^2 = sum |M_k,ij|^2 |c_ij|^2`: the moduli reach the tokens only as the variance of a random vector. `Delta` (operator minus control) therefore measures phase pattern plus this noise, not phase pattern alone. The text also does not say whether phases are redrawn every forward pass and at test time.
Fix (app:morph-ops (i), append): "The phases are redrawn at every forward pass, including evaluation. Because `M` is linear, the scrambled code carries the moduli only through its second moment, `E|(M c~)_k|^2 = sum_{i<j} |M_{k,ij}|^2 |c_ij|^2`; a magnitude-only code (`c_ij -> |c_ij|`) is the control that keeps the moduli linearly available." (Adjust the first sentence to what the runs do.)

**Repetition, phase-free.** `R_mag = (1/120) sum |c||c'|` keeps strength recurrence and removes phase; `R_mag >= |R|`. True.

**Issue 2 (MINOR).** "independent per-patch phase scrambling is not used for repetition because it would destroy both strength recurrence and phase-pattern recurrence" is false as worded under either reading.
- One random phase per patch: `R -> e^{i(phi_p - phi_{p+tau})} R`, `|R|` is unchanged (verified numerically: equal to machine precision); nothing is destroyed.
- Independent phase per pair and patch: `E|R_scr|^2 = (1/120^2) sum |c|^2|c'|^2`, between 1/120 and 1 times `R_mag^2`. Strength recurrence survives, attenuated and noisy (simulation: `R_mag` 0.153, scrambled `|R|` 0.016, predicted rms 0.020, correlation with `R_mag` 0.19).
Fix: "phase scrambling drawn independently per band pair and patch is not used for repetition because it would bury strength recurrence in phase noise: `E|R|^2` falls to `(1/120^2) sum_{i<j} |c_ij^{(p)}|^2 |c_ij^{(p+tau)}|^2`, as low as `R_mag^2 / 120`."

### 2.6 Relation to arm T2
Against the verbal definition in the coupling-selection paragraph (mean over the 120 pairs of `|Z_ij|` divided by the temporal standard deviation of `A_j`), the statement is correct: `(1/120) sum |c_ij| = c_Z (1/120) sum |Z_ij| / max(sigma_j, eps_a)`, provided the "temporal standard deviation" is the population standard deviation over the same 0.25 s window with the same guard.

**Issue 4 (MINOR).** The implemented scalar (`_broadband_alignment`) is `mean_{i<j} |Z_ij| * NORM_CONST / max(sigma_j, 1e-6)` with `var(unbiased=False)` over the patch, when `normalize` is on. That already contains `c_Z`: the implemented T2 scalar equals the mean modulus of `c^{(p)}` exactly, factor 1, not `1/c_Z` of it. The verbal T2 definition and the code differ by `c_Z = 100`; I did not check the `normalize` setting of the recorded T2 run.
Fix, if the run used `normalize=True`: in the coupling-selection paragraph, "the mean over all 120 band pairs of `c_Z |Z_ij|` divided by the within-patch population standard deviation of `A_j`"; in app:morph-ops, "The mean modulus `(1/120) sum_{i<j} |c_ij^{(p)}|` of `c^{(p)}` is the broadband-alignment scalar of arm T2 in \cref{new:tab:select}."
Otherwise keep the current sentence and add "(within-patch population standard deviation, guard `eps_a`)".

---

## 3. Figure `fig:nesting-morphology`

Verified true:
- Phases in the plot code equal `-pi k^2/5` mod 360 degrees for k = 1..12 (324, 216, 36, 144, 180, 144, 36, 216, 324, 0, 324, 216). Harmonics 8–12 (16–24 Hz) and their amplitudes `1/sqrt(k)` match; the dashed curves are the exact envelopes.
- (b) and (c) have the same power spectrum (identical component amplitudes; total power 1.5516 in both). Time-averaged band power agrees over whole 0.5 s periods. Over a single 0.25 s patch the 16–24 Hz power of (c) differs by about ±10% between the two half-cycles (0.231, 0.280 vs 0.256, 0.254 for (b)); "time-averaged" covers this if read as averaged over whole periods.
- (a): envelope `(1 + cos)/2` peaks at slow phase 0; full-period `|c| = 0.707`, `arg c = 0`. (b): single envelope peak at slow phase 0 (1.59 against side lobes <= 0.40); `|c| = 0.547`, `arg c = 0`. Same signature in (a) and (b): true.
- (c): the spike disappears (peak 5.61 -> 2.77, crest factor 4.50 -> 2.54). The 16–24 Hz envelope has four comparable peaks per slow cycle (0.91, 0.72, 0.97, 0.82 at slow phases 46, 145, 243, 318 degrees); coefficient of variation 0.90 -> 0.29; mean-vector length 0.49 -> 0.13. "No longer concentrates at one slow phase" is true.
- "The complex coupling coefficient can [distinguish (b) from (c)]": true. `c_Z |Z|` is 0.261 vs 0.086 and `arg` is 0 vs -54 degrees.

**Issue 5 (MINOR, qualification).** The normalized coefficient of sec:morph-ops does not drop much on (c): `|c|` = 0.547 for (b) and 0.438 for (c), because dividing by `sigma_j` removes the modulation depth. (b) and (c) are separated by `arg c` and by the unnormalized `|Z|`, not by `|c|`. Any sentence that reads `|c_ij|` as the quantity separating the two panels would be wrong; the caption as written is fine but can be made exact.
Fix (caption end): "yet the spike disappears and the fast envelope flattens into four comparable peaks per slow cycle (coefficient of variation 0.90 to 0.29) instead of concentrating at one slow phase."

**Issue 8 (MINOR).** "Analytic signals (top)": the top row plots real closed-form signals; in this paper "analytic signal" means the Hilbert signal `z_b`. Panel (a) top uses the fast component at amplitude 0.5 while the lower panel draws it at amplitude 1.
Fix: "Closed-form signals (top) with their slow band (blue), fast band (vermilion, rescaled in (a)), and fast-band envelope (dashed) below."

---

## Issue list

| # | Severity | Location | Problem | Fix |
|---|---|---|---|---|
| 1 | MINOR | sec:morph-ops, repetition | "lags nearest kT/0.25 s" false; floor and ceil both occur | wording in 2.4 |
| 2 | MINOR | app:morph-ops (ii) | scrambling "would destroy" strength recurrence: false | wording in 2.5 |
| 3 | MINOR | sec:morph-ops, repetition | `arg R` is a weighted circular mean; patterns agree up to a common offset | wording in 2.3 |
| 4 | MINOR | app:morph-ops, T2; coupling-selection paragraph | code scalar already includes `c_Z`; factor is 1 against the implementation | wording in 2.6 |
| 5 | MINOR | fig caption (c) | normalized `|c|` stays 0.44 vs 0.55; separation is in `arg c` and `|Z|` | wording in 3 |
| 6 | MINOR | sec:morph-ops, coefficient | "standard deviation" unspecified; slow/fast assumes band ordering | wording in 2.1 |
| 7 | MINOR | sec:morph-ops / app:morph-ops (i) | scrambled control also turns moduli into noise; redraw policy unstated | wording in 2.5 |
| 8 | MINOR | fig caption | "Analytic signals" misnomer; panel (a) amplitude mismatch | wording in 3 |

Correct without change: Proposition 1 (i) and (ii) and the full proof; eq:norm-bound; `|R| <= 1`; window-edge handling; reading of `arg c_ij`; equality of power spectra of (b) and (c); envelope locking in (a) and (b); disappearance of the spike in (c).
