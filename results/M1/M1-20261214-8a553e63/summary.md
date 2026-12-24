# M1 PatchCore-lite (ResNet18) — final sealed evaluation

- Method: PatchCore-lite (ResNet18)
- Dataset: MVTec AD `bottle` (`real_dataset`), official test split, seeded 20260110.
- Image AUROC 1.000 (95% CI 1.000–1.000), AP 1.000.
- At tau_img=0.0686: recall 1.000, precision 0.969, F1 0.984, false alarms 2/20.
- Pixel AUROC 0.979, AP 0.658, Dice 0.379 at tau_pix.
- Normal-test false-positive area: median 0.56% of the image.

Recall per defect type (tau_img): broken_large 20/20, broken_small 22/22, contamination 21/21

Limit: one category, 83 test images (63 defects); intervals are wide. Pixel metrics are dominated by the background and do not prove boundary accuracy. Score maps are interpolations, not segmentations.
