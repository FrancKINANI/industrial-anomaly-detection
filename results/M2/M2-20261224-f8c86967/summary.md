# M2-E3 — region score and localization

- Base images: `real_dataset` (MVTec train/good); synthetic defects and exact masks: `synthetic_dataset`.
- Localization is measured on synthetic defects, not on MVTec defects.
- Fit: 167 normal images; normal validation: 42 images; synthetic defects: 126.
- Frozen lambda_ref = 6.0718; tau_N3 = 1.171326 (Q0.95 of N2 region scores on normal validation, calibrated before opening synthetic masks).
- Pixel AUROC/AP N1 (superpixel): 0.9326 / 0.3785
- Pixel AUROC/AP N2 (merged): 0.7852 / 0.3115
- N2 proposals (IoU >= 0.5): precision 0.0546, recall 0.1032, 13/126 images detected, 238 proposals.
- Per-image N2 AUROC mean 0.6529 (95% CI 0.6110-0.6981).
- Per-image N1 AUROC mean 0.9049 (95% CI 0.8820-0.9253).
- Per-type pixel AUROC/AP: scratch N1 0.8583/0.0176 vs N2 0.5838/0.0003, blob N1 0.9801/0.1214 vs N2 0.7080/0.0241, tint N1 0.9310/0.5052 vs N2 0.7922/0.3669.
- N2 proposals per type (IoU >= 0.5): scratch recall 0.0000 precision 0.0000, blob recall 0.0000 precision 0.0000, tint recall 0.3095 precision 0.1171.
- Largest fusion losses (N2 - N1 per-image AUROC): scratch/071.png 0.966 -> 0.078, scratch/004.png 0.972 -> 0.132.
- Image diagnostic (max N2 region score) AUROC normal-val vs synthetic defect: 0.6699 (diagnostic only).
- Size relation: defect mask median 410 px (Q25 128, Q75 3600) vs N2 region median 7504 px; 0.897 of defects are smaller than their image's median N2 region.

Limit: synthetic defects only; pixel AUROC is dominated by background; N2 maps are staircases.
