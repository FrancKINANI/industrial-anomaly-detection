# M2-E1 — segmentation quality on synthetic geometric set

- Data: `synthetic_dataset` `synth-seg-geom-v1` (n = 100, 512x512, exact known boundaries, seed 20260113).
- SLIC parameters: K~300, m=10, 10 iterations; N2 merged at frozen lambda_ref = 6.0718.
- N1: ASA 0.9999 (95% CI 0.9998-1.0000), UE 0.0011, compactness 0.4362.
- N2: ASA 0.9999 (95% CI 0.9998-1.0000), UE 0.0011, compactness 0.4345.

Limit: quality of segmentation on known geometric GT only; no ASA/UE claim on MVTec images.
