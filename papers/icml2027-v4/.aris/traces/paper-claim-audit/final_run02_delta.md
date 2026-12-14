# Paper claim audit: delta check of post-audit edits (final run 02)

Date: 2026-12-15. Scope: `papers/icml2027-v4/.aris/traces/post_audit_edits.diff` against the final `main.tex` / `references.bib` and the evidence files. Single runs, absent caveats and pending results are out of scope.

**Verdict: WARN.** No wrong number, no broken reference, no result in a placeholder. Two new sentences are inaccurate as worded (items 1 and 2); item 3 is optional.

## Problems

### 1. Abstract (line 82): "most are sustained, broadband-aligned and not carrier-locked"

Each property holds for a majority of coupled pathological units separately (55.9%, 59.8%, 77.1%; `new:tab:app-origins-posthoc`). Read as one joint profile the sentence is false: the cell sustained + not locked + high alignment is 19.0% of unassigned pathological units (`grid.rule_conditions_post_hoc.delta-beta.pathological.unassigned_top` in `tuev-mechanism-grid-20261214.json`), i.e. about 15.9% of coupled pathological units (0.190 x 0.835; the cell cannot occur in N, W or T). The largest unassigned cells are sustained / not locked / intermediate alignment (29.9%) and intermediate / not locked / high alignment (28.1%). The subject is also ambiguous: the percentages are over all 39,489 coupled pathological units, not over the 83.5% unassigned ones.

Corrected wording:

> ...fit none of the three synthetic mechanisms (nested rhythm, exactly repeated waveform, isolated transient); across coupled pathological units, $55.9\%$ are sustained, $59.8\%$ broadband-aligned and $77.1\%$ not carrier-locked, as expected of repeated complexes that vary from cycle to cycle.

Line 336 already gives the three percentages separately and is fine.

### 2. Principle 1 (line 392): "the coefficients also pass the preferred-phase pattern"

The additive arm does not rotate: `configs/model/tuev-inject-add.yaml` has `pac_token_mode: identity` with `relation_injection: add`, and `injection-controls-torch-20261205.md` states the token stays unrotated. It therefore does not keep what the rotation keeps (each lower band's phase relative to its preferred phase) and add the pattern on top; it passes the coefficients (weights and preferred phases) only. "also" is wrong, and it contradicts the preceding "keep different parts".

Corrected wording:

> Added to unrotated tokens through $4{,}096$ weights, the coefficients instead pass their moduli and the preferred-phase pattern, and score $0.7041$ in Block B ($+0.0305$ over rotation); phase concordance (\cref{sec:morph-ops}) writes this pattern into the token.

In the same paragraph, for consistency with the corrected sentences at lines 468 and 484, "is invariant to the preferred phases themselves" should read "is, outside the fallback branch, invariant to constant shifts of the preferred phases".

### 3. Optional, line 288: "This profile is specific to the pathological source"

Only persistence is specific (55.9% sustained against 12.2% and 2.1%). Broadband alignment is not: 90.7% of normal and 52.7% of non-brain coupled units have high alignment (pathological 59.8%). The sentence is true only because the profile includes "sustained". Tighter wording:

> Sustained coupling is specific to the pathological source: $55.9\%$ of its coupled units are sustained, against $12.2\%$ of non-brain and $2.1\%$ of normal units (\cref{new:tab:app-origins-posthoc}).

## Verified, no problem

Numbers
- 12.2% / 2.1% sustained (non-brain / normal), 55.9 / 33.7 / 10.4, 59.8%, 77.1%, 0.3%, 81.8%: match the post hoc table in the paper and in `tuev-mechanism-grid-20261214.md` / `.json`.
- Median nine delta cycles for pathological, two for background: `median.slow_cycles` 9.0 and 2.0. The indicator counts complete slow-phase cycles of the unit's 5 s signal (`scripts/experiments/mechanism_indicators.py::_cep`), so "their windows hold a median of nine delta cycles" is the correct description; the removed "persist over nine slow cycles" was not.
- GPED +0.021, PLED +0.024, SPSW +0.001 AUC over 96 frequency summaries, and +0.018 "for pathological versus background windows": match `tuev-source-attribution-20261213.md` and `new:tab:app-origins-auc`.
- "20 of its 26 misses are unassigned (5 fall in N, 1 in T)": delta-beta W row is 5 / 44 / 1 / 20, 70 coupled, 26 misses, recall 0.63. Matches text, caption and table. The paper is now right where the evidence prose ("the misses go to unassigned, not to another row") is loose.
- "97 of 184 and 61 of 190": rows 97+35+0+52 and 61+74+0+55. "many" is correct (53% and 32%); the old "most" was wrong for alpha-gamma.
- 35,496 of 39,489: `occupancy.delta-beta.GPED.coupled_units` and `.pathological.coupled_units`.
- 0.7041 and +0.0305: ledger records `d7b923178841e657ad2b` (0.704067) and `45f54552dcdcf8d5522b` (0.673568); difference 0.030499.
- T1 -0.004 [-0.033, 0.028], T3 +0.013 [-0.017, 0.047], S2 -0.023 [-0.044, -0.003], T0 0.6706: match `coupling-selection-20261214.md`.

Mathematics
- Re-referencing sentence (line 468): eta_ij p_i has phase phi_i - arg Z_ij, and arg Z_ij is the excess-envelope-weighted mean direction of p_i, so the re-referenced phases of locked lower bands agree near zero where band j's envelope concentrates. Correct.
- "outside the fallback branch ... the values arg Z_ij do not enter u_j": follows from Proposition (ii) with A_j fixed; the fallback and root exceptions are the ones the proof names. Correct.
- arg c_ij as "the direction of the mean lower-band phasor weighted by band j's excess envelope": exact from the definitions of Z and c. The qualification is correct: 0.25 s is one cycle at 4 Hz; for slower bands the term from the patch mean of the envelope times the mean phasor does not cancel, so the argument depends on where the event falls.
- Magnitude-only variant: same M and gamma_j, removes only the phases. Scrambled control: uniform independent phases make the added term zero-mean, so linear access to the moduli is lost. Both correct.
- Relation to arm T2: `_broadband_alignment` in `paclock_bench/models/paclock/frontend/triaxial.py` uses the population variance of A_j over the same patch (`unbiased=False`, floor 1e-6 on the standard deviation), mean over the 120 pairs. Correct.
- Repetition sentence ("for patches containing a discharge ... up to tau_max"): correct.

Placeholders, references, wording
- The new "magnitude only" row and every `\pending{...}` cell (lines 512, 523-530, 693, 696) contain no result.
- All 56 cite keys in `main.tex` exist in `references.bib`.
- Abstract through Conclusion: no "T2", "+0.032", "add-on", MI210, A100 or L40S.
- No new sentence says the tokenizer separates mechanisms or sources, that the model uses coupling diagnostically beyond dependence on each window's own tensor, or that rotation improves clinical prediction in general.
- Related-work split of the bispectrum citations and "nearly regular intervals" agree with the cited sources.
