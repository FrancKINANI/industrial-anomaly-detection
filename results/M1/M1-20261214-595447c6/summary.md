# M1 HOG/LBP — exploratory

- Method: local HOG/LBP + One-Class SVM (HOG+LBP, 2404 dims, nu=0.05)
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): 0.5886 ± 0.5762
- Q95 candidate threshold: 1.6742
- Pixel threshold candidate (median Q0.995): -0.6849
- Latency: 850.2 ms/image (median), fit 266.7 s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are low-resolution interpolations from a 7x7 grid.
