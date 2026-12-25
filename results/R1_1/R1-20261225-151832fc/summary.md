# R1.1-M1 resnet-nn — robustness diagnostic

- Protocol version: `1.1`.
- Data: `synth-bottle-robust-v1.1` (`synthetic_dataset` perturbations of MVTec `real_dataset` train/good normals; synthetic exact masks).
- Not a sealed M1 test result; the official test split and masks were never read.
- Conditions: clean, dark, uneven_light, low_contrast, gaussian_noise, blur, combined; M1 treatments: none, illum_norm, median3.
- Clean-trained bank vs augmented bank (84 perturbed fit copies added); fit counts: 167 vs 251.

| Condition | Clean image AUROC | Augmented image AUROC | Delta | Clean pixel AUROC | Augmented pixel AUROC |
|---|---|---|---|---|---|
| clean | 0.7832 | 0.7645 | -0.0187 | 0.9676 | 0.9646 |
| dark | 0.7219 | 0.7594 | +0.0374 | 0.8934 | 0.9605 |
| uneven_light | 0.6590 | 0.8070 | +0.1480 | 0.8352 | 0.9760 |
| low_contrast | 0.7500 | 0.7415 | -0.0085 | 0.9003 | 0.9413 |
| gaussian_noise | 0.7738 | 0.7789 | +0.0051 | 0.9460 | 0.9532 |
| blur | 0.7704 | 0.7653 | -0.0051 | 0.9681 | 0.9653 |
| combined | 0.5867 | 0.7840 | +0.1973 | 0.8711 | 0.9592 |

Pixel AUROC pooled over 42 synthetic defect images with exact masks; no normal images in the pixel pool.

Dataset size (`synth-bottle-robust-v1.1`, `synthetic_dataset`): fit_augmented=84, eval_normal=98, eval_defect=294, total_images=476, masks=294; 770 PNG files; eval bases=14.

Image AUROC by condition and test-time treatment (raw vs treatment; M1 pixel treatments):

| Condition | clean none | clean illum_norm | clean median3 | augmented none | augmented illum_norm | augmented median3 |
|---|---|---|---|---|---|---|
| clean | 0.7832 | 0.6259 | 0.7517 | 0.7645 | 0.6250 | 0.7457 |
| dark | 0.7219 | 0.6071 | 0.7347 | 0.7594 | 0.6088 | 0.7423 |
| uneven_light | 0.6590 | 0.6207 | 0.6565 | 0.8070 | 0.6020 | 0.7747 |
| low_contrast | 0.7500 | 0.6250 | 0.7304 | 0.7415 | 0.6293 | 0.7296 |
| gaussian_noise | 0.7738 | 0.5255 | 0.7585 | 0.7789 | 0.5986 | 0.7942 |
| blur | 0.7704 | 0.6259 | 0.7704 | 0.7653 | 0.6412 | 0.7560 |
| combined | 0.5867 | 0.6105 | 0.5544 | 0.7840 | 0.6463 | 0.7602 |
