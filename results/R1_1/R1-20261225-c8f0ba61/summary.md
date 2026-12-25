# R1.1-M1 hog-lbp — robustness diagnostic

- Protocol version: `1.1`.
- Data: `synth-bottle-robust-v1.1` (`synthetic_dataset` perturbations of MVTec `real_dataset` train/good normals; synthetic exact masks).
- Not a sealed M1 test result; the official test split and masks were never read.
- Conditions: clean, dark, uneven_light, low_contrast, gaussian_noise, blur, combined; M1 treatments: none, illum_norm, median3.
- Clean-trained bank vs augmented bank (84 perturbed fit copies added); fit counts: 167 vs 251.

| Condition | Clean image AUROC | Augmented image AUROC | Delta | Clean pixel AUROC | Augmented pixel AUROC |
|---|---|---|---|---|---|
| clean | 0.5842 | 0.6003 | +0.0162 | 0.7432 | 0.6966 |
| dark | 0.6003 | 0.5876 | -0.0128 | 0.8036 | 0.7608 |
| uneven_light | 0.4906 | 0.4966 | +0.0060 | 0.5059 | 0.4931 |
| low_contrast | 0.5672 | 0.5808 | +0.0136 | 0.7809 | 0.7465 |
| gaussian_noise | 0.4388 | 0.3895 | -0.0493 | 0.4528 | 0.4852 |
| blur | 0.6207 | 0.6224 | +0.0017 | 0.5934 | 0.5466 |
| combined | 0.5816 | 0.5238 | -0.0578 | 0.5140 | 0.5396 |

Pixel AUROC pooled over 42 synthetic defect images with exact masks; no normal images in the pixel pool.

Dataset size (`synth-bottle-robust-v1.1`, `synthetic_dataset`): fit_augmented=84, eval_normal=98, eval_defect=294, total_images=476, masks=294; 770 PNG files; eval bases=14.

Image AUROC by condition and test-time treatment (raw vs treatment; M1 pixel treatments):

| Condition | clean none | clean illum_norm | clean median3 | augmented none | augmented illum_norm | augmented median3 |
|---|---|---|---|---|---|---|
| clean | 0.5842 | 0.5060 | 0.5995 | 0.6003 | 0.5672 | 0.6097 |
| dark | 0.6003 | 0.4983 | 0.6003 | 0.5876 | 0.4983 | 0.5910 |
| uneven_light | 0.4906 | 0.4881 | 0.4949 | 0.4966 | 0.5000 | 0.5077 |
| low_contrast | 0.5672 | 0.4864 | 0.5408 | 0.5808 | 0.4413 | 0.5595 |
| gaussian_noise | 0.4388 | 0.3622 | 0.3163 | 0.3895 | 0.3520 | 0.3095 |
| blur | 0.6207 | 0.5204 | 0.6148 | 0.6224 | 0.5085 | 0.6259 |
| combined | 0.5816 | 0.7449 | 0.5629 | 0.5238 | 0.7619 | 0.5170 |
