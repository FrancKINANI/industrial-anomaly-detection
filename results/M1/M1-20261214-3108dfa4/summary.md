# M1 local HOG/LBP + One-Class SVM — final sealed evaluation

- Method: local HOG/LBP + One-Class SVM
- Dataset: MVTec AD `bottle` (`real_dataset`), official test split, seeded 20260110.
- Image AUROC 0.940 (95% CI 0.872–0.984), AP 0.980.
- At tau_img=4.2587: recall 0.778, precision 0.961, F1 0.860, false alarms 2/20.
- Pixel AUROC 0.753, AP 0.153, Dice 0.184 at tau_pix.
- Normal-test false-positive area: median 0.04% of the image.

Recall per defect type (tau_img): broken_large 20/20, broken_small 16/22, contamination 13/21

Limit: one category, 83 test images (63 defects); intervals are wide. Pixel metrics are dominated by the background and do not prove boundary accuracy. Score maps are interpolations, not segmentations.
