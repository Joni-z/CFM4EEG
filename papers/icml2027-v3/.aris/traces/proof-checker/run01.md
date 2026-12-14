# Reviewer trace: proof-checker

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a3b96348ad934a011
- saved: 2026-12-14T19:15:43.524424Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

Proposition 1 is correct as stated and its proof is sound; the problems are one unconditional sentence in the main text and several notation clashes.

**What is correct**

- **Part (i):** the factor |u_jk|/max(|u_jk|, ε) lies in [0,1] and equals 1 exactly when |u_jk| ≥ ε. The bound, the equality case, the SO(2) reading and the attenuation for |u_jk| < ε (including u_jk = 0 and j = 0) all hold.
- **L_p equivariance** (lines 803–806): (c + is)(L r + i L m) = cLr − sLm + i(sLr + cLm) matches the expansion, and it needs only real, linear, bias-free L_p and δ_i constant over the patch.
- **Moment linearity:** with A_j (hence Ā_j) fixed on W_p, Z'_ij = e^{iδ_i} Z_ij. This still holds where A_i < ε_a, because the argument never uses |p_i| = 1.
- **Weights and branch:** |Z'_ij| = |Z_ij| gives D'_j = D_j, so the non-fallback branch is preserved and α_ij is unchanged. η'_ij = e^{−iδ_i} η_ij holds for |Z_ij| > ε_z, = ε_z, < ε_z and = 0.
- **Conclusion:** the term-by-term cancellation gives u'_j = u_j, and h_j is a function of (q_j, u_j) only, so it is invariant regardless of the ε guard.

**Boundary counterexample attempts (none breaks the statement)**

- **j = 0:** u_0 is equivariant, not invariant; the statement excludes it and the proof says so.
- **Fallback row (D_j ≤ ε_z, including equality):** not invariant; excluded.
- **|Z_ij| exactly ε_z:** max returns ε_z before and after; fine.
- **Time-varying δ_i(t), or a shift on only part of W_p:** Z_ij no longer scales by a single phase, so invariance fails. Both are excluded by "constant" and "applied across W_p".
- **Patch a strict subset of W_p (L_pac > L):** fine, because the shift covers the whole window and so the patch.

**Issues**

No FATAL, CRITICAL or MAJOR issues.

MINOR

1. **Line 376 overclaims.** "preserves the norm of each coordinate pair" is unconditional, but (i) proves only a bound, with equality when |u_jk| ≥ ε. Fix: "preserves the norm of each coordinate pair whenever |u_jk| ≥ ε (and never increases it)". The proposition title has the same lean; "Coordinate norm bound" would match.
2. **Lines 379 and 384, scope of (ii).** The invariance is for intermediate features p_i with A_j and q_j held fixed. Only the last lines of the proof say that a change to broadband EEG moves several bands at once. Fix: add to the statement "as a property of the map (A_j, {p_i}_{i<j}, q_j) ↦ h_j", and "in exact arithmetic" after "exact properties", since float32 rounding can flip the branch when D_j ≈ ε_z.
3. **Line 373, eq:rotation.** |u_j| and the max are elementwise over k, but this is never stated, and |u_j| could be read as a vector norm. Fix: add "with modulus, max and division taken coordinatewise".
4. **Symbol i.** It is both band index and imaginary unit in the same expressions (e^{iδ_i}, "i L_p(Im p_i)", Σ_{i<j}). Fix: use \mathrm{i} for the imaginary unit throughout.
5. **Symbol p.** It is the window index (W_p, Z^{(p)}), the patch ("p ⊂ W_p"), the phase signal p_i(t) and the embedding **p**_i. "Patch p ⊂ W_p" is ill-formed when L_pac > L, since several patches share one window. Fix: index patches by m and windows by n(m), and write "patch P_m ⊆ W_{n(m)}". Use ⊆, since the default L_pac = L gives equality.
6. **Lines 356–367.** The superscript (p) on Z_ij, D_j, α, η and u_j is dropped silently. Fix: add "we suppress the window index".
7. **Line 354.** L_p(e^{iδ} p_i) applies a real map to a complex argument without definition. Fix: define L_p^C(r + i m) = L_p r + i L_p m, and say δ is constant over the patch.
8. **Line 325.** b is both the band index and a learnable width parameter (|b|). Line 356 says "strictly lower bands" although band ordering is not enforced. Fix: rename the width parameter, and say "lower-indexed bands".
9. **Line 815.** The closing remarks are terse fragments. Fix: label them "Remarks (scope)" outside the proof body.

File: /Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v3/main.tex (statement lines 378–385, proof lines 794–816). No files were edited.

Overall verdict: PASS
