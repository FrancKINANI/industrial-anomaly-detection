# M1 Frozen ResNet18 + 1-NN patch bank — exploratory

- Method: Frozen ResNet18 + 1-NN patch bank
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): 0.0505 ± 0.0177
- Q95 candidate threshold: 0.0815
- Pixel threshold candidate (median Q0.995): 0.0337
- Latency: 696.0 ms/image (median), fit 24.5 s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are interpolations from the patch grid; they are not pixel-accurate segmentations.
