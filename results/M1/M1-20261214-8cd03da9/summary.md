# M1 HOG/LBP — exploratory

- Method: local HOG/LBP + One-Class SVM (HOG, 1764 dims, nu=0.1)
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): 1.5770 ± 1.0975
- Q95 candidate threshold: 3.4022
- Pixel threshold candidate (median Q0.995): -1.0377
- Latency: 276.6 ms/image (median), fit 54.6 s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are low-resolution interpolations from a 7x7 grid.
