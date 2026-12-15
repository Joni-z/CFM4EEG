# S1 supplement · Keeping identical TUEV waveforms in the same resampling block

**Exploratory post hoc check.** This separate analysis followed the [frozen six-task atlas](v6-atlas.md). The original blocked analysis resampled contiguous rows. Its equal-waveform sensitivity provided a point estimate only. This check reuses the original S1 predictions and tests both weighting schemes with the [bridge analysis](v6-bridge.md) grouping. The predeclared analysis and its aggregate JSON remain unchanged.

| Weight per annotation | F κ | F+P κ | Paired Δκ [95%] | Periodic / background median MI [95%] |
|---|---:|---:|---:|---:|
| 1 | 0.4614 | 0.5294 | +0.0680 [0.0307, 0.1089] | 3.117 [1.990, 4.458] |
| 1 / total copies of the waveform | 0.4358 | 0.5160 | +0.0803 [0.0458, 0.1187] | 1.999 [1.722, 2.389] |

Adding 18 PAC columns to 96 spectral columns improved test κ under both schemes. Pooled GPED and PLED had higher δ→β MI than BCKG under both schemes, with **a smaller ratio after equal weighting of waveforms**. Test reweighting does not correct repetitions in the training sample. These results are conditional on the existing probes and do not estimate neural tokenizer gains.

## Resampling units

SHA-256 of each original 16 × 1,000 C-order signal array identified 3,243 distinct waveforms among 29,421 test annotations. The 144 waveforms with more than one class span 2,156 annotations. Retain all their labels. Under inverse multiplicity weighting, the denominator counts copies across the entire test split. Each waveform therefore has total mass one, shared among its labels. GPED+PLED contains 6,675 annotations and 1,511 distinct waveforms in 44 occupied blocks. BCKG contains 19,646 annotations and 1,176 distinct waveforms in 66 blocks. Distinct counts can overlap across labels.

Assign each annotation to the 368-row block containing the first appearance of its waveform. This changes the block of 11,890 annotations and leaves 77 occupied blocks. Sample 77 blocks with replacement for each of 10,000 paired draws (NumPy default RNG 20261215). Use the same block multiplicities in F, F+P, both label groups and both weighting schemes. Compute weighted κ and the ratio of the lower weighted medians of channel-mean MI on the pooled periodic-discharge and background groups. The reported intervals are the 2.5th and 97.5th percentiles, with all draws valid. This check controls separation of repeated waveforms across blocks. The blocks remain approximate dependence units without patient IDs.

## Repetition and checks

[Aggregate receipt](v6-atlas-coblock.json) · [standalone script](../../scripts/experiments/v6_atlas_coblock/compute.py). The source TUEV report, test labels, test signal cache, PAC values, weights and probe predictions were checked by SHA-256. Group counts matched the bridge study. Original point estimates and independently weighted row-wise estimates on the full data and 20 sampled draws agreed to within 2.3 × 10⁻¹⁴ across 131 comparisons. No fitting or prediction was repeated. Torch CPU job 26682907 finished with exit code 0 in 18 s.

Run on the original Torch S1 inputs. Here `data` is the accepted TUEV cache and `fit` is the private `results/tuev` directory containing the original S1 receipts, arrays and saved predictions. The script verifies the original report digest and writes only the new aggregate.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/experiments/v6_atlas_coblock/compute.py \
  "$data" "$fit" "$out/tuev-coblock.json"
```
