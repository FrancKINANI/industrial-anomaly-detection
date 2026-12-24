# M1 PatchCore-lite (ResNet18) — exploratory

- Method: PatchCore-lite (ResNet18)
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): 0.0586 ± 0.0122
- Q95 candidate threshold: 0.0686
- Pixel threshold candidate (median Q0.995): 0.0428
- Latency: 209.2 ms/image (median), fit 363.9 s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are interpolations from the patch grid; they are not pixel-accurate segmentations.
