# M2-E2 — merge curve and stability

- Data: `real_dataset`, MVTec `bottle` train/good normal validation split (n = 42, seed 20260111).
- SLIC K~300, m=10, 10 iterations; LAB RAG; 20-value log-spaced lambda grid.
- lambda_ref = 6.0718 (rule: nearest_grid_to_pooled_median_edge_weight, pooled median edge weight 4.1592).
- N_regions: N1 mean 243.1; N2 at lambda_ref median 23.0.
- Compactness mean: N1 0.377; N2 0.128.
- Stability (neighbor compactness): {'9': {'mean_over_images': 0.4217403272538658, 'median_over_images': 0.4308003222147848, 'area_weighted_mean_over_images': 0.6089696535992344}, '11': {'mean_over_images': 0.475901142951752, 'median_over_images': 0.48900688851951435, 'area_weighted_mean_over_images': 0.6444110274434196}}.

No object/part ground truth exists for real MVTec images: no ASA/UE claim here.
