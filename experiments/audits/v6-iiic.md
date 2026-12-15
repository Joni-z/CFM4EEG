# IIIC vote-column provenance · 2026-12-15

**LPD and GPD occupy zero-based columns 2 and 3.** The SPaRCNet authors’ code for human labels and a separate loader for the released NumPy votes agree with [the earlier analysis plan](morphology-operators-plan-20261215.md#L69). The public BDSP release page lists the six classes without specifying file column numbers.

| Python vote column and saved label | Meaning | MATLAB source column |
|---:|---|---:|
| 0 | Other | 1 |
| 1 | SZ, seizure | 2 |
| 2 | LPD, lateralized periodic discharges | 3 |
| 3 | GPD, generalized periodic discharges | 4 |
| 4 | LRDA, lateralized rhythmic delta activity | 5 |
| 5 | GRDA, generalized rhythmic delta activity | 6 |

## Primary evidence

- [Jing et al., SPaRCNet BDSP release v1.1](https://www.bdsp.io/content/bdsp-sparcnet/1.1/) ([dataset DOI](https://doi.org/10.60508/cw6j-s785), [article DOI](https://doi.org/10.1212/WNL.0000000000207127)) defines the six options and links the authors’ repository. The public description lists seizure first, which alone does not assign array indices.
- [Figure3_UMAPs.m, lines 10–31](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/code_for_figures/Figure3_UMAPs.m#L10-L31) distinguishes human `Y` from predictions `Y_hat`. For humans it moves MATLAB column 1 to the end before taking the maximum and assigns ordered names SZ, LPD, GPD, LRDA, GRDA, Other. Inverting this display permutation gives the table above. [Line 116](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/code_for_figures/Figure3_UMAPs.m#L116) separately reorders predictions.
- [Table1_Splits.m, lines 13–25](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/code_for_figures/Table1_Splits.m#L13-L25) computes human consensus codes, counts bins 0–5 and displays bins 1–5 then 0 with the same names. This independently fixes the numeric convention for human categories.

## Connection to the released file

- [The authors’ provenance note](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/DATA_SOURCE.md#L1-L23) identifies the figure inputs as derived artifacts. [Their training script](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/IIIC_train_0502.py#L374-L389) loads `*_Y2_hard.npy`. Neither supplies the conversion from `all_train_Y.npy` to the plotted matrix. [Issue 2](https://github.com/bdsp-core/IIIC-SPaRCNet/issues/2) contains speculation about class order without an author confirmation.
- The independent [PyHealth loader documentation](https://github.com/sunlabuiuc/PyHealth/blob/edb3ceb209326d3e02336f1af30ce7b5ba46d6f6/pyhealth/datasets/iiic.py#L50-L65) explicitly gives all six numeric labels and names this file. Its [file discovery](https://github.com/sunlabuiuc/PyHealth/blob/edb3ceb209326d3e02336f1af30ce7b5ba46d6f6/pyhealth/datasets/iiic.py#L483-L496) and [vote reader](https://github.com/sunlabuiuc/PyHealth/blob/edb3ceb209326d3e02336f1af30ce7b5ba46d6f6/pyhealth/datasets/iiic.py#L595-L610) take argmax over the six columns in their original order. This corroborates the file interpretation. PyHealth's selection protocol differs from ours.
- [IIIC preprocessing](../../preprocessing/iiic.py#L97-L110) reads `all_train_Y.npy`, keeps the first row per key and drops tied maxima. [Split creation](../../preprocessing/iiic.py#L128-L136) and [storage](../../preprocessing/common.py#L249-L260) preserve the winning column index. The rule accepts a unique plurality even if fewer than half the votes favor the winner.
- [The v6 class map](../../scripts/experiments/v6_atlas.py#L25-L36) places Other first and pools LPD and GPD as indices 2 and 3. [The ratio calculation](../../scripts/experiments/v6_atlas.py#L222-L237) uses class 0 as the IIIC reference. This agrees with [the class comparison in the paper](../../papers/icml2027/main.tex#L2655).

This check traced code and documentation. It involved no patient-level data and no new model runs. The file interpretation is supported by the authors’ human-label convention and the independent loader. A release-provided conversion from the NumPy votes to the authors’ plotted matrix remains unavailable in the public sources reviewed.
