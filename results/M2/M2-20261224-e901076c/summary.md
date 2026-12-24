# M2-E4 — K-Means colour quantization ablation

- Base images: `real_dataset` (fit normals); synthetic defect pixels/masks: `synthetic_dataset`.
- Quantization ablation only: never used as a detector input.
- K-Means fit on 83500 LAB pixels (500 per fit normal image, n = 167).
- K=4: mean CIE76 error on defect pixels 16.759, median 15.559, contrast loss 12.848, inertia J(K) 3491663.0.
- K=8: mean CIE76 error on defect pixels 15.837, median 14.312, contrast loss 11.496, inertia J(K) 1703785.1.
- K=16: mean CIE76 error on defect pixels 14.394, median 12.937, contrast loss 9.919, inertia J(K) 1039814.8.
- K=32: mean CIE76 error on defect pixels 13.094, median 11.883, contrast loss 9.096, inertia J(K) 656726.8.

Limit: quantization error is measured on synthetic defect pixels against exact synthetic masks.
