# R1.1-M1 patchcore-lite — robustness diagnostic

- Protocol version: `1.1`.
- Data: `synth-bottle-robust-v1.1` (`synthetic_dataset` perturbations of MVTec `real_dataset` train/good normals; synthetic exact masks).
- Not a sealed M1 test result; the official test split and masks were never read.
- Conditions: clean, dark, uneven_light, low_contrast, gaussian_noise, blur, combined; M1 treatments: none, illum_norm, median3.
- Clean-trained bank vs augmented bank (84 perturbed fit copies added); fit counts: 167 vs 251.

| Condition | Clean image AUROC | Augmented image AUROC | Delta | Clean pixel AUROC | Augmented pixel AUROC |
|---|---|---|---|---|---|
| clean | 0.7976 | 0.8231 | +0.0255 | 0.9733 | 0.9644 |
| dark | 0.7117 | 0.7925 | +0.0808 | 0.8807 | 0.9663 |
| uneven_light | 0.6548 | 0.7900 | +0.1352 | 0.8219 | 0.9647 |
| low_contrast | 0.6981 | 0.7389 | +0.0408 | 0.8873 | 0.9583 |
| gaussian_noise | 0.8214 | 0.7993 | -0.0221 | 0.9485 | 0.9597 |
| blur | 0.7874 | 0.8197 | +0.0323 | 0.9719 | 0.9626 |
| combined | 0.5952 | 0.8095 | +0.2143 | 0.8556 | 0.9636 |

Pixel AUROC pooled over 42 synthetic defect images with exact masks; no normal images in the pixel pool.

Dataset size (`synth-bottle-robust-v1.1`, `synthetic_dataset`): fit_augmented=84, eval_normal=98, eval_defect=294, total_images=476, masks=294; 770 PNG files; eval bases=14.

Image AUROC by condition and test-time treatment (raw vs treatment; M1 pixel treatments):

| Condition | clean none | clean illum_norm | clean median3 | augmented none | augmented illum_norm | augmented median3 |
|---|---|---|---|---|---|---|
| clean | 0.7976 | 0.6097 | 0.7840 | 0.8231 | 0.6250 | 0.7959 |
| dark | 0.7117 | 0.6054 | 0.7100 | 0.7925 | 0.6063 | 0.7704 |
| uneven_light | 0.6548 | 0.5969 | 0.6522 | 0.7900 | 0.6012 | 0.7500 |
| low_contrast | 0.6981 | 0.6122 | 0.7032 | 0.7389 | 0.6216 | 0.7449 |
| gaussian_noise | 0.8214 | 0.5646 | 0.7585 | 0.7993 | 0.6259 | 0.8350 |
| blur | 0.7874 | 0.6344 | 0.7874 | 0.8197 | 0.6446 | 0.8189 |
| combined | 0.5952 | 0.5170 | 0.5680 | 0.8095 | 0.6701 | 0.7908 |
