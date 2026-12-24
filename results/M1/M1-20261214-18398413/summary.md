# M1 HOG/LBP — exploratory

- Method: local HOG/LBP + One-Class SVM (+LBP, 640 dims, nu=0.1)
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): 5.5079 ± 3.9521
- Q95 candidate threshold: 13.7260
- Pixel threshold candidate (median Q0.995): 0.4587
- Latency: 572.8 ms/image (median), fit 114.7 s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are low-resolution interpolations from a 7x7 grid.
