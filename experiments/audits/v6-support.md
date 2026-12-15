# TUEV sample support in the frozen analyses

This post hoc count audit uses the original [mechanism grid](tuev-mechanism-grid-20261214.json), [source attribution](tuev-source-attribution-20261213.json), [paired contrasts](v6-bridge.json) and [profiles](v6-cluster.json). [Aggregate counts and digests](v6-support.json) accompany the [script](../../scripts/experiments/v6_support.py). All labels and fitted results are retained. No models, probes, profiles or intervals were refitted.

## What the denominators count

Waveform identity is exact SHA-256 equality of the complete ordered 16-channel signal array, irrespective of annotation. A distinct pair is one such waveform and channel index. Multiple channels can belong to one waveform. Different waveforms can share a recording or subject.

| δ–β gate | Gated annotation–channels | Distinct pairs | N annotation–channels | N distinct pairs | N distinct waveforms | Gated annotation–channels with fewer than four cycles |
|---|---:|---:|---:|---:|---:|---:|
| q90 | 52,202 | 5,246 | 72 | 7 | 7 | 10,858 |
| q75 | 106,142 | 12,806 | 1,178 | 195 | 174 | 20,999 |

All q90 N assignments occur under GPED annotations. No q90 window assigns at least half of its gated MI to N. The 91 W, 2,142 T, 6,090 unassigned and 21,098 below-gate annotations represent 23, 172, 1,032 and 2,016 distinct waveforms. The carrier statistic requires four complete cycles. W also requires a Rayleigh statistic of at least 4.6, which needs at least five cycles because resultant length is bounded by one.

In the three archived profiles, the carrier value is imputed in 519/1,382 A, 130/2,472 B and 0/1,392 C pairs. These profile counts come from the existing fit. Their total of 649 agrees with the direct count of distinct q90 pairs with fewer than four cycles.

## Dependence and donor support

* Of 3,243 waveforms, 1,336 occur in multiple historical contiguous blocks of 368 annotations. Those waveforms account for 19,972 rows. Assigning all copies to the first occurrence’s block in the paired analysis moves 11,890 rows, leaving 77 occupied blocks. The two largest of the 27 GPED blocks contribute 886 and 877 gated rows. The two largest of the 22 PLED blocks contribute 189 and 153. Resampling is conditional on the available blocks and trained checkpoints.
* Across the five contiguous test-set folds, 84 waveforms with 1,513 annotations span folds. For the all-window pathological-versus-background cross-fit the overlap is 75 waveforms with 1,456 of 26,888 rows. These descriptive cross-fits cannot establish generalization to unseen waveforms. The counts concern within-test cross-fitting only.
* Each frozen swap takes the preceding annotation in a permuted batch with circular wraparound. Both model seeds share each donor order. Of 29,421 assignments, the unrestricted swap retains the same label in 14,124 cases. Donor and recipient signal arrays are identical in 13 unrestricted and 68 same-class assignments. Each recipient receives a different annotation row. These counts describe the recorded swaps.

## Replay

Run from the repository root with Python 3.11+ and NumPy. Use a new output file. The original private caches under `.local/workspace/maintenance/op-source-attribution-20261213` and `op-mechanism-grid-20261214` must be present, including the archived frontend, swap receipts and logits.

```sh
python3 scripts/experiments/v6_support.py --out /tmp/tuev-v6-support-replay.json
cmp /tmp/tuev-v6-support-replay.json experiments/audits/v6-support.json
```

Python 3.12.4 and NumPy 2.5.1 produced identical aggregate JSON on two passes. Checks cover input digests, duplicate indicators, both gates’ class-wise occupancy, q90 window assignments, block support and all four donor order digests. The JSON contains no individual signals, row indices or subject identifiers.
