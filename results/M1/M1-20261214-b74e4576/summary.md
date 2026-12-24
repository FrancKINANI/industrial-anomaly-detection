# M1 HOG/LBP — exploratory

- Method: local HOG/LBP + One-Class SVM (HOG+LBP, 2404 dims, nu=0.1)
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): 1.8814 ± 1.2074
- Q95 candidate threshold: 4.2587
- Pixel threshold candidate (median Q0.995): -0.7446
- Latency: 1211.8 ms/image (median), fit 187.8 s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are low-resolution interpolations from a 7x7 grid.
