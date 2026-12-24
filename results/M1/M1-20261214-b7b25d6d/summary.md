# M1 Frozen ResNet18 + 1-NN patch bank — final sealed evaluation

- Method: Frozen ResNet18 + 1-NN patch bank
- Dataset: MVTec AD `bottle` (`real_dataset`), official test split, seeded 20260110.
- Image AUROC 1.000 (95% CI 1.000–1.000), AP 1.000.
- At tau_img=0.0815: recall 1.000, precision 0.984, F1 0.992, false alarms 1/20.
- Pixel AUROC 0.980, AP 0.674, Dice 0.399 at tau_pix.
- Normal-test false-positive area: median 1.27% of the image.

Recall per defect type (tau_img): broken_large 20/20, broken_small 22/22, contamination 21/21

Limit: one category, 83 test images (63 defects); intervals are wide. Pixel metrics are dominated by the background and do not prove boundary accuracy. Score maps are interpolations, not segmentations.
