# Measured PAC rotation on the native CBraMod stem

Compare two scratch TUEV seed-0 runs on the same H100. Both use the original CBraMod PatchEmbedding with ACPE, its 200→128 adapter, one token row, the two-axis encoder and the mean classifier. The sole experimental switch applies a measured complex rotation to the adapter output. The historical native score, test κ 0.738096, was obtained on an RTX 6000 Ada and serves as a reference. The same-H100 identity run supplies the experimental control. [Historical result and audit](/tmp/cfm-host-audit/report.md)

## Forward operation

1. In the swap builder, before replacing the reference frontend, copy its scratch-initialized 16 Sinc kernels (201 taps, 0.5–75 Hz range) and the first real 50-tap phase projection kernel into buffers. Both arms receive identical buffers. The builder already constructs that reference frontend. Copying its coefficients consumes zero random draws and requires zero checkpoint weights. Keep the native stem and adapter initializers exactly as recorded. [Original builder](/Users/mr.z/.codex/tmp/cfft-cbramod-tokenizer-20261021/runtime/paclock_bench/models/foundation/cbramod_tokenizer_twoaxis.py)
2. Feed the same augmented 16 × 1,000 EEG to the native stem and the fixed measurement branch. Compute Hilbert phase and envelope over the full segment. Use CfFT's existing `patch_pac_vector` on its original 20 nonoverlapping 50-sample windows with patch centering and divisor 100. Project source unit phase with the fixed 50-tap kernel, shared across bands and across real and imaginary parts. Extract the existing measured-alignment calculation as a helper shared with the CfFT path. For each target j and quarter q it combines lower-band projected phases with normalized incoming magnitudes and conjugate edge directions. Preserve the original tiny-denominator fallback, the root's own-phase rule and the final modulus clamp. This produces one complex factor u per electrode, quarter and target, equal to the first complex component of the original measured reference at the same initialization. [Rotation and local moment](/Users/mr.z/Projects/CFM4EEG/cfm-operator/paclock_bench/models/paclock/frontend/triaxial.py)
3. Split each 128-wide CBraMod adapter output into 64 adjacent complex pairs. Assign pair `16*q + j` to quarter q = 0…3 of its native 200-sample patch and target band j = 0…15. Multiply each pair by its matching u in the measured arm. The identity arm passes the same token through and computes the same fixed factors for a matched measurement cost. Flatten back to 128, then apply the existing positional encodings and encoder. Each sample still has 16 × 1 × 5 = **80 tokens**. The pair assignment is fixed before seeing labels.

## Configuration, capacity and selection

Use the recorded seed-0 config with the same accepted TUEV arrays at the Torch path. In both configs, `model=cbramod_tokenizer_twoaxis`, `freq_mixer=none` and `space_over_bands=true`. The new mode belongs to this swap builder. The inherited `pac_token_mode=measured` already appears in the original config and is inactive in its native forward. [Historical config](/Users/mr.z/.codex/tmp/cfft-cbramod-tokenizer-20261021/runtime/configs/tuev_cbramod_tokenizer_twoaxis_s0.yaml)

```diff
-name: tuev-cbramod_stem_identity_h100
+name: tuev-cbramod_stem_pac_h100
 model_kwargs:
-  cbramod_stem_rotation: identity
+  cbramod_stem_rotation: measured
```

Both arms retain **1,291,134 total and 1,290,934 trainable parameters**. The 16 × 201 FIR coefficients and 50 phase coefficients add 3,266 buffer values and zero parameters. The existing frozen 200-value mask embedding accounts for the total/trainable difference. The PAC measurement remains at its scratch settings throughout training. [Parameter audit](/tmp/cfm-host-audit/report.md)

Verify the manifest SHA-256 `5fd1f6a4162aecc165a53a9de38832f5e9c81e02c2e201704ee41032c184f661` and the six accepted split array hashes. Train on 68,445 windows, select by full-validation κ on 15,487, and evaluate the selected checkpoint once on 29,421. Retain batch 32, 20 epochs, AdamW 1e−4, weight decay 0.05, cosine decay, smoothing 0.1, clip 1 and the five historical input augmentations. Use one source release, environment, sampler order and post-construction CPU/CUDA RNG state in both arms. Report paired κ and balanced accuracy with the selected epoch. [Cohort and recipe](/tmp/cfm-host-audit/report.md)

## Cost and interpretation

Budget **0.6–1.6 GPU-hours per arm, 1.2–3.2 GPU-hours for the seed pair on one H100**, excluding queue time. This is an engineering estimate. The historical native run completed 42,780 training steps and validation/test in 1,091 s on an RTX 6000 Ada. A planning allowance of 40–110 ms per training step with frozen FIR, FFT and complex moment computation, plus 20% for evaluation and I/O, gives 0.57–1.57 h. The H100 step time has not been measured. Before a full run, time 100 warmed-up real-data steps, measure validation throughput and peak memory, and replace this allowance with the projected time. [Timing receipt](/Users/mr.z/Projects/CFM4EEG/cfm-operator/.local/workspace/maintenance/cbramod-tokenizer-review-20261022/EXPERIMENT-20261021-CBRAMOD-TOKENIZER.md)

Before training, compare every shared state tensor and the identity-arm logits with the archived builder under the same environment. On a fixed batch compare u with reference component zero for all bands and quarters. Setting every factor to 1 must recover native logits exactly. Check finite values on flat channels, check the near-zero clamp frequency, and verify strict reload and finite gradients through the native stem and adapter.

The CBraMod latent coordinates have no intrinsic band or quarter labels. A result tests this particular assignment and a frozen PAC rule. The root rotates with its own phase, and the measured rule also contains source-phase projection, so a gain would support the full rotation rule. A single seed leaves variation across initializations unresolved. This design has no submitted training job.
