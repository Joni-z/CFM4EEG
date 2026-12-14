# Kill argument: adjudication

Adjudicated against `main.tex` as it stands (line numbers refer to it). Table and figure numbers follow the memo's PDF numbering, which I checked against the source order of the floats: all 31 table references and the appendix letters in the memo are correct. `main.pdf` was not opened; the numbering was reconstructed from the source.

Scope applied: single runs, seed counts, missing Limitations or hardware prose, `[pending: ...]` placeholders and T2 being appendix-only are not counted. Fixes are limited to correcting a false statement, narrowing a claim, making an inference explicit, or pointing to evidence already in the paper.

## Summary table

| # | Label | Verdict | Severity | Attack factually accurate? |
|---|-------|---------|----------|----------------------------|
| 1 | Headline mechanism is a residual row | partially_answered | major | Yes; framing "fails its own test" overstated |
| 2 | "0.1% nested" measures a threshold | partially_answered | minor | Quotes yes; inference partly a misreading |
| 3 | "Diagnostic signal band power discards" | partially_answered | major | Cells yes; "unsupported" is wrong |
| 4 | Core is invariant to what Principle 1 keeps | partially_answered | major | Yes |
| 5 | Principles 2-4 versus their evidence | partially_answered | minor | Cells yes; "contradicts" is a misreading; omits S2 |
| 6 | Model does not use PAC specifically | answered_by_current_text | - | Cells yes; attacks a claim the paper does not make |
| 7 | Benchmarks not attributable to coupling | answered_by_current_text | - | Cells yes; attacks a claim the paper does not make |

Counts: answered_by_current_text 2, partially_answered 5, still_unresolved 0.

Overall verdict: **WARN** (three points partially answered at major; none unresolved at critical).

---

## Point 1. Headline mechanism

**Verdict:** partially_answered. **Severity:** major.

**Attack accuracy.** All quotes and cells check: Table 23 pathological row is N 0.2 / W 6.5 / T 9.9 / unassigned 83.5; non-brain unassigned 67.4; PLED W 1.1, unassigned 92.9; Table 25 locking 77.1 / 11.5 / 7.3 / 4.1; Table 26 PLED T 0.581 [0.427, 0.725]; l. 1823 quote exact. The mapping of "waveform-driven PAC" to the W and T rows is fair, because the abstract itself defines it as "from sharp edges and non-sinusoidal waves without nesting". "Fails the paper's own test" is too strong: the grid was a preregistered measurement, not a pass/fail test of morphology, and the paper reports the outcome as it fell.

**What the current text already answers.**
- The paper says why real discharges miss the W row: l. 338, "Panel (b) is an idealized limit; real discharges vary across cycles ($77.1\%$ of coupled pathological $\delta$--$\beta$ units on TUEV are not carrier-locked), hence only $6.5\%$ of them ($4.9\%$ of all coupled units) enter the waveform row."
- It names the residual as a class the synthetic set lacked: l. 288, "Pathological units, $83.5\%$ outside the three rows (a class the synthetic set did not contain), are consistent with sustained, repeated broadband complexes varying cycle to cycle."
- It gives positive post hoc evidence for that reading: l. 288, "persistence is $55.9\%$ sustained, $33.7\%$ intermediate, and $10.4\%$ brief (median nine slow cycles), $59.8\%$ have high broadband alignment, and $77.1\%$ are not carrier-locked".
- Sec. 3.2-3.3 and the conclusion keep the hedge "consistent with".

**What is not answered.**
1. l. 344 states the reading as fact: "Given that clinical scalp-EEG PAC reflects discharge morphology". Nothing in Sec. 3 supports more than "consistent with", and only for TUEV $\delta$--$\beta$.
2. The abstract's inference is not coherent as written: two of the "three known mechanisms" (non-sinusoidal waveform, sharp transient) are themselves morphology, so "fit none of the three ... consistent with morphology" reads as a non sequitur. The actual support is the post hoc profile, which the abstract does not mention.
3. The paper never says why the unassigned row means something different for pathological units than for non-brain units (67.4% unassigned). The answer is already in Table 25 (non-brain: 12.2% sustained, median three slow cycles; normal: 2.1%, median two; pathological: 55.9%, median nine) but the inference is not drawn.
4. l. 336 states majority shares as universal: "coupled pathological units are sustained, broadband-aligned, and not carrier-locked" (55.9%, 59.8%, 77.1%).

**Smallest admissible fixes.**
- l. 344, replace "Given that clinical scalp-EEG PAC reflects discharge morphology (\cref{sec:what-coupling})" with "Given that TUEV $\delta$--$\beta$ PAC is consistent with discharge morphology rather than nesting (\cref{sec:what-coupling})".
- Abstract, replace "and $83.5\%$ of coupled pathological units fit none of the three known mechanisms (nested rhythm, non-sinusoidal waveform, sharp transient), consistent with morphology." with "and $83.5\%$ of coupled pathological units fall outside the three synthetic rows (nested rhythm, exactly repeated waveform, isolated transient); they are mostly sustained, broadband-aligned and not carrier-locked, the profile of repeated complexes that vary from cycle to cycle."
- l. 288, after "varying cycle to cycle." add "This profile is specific to the pathological source: $55.9\%$ of its coupled units are sustained (median nine slow cycles), against $12.2\%$ of non-brain (median three) and $2.1\%$ of normal units (median two; \cref{new:tab:app-origins-posthoc})."
- l. 336, replace "coupled pathological units are sustained, broadband-aligned, and not carrier-locked" with "coupled pathological units are mostly sustained ($55.9\%$), broadband-aligned ($59.8\%$), and not carrier-locked ($77.1\%$)".

---

## Point 2. "0.1% nested"

**Verdict:** partially_answered. **Severity:** minor.

**Attack accuracy.** Quotes and cells are correct: l. 1613 (thresholds from synthetic signals only), the N rule at l. 1610, 0.3% low alignment (Table 25), N precision 0.65 / 0.55 with 97 and 61 W units in the N column (Table 22), Table 27 N columns, and the 75th-percentile gate giving 1.1% N (l. 1772). The conclusion "measures a threshold" is partly a misreading. The thresholds were frozen on a calibration split before evaluation, and the $\delta$--$\beta$ N row recovered synthetic nesting with recall 0.90 at SNR 0-20 dB, so the row is able to fire. The 0.3% low-alignment share is a measured property of TUEV units, reported in the main text, and not something the rule imposes. The memo also presents the failure on the other two pairs as hidden; the paper states it and restricts the claim because of it.

**What the current text already answers.**
- Restriction to the validated pair: l. 282, "separated the synthetic classes only for $\delta$--$\beta$ (assigned accuracy $0.96$, nested recall $0.90$, waveform recall $0.63$, misses unassigned; coupled noise enters nested, an upper bound), so mechanism rows report $\delta$--$\beta$."
- The row can detect nesting: l. 1772, "Nested coupling is essentially absent ($0.1\%$ of coupled units), although N was recovered with recall $0.90$ on synthetic signals."
- N is an upper bound: l. 1613, "Coupled noise is assigned to N in every pair, so N occupancy is an upper bound on nested coupling."
- Operational wording: l. 336, "gated $\delta$--$\beta$ PAC almost never meets the nested criteria ($0.1\%$)."
- Gate sensitivity is reported (1.1% at the 75th percentile), still rare, and the Fig. 1 caption states the gate and the 53.6% of MI below it.
- Abstract and conclusion scope the number to "$\delta$--$\beta$" and "On TUEV".

**What is not answered.** Two sentences generalise from TUEV $\delta$--$\beta$ to scalp EEG at large: l. 94, "Scalp-EEG PAC is thus consistent with cross-band phase alignment at sharp, repeated events rather than nested rhythms", and l. 336, "Measured PAC in clinical scalp EEG is therefore consistent with ...". The transfer of synthetic thresholds to real nesting is what the pending ISRUC contrast (Sec. 6.4) addresses; that placeholder is out of scope here.

**Smallest admissible fixes.**
- l. 94, replace "Scalp-EEG PAC is thus consistent with" with "TUEV $\delta$--$\beta$ PAC is thus consistent with".
- l. 336, replace "Measured PAC in clinical scalp EEG is therefore consistent with" with "Measured $\delta$--$\beta$ PAC on TUEV is therefore consistent with".

---

## Point 3. "Diagnostic signal that band power discards"

**Verdict:** partially_answered. **Severity:** major.

**Attack accuracy.** Cells are correct: Table 21 SPSW PAC 0.767, frequency 0.965, increment +0.001 [-0.007, +0.007]; Table 31 TUEV cross-frequency -0.0069; Table 20 SPSW 1.20 [1.10, 1.67]; Table 23 SPSW 165 coupled units, 1.8%; Table 26 pathological 0.857 with no coupled channel. The word "unsupported" is wrong. The claim concerns band power, and the paper's test against band power is positive and resolved. The memo is also selective on SPSW recall: it cites seed 0 (rotation 0.042, identity 0.143, Table 29) and omits seed 2 in the same table (rotation 0.210, identity 0.048).

**What the current text already answers.**
- Against band power: l. 120, "Added to 30 band-power features (six summaries across five bands), PAC lifts $\kappa$ from $0.374$ to $0.476$ ($+0.102$, $[0.097, 0.108]$) ... while Gaussian controls add nothing".
- Against the richer spectral family: l. 285, "PAC reaches AUC $0.909$ for pathological vs.\ BCKG ($+0.018$ over 96 frequency summaries at $0.951$)"; Table 21 gives GPED +0.021 [+0.009, +0.036] and PLED +0.024 [+0.011, +0.039].
- The intro already scopes the support: l. 94, "Measurement on TUEV (...) supports this for periodic discharges."
- The -0.0069 is in the main text (l. 120) and distinguished from the held-out test at l. 2444.
- The SPSW null is stated in the appendix: l. 1607, "Adding PAC raises AUC with an interval excluding zero for GPED, PLED and EYEM, and not for SPSW or ARTF."

**What is not answered.**
1. l. 358 contradicts Table 21: "Coupling thus carries label information where events are defined by shape". SPSW is the class defined by shape alone and its increment is +0.001 with an interval spanning zero.
2. The abstract states the premise as an established conclusion ("so coupling produced by shape is diagnostic signal that band power discards") for epileptiform discharges generally, whereas the intro (l. 92) correctly words it as an expectation ("should therefore be").
3. The main text reports only the pooled pathological increment (+0.018); the per-class split that locates it in GPED and PLED sits in the appendix.

**Smallest admissible fixes.**
- l. 358, replace "Coupling thus carries label information where events are defined by shape;" with "Coupling thus carries label information beyond spectral summaries for periodic discharges (GPED $+0.021$, PLED $+0.024$ AUC over 96 frequency summaries; SPSW $+0.001$; \cref{new:tab:app-origins-auc});".
- Abstract, replace "so coupling produced by shape is diagnostic signal that band power discards." with "so coupling produced by shape should be diagnostic signal that band power discards."
- Conclusion (l. 700), replace "This shape coupling carries diagnostic label information band power discards." with "For periodic discharges this coupling carries diagnostic label information band power discards."

---

## Point 4. Principle 1 versus the core

**Verdict:** partially_answered. **Severity:** major.

**Attack accuracy.** Accurate. l. 468, l. 484 and l. 492 are quoted exactly; Table 1 Block B is 0.6736 / 0.6421 / 0.6608 / 0.7041 (+0.0305); l. 406 says every main-text Couplet result uses the core. The observation that +0.0315 (PAC minus AAC) is read as support while +0.0305 (additive minus rotation) goes unread is correct as to magnitudes; only the former has a paired interval in the paper.

**What the current text already answers.**
- The paper states the invariance itself, twice: l. 468, "By \cref{prop:invariance}(ii) the reference does not depend on the preferred phases themselves", and l. 484, "The core's reference is invariant to the preferred phases $\arg Z_{ij}$ (\cref{prop:invariance}); phase concordance writes their full pattern over pairs into the token".
- It reports the additive result in the main text and Table 1.
- Block A shows that the angles matter for the core: magnitude only 0.6618 (-0.0516), own-band phase 0.6005 (-0.1128).

**What is not answered.** The Principle 1 paragraph does not connect these facts, and one sentence in it is inaccurate. l. 392: "Complex coefficients carry the information under either use: added to the tokens with $4{,}096$ weights ($0.7041$ in Block B) or as the alignment reference with none." Used as the alignment reference, the coefficients' arguments cancel by Proposition 1(ii), so the pattern that l. 492 calls "the cross-band phase pattern defining its shape" does not reach the token. The two uses therefore do not carry the same information, and the +0.0305 for the additive form is the paper's own evidence for that difference. Stating this makes Principle 1, the core and the concordance operator one argument instead of an apparent contradiction.

**Smallest admissible fix.** l. 392, replace the final sentence ("Complex coefficients carry the information under either use: added to the tokens with $4{,}096$ weights ($0.7041$ in Block B) or as the alignment reference with none.") with:

"The two uses keep different parts of the coefficient. As the alignment reference, with no weights, the core keeps each lower band's phase relative to its preferred phase and is invariant to the preferred phases themselves (\cref{prop:invariance}). Added to the tokens with $4{,}096$ weights, the coefficients also pass the preferred-phase pattern and score $0.7041$ in Block B ($+0.0305$ over rotation); phase concordance (\cref{sec:morph-ops}) writes this pattern into the token."

---

## Point 5. Principles 2-4

**Verdict:** partially_answered. **Severity:** minor.

**Attack accuracy.** Cells are correct (Table 8 clean $\delta$--$\beta$ AUC 0.526, 0 dB 0.485; oracle recovery figures; Table 15 0.6932 vs 0.6964; T1 and T3 intervals). "Contradicts its evidence" misreads Principle 2: the 0.526 is detection of synthetic nesting against an independent-envelope null, the regime the paper argues TUEV coupling is not in, and the main text already sets the 5 s model's advantage on it beside the unchanged $\kappa$. The memo omits the one resolved result under Principle 4: S2 lowers clean AUC-PR by 0.023 [-0.044, -0.003]. The remark that Principle 4 cites near-background non-brain coupling while non-brain is 67.4% unassigned is the residual-row issue of Point 1, fixed there.

**What the current text already answers.**
- Principle 2: l. 395, "a separate single-window $5$\,s model, better on synthetic nesting (clean AUC $0.909$--$0.994$ at $5$\,s vs.\ $0.525$--$0.723$ at $0.25$\,s; \cref{tab:design-study}), leaves $\kappa$ unchanged ($0.6964$ vs.\ $0.6932$), so a $0.25$\,s moment suffices on TUEV. Coupled pathological units persist over a median of nine slow cycles, consistent with repeated complexes; repetition is a relation between patches (\cref{sec:morph-ops})." The claim is "suffices", which is what the evidence shows, and the nine cycles are assigned to the repetition operator.
- Principle 3: l. 398 words the result as "adds nothing resolvable ($-0.004$ $[-0.033, 0.028]$)", alongside the measured alignment shares.
- Principle 4: l. 401 gives T3 with its interval and the resolved S2 result.
- l. 364 states why the principles are tested inside the model.

**What is not answered.** Principles 3 and 4 list evidence without drawing the conclusion, so "Four principles follow" (abstract) and "each is tested inside the model" (l. 358) read as claims of positive support where the evidence is that the simpler choice is not beaten. Principle 2 draws this inference ("suffices"); 3 and 4 do not.

**Smallest admissible fixes.**
- l. 398, replace "adds nothing resolvable ($-0.004$ $[-0.033, 0.028]$)." with "adds nothing resolvable ($-0.004$ $[-0.033, 0.028]$), so the core keeps the magnitude-weighted sum over all lower bands without learned selection."
- l. 401, replace "lowers clean AUC-PR by $0.023$ $[-0.044, -0.003]$ (arm S2)." with "lowers clean AUC-PR by $0.023$ $[-0.044, -0.003]$ (arm S2), so the core uses no source gate."

---

## Point 6. PAC-specific use by the model

**Verdict:** answered_by_current_text.

**Attack accuracy.** Cells are correct (Table 11 0.6932 / 0.4629 / 0.4711; tokenizer 0.6924 / 0.6921; -0.087 [-0.108, -0.058]; within-class $R^2$; Table 12; Table 14; Table 10 interventions; Table 29). The headline attacks a claim the paper does not make. Nowhere does the text say the model relies on the whole-epoch PAC summary specifically; the main text says the opposite.

**Passages that answer it.**
- l. 355-356: "The encoder recovers the summary without rotation. Identity reaches TUEV $\kappa = 0.6991$ at seed 2 (vs.\ $0.7134$ rotated); at the validation-selected encoder layer, rotation minus identity PAC $\Delta R^2$ is $-0.029$ $[-0.107, +0.056]$ (seed 0) and $-0.087$ $[-0.108, -0.058]$ (seed 2".
- l. 358: "a strong encoder recovers the whole-epoch summary on its own."
- l. 350: "As a property of the linear readout of whole-epoch summaries, the coupling summary distinguishes classes; within an event class it varies little that a linear probe can read."
- l. 676: "Task-trained tokenizers carry the pooled statistic ($0.393$--$0.458$), whereas released pretrained LaBraM and CBraMod tokenizers carry little before and after fine-tuning." The comparison in the intro is made to released pretrained tokenizers only, which matches Table 12.
- l. 681 labels the swaps "(out-of-distribution inference swaps)" and limits the conclusion to "the model's dependence is on the patch-level tensor of the individual window."
- The erasure result is reported with its shuffled control at l. 1110, and no main-text claim rests on it.
- "Raises token PAC readout" is the preregistered H1 against identity, met in both seeds (l. 673: $+0.156$ $[0.053, 0.242]$, $+0.142$ $[0.083, 0.190]$).

No fix required. Optional precision, not needed for the verdict: abstract "raises token PAC readout" could read "raises token PAC readout over its identity control".

---

## Point 7. Benchmarks and attribution

**Verdict:** answered_by_current_text.

**Attack accuracy.** Cells are correct (Table 10 0.689 / 0.738 / 0.862 vs 0.640 / 0.713 / 0.851; Table 18 native and BIOT rows; Table 15 IIIC; Table 19; Table 3). The memo is selective: it cites the BIOT CHB-MIT loss (-0.1645) and omits the BIOT TUEV (+0.2012) and IIIC (+0.1175) gains in the same table. It attacks an attribution the paper does not make: Sec. 6.3 is titled "Parameter-Compact and Competitive" and claims scores, not that coupling causes them. The statement about IIIC class definitions comes from outside the paper and was not checked; the paper makes no claim that depends on it.

**Passages that answer it.**
- l. 353: rotation minus identity is "negative on IIIC ($-0.0266$ $\kappa$) and enriched CHB-MIT ($-0.0599$ seed 0, $-0.0266$ seed 2)."
- l. 356: "Identity reaches TUEV $\kappa = 0.6991$ at seed 2 (vs.\ $0.7134$ rotated)", which itself shows the headline is not owed to rotation.
- l. 358: "writing it into tokens explicitly helps on some tasks and not others".
- l. 1077 and l. 1559 report the CBraMod-stem result (0.7381) and state "the frontend, row embedding, parameter count and token grid ($5{,}120$ to $80$) change together."
- l. 686 claims only "above every compared pretrained $\kappa$ (CSBrain $0.6833$) and wF1 (REVE-Base $0.8451$)", which Table 3 bears out; balanced accuracy and TUAB are shown in the table with the best values in bold.

No fix required.

---

## Counts

- answered_by_current_text: 2 (points 6, 7)
- partially_answered: 5 (points 1, 3, 4 at major; points 2, 5 at minor)
- still_unresolved: 0

## Net assessment

The memo's numbers are accurate throughout, but points 6 and 7 attack claims the paper does not make, and points 2, 3 and 5 overstate what their evidence shows. What survives is a set of sentence-level overreaches: the morphology reading is stated as fact at l. 344 and loosely argued in the abstract, one sentence at l. 358 is contradicted by the paper's own SPSW row, and the Principle 1 paragraph says the two uses of the coefficients carry the same information when Proposition 1 shows they do not. Each is repaired by narrowing or by spelling out an inference from evidence already in the paper, and no new experiment or disclaimer is needed.

## Top action items

1. l. 392 (Point 4): replace the last sentence of Principle 1 so that it separates what the alignment reference keeps from what the additive form and concordance add.
2. l. 344 and abstract (Point 1): reduce "reflects discharge morphology" to "is consistent with"; rest the abstract's morphology reading on the post hoc profile instead of on failing three rows.
3. l. 288 (Point 1): add the source contrast from Table 25 that makes the pathological unassigned profile specific.
4. l. 358, abstract and l. 700 (Point 3): scope the label-information claim to periodic discharges and cite the per-class increments.
5. l. 94 and l. 336 (Point 2): scope the nesting conclusion to TUEV $\delta$--$\beta$.
6. l. 398 and l. 401 (Point 5): state the design conclusion each of Principles 3 and 4 draws.

## Overall verdict

**WARN.** No point is still_unresolved; three are partially_answered at major (1, 3, 4).
