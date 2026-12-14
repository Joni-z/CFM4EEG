# Proof check, run 02: final text of `main.tex`

Scope: `papers/icml2027-v4/main.tex` only (no other file read). Zero-context audit of
Proposition 1 and its proof, the sentences after eq. (rotation), subsection
`sec:morph-ops` with appendix `app:morph-ops`, and the illustration figure
`fig:nesting-morphology`. Pending operator results are not treated as findings.

**Verdict: WARN.** No FATAL or CRITICAL issue. Two MAJOR wording issues, six MINOR.
Every displayed equation, bound and proof step is correct.

Numerical checks were run with python3 (numpy/scipy); scripts were scratch files and
are not kept in the repository. Numbers quoted below come from those runs.

---

## 1. Proposition 1 and its proof: correct

**(i) Norm bound and preservation.** From eq. (rotation),
`|h_jk|^2 = |q_jk|^2 |u_jk|^2 / max(|u_jk|, eps)^2`. The ratio lies in [0, 1], and
equals 1 exactly when `|u_jk| >= eps`, including the guard equality `|u_jk| = eps`
(max returns eps, ratio 1). The statement "equality whenever `|u_jk| >= eps`" is
therefore right, and is correctly not stated as "if and only if" (equality also holds
trivially when `q_jk = 0`). The SO(2) reading, the attenuation factor `|u|/eps < 1`
below the guard, vanishing at `u = 0`, and the corner at `|u| = eps` are all right.
The statement covers the root band (`u_0 = p_0`) and the fallback branch, since it
only uses eq. (rotation).

**(ii) Source-phase reference invariance.** Checked step by step:

- `L_p` real, linear, bias-free applied to real and imaginary parts gives
  `p_i' = e^{i delta_i} p_i` in C^K. Correct.
- `Z_ij' = e^{i delta_i} Z_ij` with `A_j` (hence its patch mean) fixed. Correct.
- `|Z_ij'| = |Z_ij|`, so `D_j' = D_j`, the branch `D_j > eps_z` is preserved,
  `alpha_ij' = alpha_ij`, and `max(|Z'|, eps_z) = max(|Z|, eps_z)`.
- `eta_ij' = e^{-i delta_i} eta_ij` holds for every edge, including sub-guard edges
  `|Z_ij| <= eps_z` and `Z_ij = 0`. Correct.
- Term-by-term cancellation gives `u_j' = u_j`; `h_j` is invariant for fixed `q_j`.

Boundary cases:

- Root band: excluded by `j > 0`; the proof's remark `u_0' = e^{i delta_0} p_0` is right.
- Fallback branch: excluded by `D_j > eps_z`; the unaligned average is not invariant
  (counterexample: one source, `u_j = p_0` maps to `e^{i delta} p_0`). The proof says so.
- Guard equality `D_j = eps_z`: falls in the fallback branch in both eq. (reference)
  and the proof, consistently; the strict inequality is preserved by the shift.
- Closing remarks (rephasing the target band preserves `A_j` and `u_j` but changes
  `w_j = L_w(x_j)`; the statement concerns intermediate features) are right.

No counterexample to either part was found.

Issue 1.1 (MINOR, notation). "on a patch `p \subset \cW_p`" uses `p` both as the
patch index and as a set, and the patch equals the window since `L_pac = L`.
Replacement in the proposition: "For any non-root band `j > 0` outside fallback
(`D_j > \epsilon_z`) on patch `\cW_p`, holding ..."; in the proof: "Fix a target band
`j > 0` and a patch `\cW_p` with `D_j > \epsilon_z`."

---

## 2. Sentences after eq. (rotation)

**What is exact.** `eta_ij p_i(t) = e^{i(phi_i(t) - arg Z_ij)}` (times
`|Z_ij| / max(|Z_ij|, eps_z)`, which is 1 above the guard), so "re-references each
lower band's phase to its preferred coupling phase" is accurate. The exact coherence
statement is `sum_t (A_j(t) - Abar_j) eta_ij p_i(t) = c_Z L |Z_ij| >= 0` for every `i`:
after re-referencing, each lower band's envelope-weighted mean phasor is real and
nonnegative.

**Issue 2.1 (MINOR, needs qualification).** "so lower bands add coherently in `u_j`
when they are aligned at the event" overstates two things. (a) No alignment of raw
phases across bands is needed: by Proposition 1(ii), independent offsets `delta_i`
leave `u_j` unchanged, so bands with arbitrary mutual phase offsets add exactly as
coherently. What is needed is that each lower band is locked to band `j`'s envelope.
(b) The coherence is in the envelope-weighted time average before projection, not
coordinate by coordinate in `u_j = sum alpha_ij eta_ij L_p(p_i)`: away from the
envelope peak, bands of different frequency rotate at different rates.

Replacement: "The conjugate factor `\eta_{ij}` re-references each lower band's phase
to its preferred coupling phase, so the re-referenced phases of all lower bands locked
to band `j`'s envelope agree where that envelope concentrates and add coherently
there; ..."

**Issue 2.2 (MINOR, needs qualification).** "By Proposition 1(ii) the reference does
not depend on the preferred phases themselves" is an accurate reading in this sense:
a constant shift of source band `i` moves `arg Z_ij` by `delta_i` and leaves `u_j`
fixed, so `u_j` is a function of `|Z_ij|` and of the re-referenced phase series
`p_i e^{-i arg Z_ij}` only; any pattern of preferred phases is reachable without
changing `u_j`. It is not true unconditionally: it fails in the fallback branch
(`D_j <= eps_z`) and at the root, and the preferred phases cannot be varied with the
phase series held fixed.

Replacement: "By \cref{prop:invariance}(ii), outside the fallback branch the reference
is unchanged when any lower band's phase, and with it its preferred phase
`\arg Z_{ij}`, is shifted by a constant: the values `\arg Z_{ij}` do not enter `\vu_j`."

The same qualifier applies to the opening of `sec:morph-ops`. Replacement: "Outside
the fallback branch, the core's reference is invariant to constant shifts of the
preferred phases `\arg Z_{ij}` (\cref{prop:invariance}); phase concordance writes ..."
The rest of that sentence is right: `arg c_ij = arg Z_ij` whenever `Z_ij != 0`
(positive rescaling), and `c_ij` maps to `e^{i delta_i} c_ij` under the shift, so
concordance does carry what the reference discards.

---

## 3. `sec:morph-ops` and `app:morph-ops`

### Correct

- **Bound `|c_ij| <= 1`.** `c_Z` cancels against eq. (local-moment):
  `c_ij = [L^{-1} sum (A_j - Abar_j) p_i] / max(sigma_j, eps_a)`. Cauchy-Schwarz gives
  `<= sigma_j * rms(p_i) / max(sigma_j, eps_a)`, `|p_i| = A_i / max(A_i, eps_a) <= 1`,
  and `sigma_j / max(sigma_j, eps_a) <= 1`. The population (1/L) standard deviation is
  the right one; with the sample (1/(L-1)) one the bound would still hold but not be
  tight. The bound is attained (two-level envelope with antipodal phase gives
  `|c| = 1.000`); 20,000 random trials including flat and sub-guard channels never
  exceeded it.
- **`|R(tau)| <= 1`** by the triangle inequality; trivially true for zero-padded terms.
- **Counts.** 120 = 16*15/2 pairs; `tau_max = 10` patches = 2.5 s.
- **`arg R`** is exactly the circular mean of `arg c_ij^(p) - arg c_ij^(p+tau)` with
  weights `|c_ij^(p)||c_ij^(p+tau)|`, and `|R|` is invariant to a common offset.
  "Large only when both patches carry strong coupling and the patterns agree up to a
  common offset" is right as a necessary condition
  (`|R| <= rms|c^(p)| * rms|c^(p+tau)|`).
- **"Integer lags adjacent to `kT/0.25 s`".** For a patch containing a discharge at
  offset `s` in [0, 0.25), the k-th repeat falls at lag `floor((s + kT)/0.25)`, which
  is `floor` or `ceil` of `kT/0.25` (exactly `kT/0.25` when that is an integer).
  Enumerated for T = 0.3, 0.6, 0.7, 1.0, 1.3 s: no violation.
- **"Graded".** `R` is continuous in the coefficients; non-identical cycles lower it
  without zeroing it.
- **Window-edge handling.** Main text ("zero past window edges") and appendix
  (`p + tau >= P` set to zero, no wraparound) agree.
- **Repetition control.** `R_mag = (1/120) sum |c||c'|` keeps per-pair strength
  recurrence, removes the phase pattern and the offset, and satisfies `R_mag >= |R|`.
- **Magnitude-only concordance variant.** Keeps every modulus, removes every phase,
  same parameter count.

### Issue 3.1 (MAJOR, false as a general statement): what `arg c_ij` is

"`arg c_ij` is the lower-index phase where band `j`'s envelope concentrates" and "the
arguments record the lower-index phases at the event" hold only for source bands that
complete about one cycle or more within the 0.25 s patch (roughly >= 4 Hz). Because
the envelope is mean-subtracted, an envelope concentrated at `t*` gives
`arg c_ij = arg( p_i(t*) - mean_t p_i(t) )`. For a full-cycle source the mean phasor
is near zero and this is `phi_i(t*)`. For a sub-cycle source it is not: in the
small-arc limit it is `phi_i(t*) + 90 deg` when the event is late in the patch and
`phi_i(t*) - 90 deg` when early.

Numerical check (Gaussian envelope bump, sigma 15 ms, 20 positions, 8 starting phases),
maximum `|arg c - phi_i(t*)|`:

| source frequency | 0.5 Hz | 1 Hz | 2 Hz | 3 Hz | 4 Hz | 6 Hz | 8 Hz | 12 Hz |
|---|---|---|---|---|---|---|---|---|
| max error (deg) | 77 | 65 | 40 | 18 | 1.5 | 14 | 2.4 | 1.8 |

With 16 bands log-spaced over 0.5-75 Hz, roughly the six lowest source bands are below
4 Hz. For those pairs the argument encodes the event's position within the patch
relative to the slow phase ramp, and `|c_ij|` is small (0.01-0.29 at 0.5-1 Hz against
0.3-0.55 at >= 3 Hz).

Replacement for the two sentences: "... `|c_{ij}^{(p)}|` is a patch locking value of
higher-index band `j`'s envelope to lower-index band `i`'s phase (lower/higher initial
frequency), and `\arg c_{ij}^{(p)}` is the direction of the mean lower-band phasor
weighted by band `j`'s excess envelope; for a lower band completing at least about one
cycle in the patch (above roughly 4 Hz) this is the phase at which the envelope
concentrates, and for slower bands it also depends on where the event falls in the
patch. At a sharp event, higher-index envelopes peak together, so for these lower
bands the arguments record their phases at the event, the cross-band phase pattern
defining its shape."

Consequence for repetition: a discharge recurring at a different position within its
patch reproduces the pattern only for pairs whose source completes about a cycle in
the patch; the slowest sources can contribute with opposite sign. Replacement:
"A discharge repeating with period `T > 0.25`\,s raises `|R^{(p)}(\tau)|`, for patches
containing a discharge, at the integer lags adjacent to `kT/0.25\,\mathrm{s}` up to
`\tau_{\max}`, through the pairs whose lower band completes about a cycle within the
patch."

### Issue 3.2 (MAJOR, needs qualification): the phase-scrambled concordance control

"keeping every modulus ... while removing the cross-band phase pattern" is literally
true of the vector fed to `M`, but the control removes more than the phase pattern.
With phases redrawn at every forward pass, `E[M c~] = 0` for every input, so the
moduli are no longer linearly readable; they survive only in the variance of an
injected noise term, which is also present at evaluation. Simulation (K = 64, 20,000
draws): `max |E[M c~]| = 0.011` against an rms of `0.579` for a single draw and
`0.576` for the magnitude-only input `M|c|`.

So "concordance minus scrambled" (the Delta row of the table) confounds three things:
phase pattern, linear access to coupling strength, and injected noise. The appendix
uses exactly this argument to reject scrambling for repetition ("would bury recurrence
of strength in phase noise"), so the two control descriptions are inconsistent. The
magnitude-only variant is the control that isolates the phase pattern, but it is not
defined in `app:morph-ops` and has no table row.

Replacement in the appendix, item (i): "... (phases are redrawn at every forward
pass), keeping every modulus `|c_{ij}^{(p)}|` and the exact parameter count of `M` and
`\boldsymbol{\gamma}_j` while removing the cross-band phase pattern. Because the
redrawn phases make the injected term zero-mean, this control also removes linear
access to the moduli and adds noise; the magnitude-only variant, which feeds
`|c_{ij}^{(p)}|` through the same `M` and `\boldsymbol{\gamma}_j`, keeps the moduli
readable and removes only the phases, and the phase-pattern effect is read as
concordance minus magnitude-only."

Matching changes: add a "magnitude only" row under "+ concordance" in the table, and
in the table caption replace "$\Delta$ is operator minus control" with "$\Delta$ is
operator minus its phase-free control (magnitude-only for concordance)".

### Issue 3.3 (MINOR): relation to arm T2

`(1/120) sum |c_ij| = c_Z * (1/120) sum |Z_ij| / max(sigma_j, eps_a)`. The T2 paragraph
defines its scalar as "the mean over all 120 band pairs of `|Z_ij|` divided by the
temporal standard deviation of `A_j`", per electrode and patch. The identity holds up
to `c_Z = 100` only if that standard deviation is the population one over the same
0.25 s patch, with the same guard and the division taken per pair. The T2 text does not
say so (a sample standard deviation differs by sqrt(50/49); a window-level one is a
different quantity).

Replacement: "Up to the fixed scale `c_Z`, the mean modulus
`\frac{1}{120}\sum_{i<j}|c_{ij}^{(p)}|` of `\mathbf{c}^{(p)}` is the broadband-alignment
scalar of arm T2 in \cref{new:tab:select}, whose temporal standard deviation is the
population standard deviation of `A_j` over the same patch."

Also note the name collision: the "broadband alignment" indicator of the
source-and-mechanism appendix (summed unit phasors of elevated sub-bands, thresholds
1.2 and 0.6) is a different quantity from this scalar.

---

## 4. Illustration figure `fig:nesting-morphology`

Computed from the exact tikz expressions (10 s at 2 kHz, 20 slow cycles).

- **Amplitudes and phases.** The 12 amplitudes equal `1/sqrt(k)` to 5e-5; the 12 phases
  in (c) equal `-36 k^2 mod 360` degrees exactly, i.e. `theta_k = -pi k^2 / 5`. The
  slow band in (c), `cos(720x - 36)`, is the k = 1 component. The dashed envelopes are
  the exact moduli of harmonics 8-12 (difference from the numerical Hilbert envelope
  7.5e-14).
- **(b) and (c) have the same power spectrum: TRUE.** Maximum difference 2.9e-16
  against a peak of 0.25.
- **(a) and (b) both show a fast envelope locked to the slow phase: TRUE.** Preferred
  slow phase 0.0 deg in both. Tort MI 0.104 (a) and 0.118 (b); normalized mean-vector
  length 0.71 and 0.55. (b) has one dominant envelope peak (1.59) per slow cycle plus
  three side lobes (0.32-0.41).
- **(c), "the spike disappears": TRUE.** Peak 5.61 in (b) against 2.77 in (c); crest
  factor 4.50 against 2.54; (c) shows several peaks of similar size (2.77, 2.53, 1.64,
  1.46) and a trough of -3.16.
- **(c), "the fast envelope flattens into several comparable peaks per slow cycle":
  TRUE.** Four peaks per cycle of height 0.72, 0.97, 0.82, 0.91; minimum 0.19;
  coefficient of variation 0.29 against 0.90 in (b).
- **Body text, "band power cannot distinguish them, whereas the complex coupling
  coefficient can": TRUE.** Raw mean-vector length falls about threefold (envelope
  fundamental 0.523 to 0.173), Tort MI about eightfold (0.118 to 0.014), and the
  preferred phase moves from 0 to -54 deg.

Issue 4.1 (MINOR). "Same" in the title sentence and in "share the same phase-locked
envelope signature" is exact for the preferred phase and approximate for strength
(MI 0.104 against 0.118). Replacement for the caption title: "Nesting and morphology
produce the same kind of coupling signature, ...". Optional.

Issue 4.2 (MINOR). In panel (a) the top signal contains the fast component with factor
0.5, while the bottom panel draws the fast band and its envelope without it (twice the
amplitude actually present). Either multiply the two lower (a) curves by 0.5 or add to
the caption: "(fast band and envelope in (a) drawn at twice their amplitude in the
signal)".

Observation, not an error: over a whole slow cycle the standard-deviation-normalized
modulus that `sec:morph-ops` uses separates (b) from (c) only weakly (0.55 against
0.44); the separation is in the raw moment, the MI and the argument. The paper makes no
contrary claim.

---

## Issue list

| # | Severity | Location | Issue |
|---|---|---|---|
| 3.1 | MAJOR | `sec:morph-ops`, shape-code and repetition paragraphs | `arg c_ij` is the phase at the event only for sources with about one cycle or more per patch |
| 3.2 | MAJOR | `app:morph-ops` control (i), table Delta row | Scrambled control also removes linear access to moduli and adds noise; magnitude-only is the clean control |
| 2.1 | MINOR | after eq. (rotation) | "add coherently when aligned at the event" needs the envelope-locked wording |
| 2.2 | MINOR | after eq. (rotation); opening of `sec:morph-ops` | invariance holds outside fallback and for constant shifts |
| 3.3 | MINOR | `app:morph-ops`, relation to T2 | identity needs the same patch population standard deviation |
| 1.1 | MINOR | Proposition 1(ii) and proof | "`p \subset \cW_p`" notation |
| 4.1 | MINOR | figure caption | "same" is approximate for strength |
| 4.2 | MINOR | figure panel (a) | fast band drawn at twice its amplitude in the signal |

No FATAL, no CRITICAL.
