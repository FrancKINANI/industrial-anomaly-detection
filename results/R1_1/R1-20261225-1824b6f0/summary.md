# R1.1-M2 — region model robustness diagnostic

- Protocol version: `1.1`.
- Data: `synth-bottle-robust-v1.1` (`synthetic_dataset` perturbations + synthetic exact masks); base normals from `real_dataset`.
- Not a sealed M2 test result; M1 test split and masks were never read.
- Conditions: clean, dark, uneven_light, low_contrast, gaussian_noise, blur, combined; feature treatments: raw, feature_illum_norm.
- Fit counts: clean 167 vs augmented 251.
- Calibration: `tau_N3` calibrated on 28 normal_val images disjoint from the 14 evaluation bases (`calibration_eval_disjoint: True`).

| Condition | Clean N2 pixel AUROC | Augmented N2 pixel AUROC | Delta | Clean image AUROC | Augmented image AUROC |
|---|---|---|---|---|---|
| clean | 0.7924 | 0.7895 | -0.0028 | 0.6114 | 0.6224 |
| dark | 0.5938 | 0.6962 | +0.1024 | 0.5068 | 0.5476 |
| uneven_light | 0.6552 | 0.6187 | -0.0365 | 0.5561 | 0.5425 |
| low_contrast | 0.5711 | 0.6649 | +0.0938 | 0.4133 | 0.4736 |
| gaussian_noise | 0.5717 | 0.6036 | +0.0320 | 0.5935 | 0.4439 |
| blur | 0.6903 | 0.7179 | +0.0275 | 0.5604 | 0.6752 |
| combined | 0.5118 | 0.6025 | +0.0907 | 0.5578 | 0.4864 |

Dataset size (`synth-bottle-robust-v1.1`, `synthetic_dataset`): fit_augmented=84, eval_normal=98, eval_defect=294, total_images=476, masks=294; 770 PNG files; eval bases=14.

N2 pixel AUROC by condition and feature treatment (raw vs feature_illum_norm):

| Condition | clean raw | clean feature_illum_norm | augmented raw | augmented feature_illum_norm |
|---|---|---|---|---|
| clean | 0.7924 | 0.7073 | 0.7895 | 0.7244 |
| dark | 0.5938 | 0.5949 | 0.6962 | 0.6118 |
| uneven_light | 0.6552 | 0.6154 | 0.6187 | 0.6519 |
| low_contrast | 0.5711 | 0.5319 | 0.6649 | 0.5186 |
| gaussian_noise | 0.5717 | 0.6000 | 0.6036 | 0.4584 |
| blur | 0.6903 | 0.6812 | 0.7179 | 0.7241 |
| combined | 0.5118 | 0.5384 | 0.6025 | 0.5379 |
