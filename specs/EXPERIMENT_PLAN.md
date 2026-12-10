# Experiment Plan

## 1. Research question

On MVTec AD `bottle`, how do a handcrafted-feature One-Class SVM, frozen ResNet18 nearest-neighbor features, and a compact PatchCore implementation compare for normal-only image anomaly detection and pixel-level localization under a laptop-scale budget?

## 2. Hypotheses

- **H1:** Frozen local CNN features will likely localize better than local HOG/LBP features because pretrained representations may retain richer texture/context, at additional compute cost.
- **H2:** Frozen ResNet18 patch features will provide a useful improvement over HOG/LBP with limited training effort, though ImageNet features may not represent subtle industrial defects ideally.
- **H3:** PatchCore will improve or stabilize localization by comparing local test patches against a representative memory of normal patches; a smaller coreset will reduce memory and may reduce accuracy.
- **H4:** The methods will have different failure profiles across defect size/type, so aggregate metrics alone will not explain practical behavior.

Treat these as hypotheses, not expected conclusions. The test set is small; report observations without overclaiming.

## 2a. Method-specific scientific protocol

| Approach | Mechanism | Hypothesis | Protocol and evidence |
|---|---|---|---|
| HOG/LBP + One-Class SVM | Handcrafted gradient/texture descriptors from normal local patches; a one-class decision function scores deviations from the normal feature distribution. Local scores are projected to a heatmap. | An interpretable baseline, but less robust to bottle pose/illumination variation and subtle defects than deep patch features. | Fix tile geometry; fit scaler and OCSVM only on normal fit patches; calibrate only on normal validation; report image/pixel metrics, latency, and failure examples. |
| Frozen ResNet18 features | Extract intermediate ImageNet feature maps and compare test patch embeddings to normal training embeddings by nearest-neighbor distance. | Transfer features should improve representation over handcrafted descriptors while remaining relatively cheap to use. | Freeze weights; predeclare layers/input transform; build memory from normal fit only; aggregate distances to image scores; report the same metrics/resources and inspect domain-gap failures. |
| PatchCore | Build a representative normal patch-feature memory, optionally reduce it with a deterministic coreset, and score test patches by nearest-neighbor distance. | A representative local memory should preserve detailed normal appearance and improve localization, with a memory/latency trade-off. | Follow and document the selected implementation; fit memory on normal fit only; tune only on normal validation; record deviations, memory size, latency, metrics, and characteristic failures. |

For every approach, save the exact configuration, split ID, per-image scores/maps, and run metadata. Do not claim superiority unless final measurements support it.

## 3. Data protocol

- Category: MVTec AD `bottle` only; expected official counts are 209 `train/good`, 20 `test/good`, and 63 anomalous test images across 3 defect groups.
- Make a deterministic split within the 209 normal training images (recommended: 80% fit, 20% normal validation; fixed seed and saved filenames). This is only an internal development split. Do not move official test images into training or validation.
- Fit models and any scalers/normalization only on the fit partition. Use normal validation scores for a limited configuration comparison and threshold calibration.
- Reveal official test samples only after configurations are frozen. Evaluate all official `test/good` and defect samples once for the primary comparison.
- Ground-truth masks are loaded only by the evaluation/visualization stage. They must not affect learned features, thresholds, or parameter choices.
- Maintain a manifest with relative image paths, split label, and (for test only) defect class. Keep defect class and mask paths out of model input pipelines.

## 4. Methods and controlled comparisons

### A. Classical baseline: HOG/LBP + One-Class SVM

Compute HOG and LBP descriptors on a fixed grid of local tiles/patches so the method can produce both image and spatial scores. Fit feature scaling and One-Class SVM on normal training patches only. Aggregate local novelty scores (for example, maximum or a fixed high quantile) into image score; map patch scores back to image coordinates and smooth only with a predeclared, fixed operation. Also report a global-descriptor variant only if time permits; it is image-level and cannot support a fair localization comparison.

### B. Frozen ResNet18 feature nearest-neighbor baseline

Use ImageNet-pretrained ResNet18 in evaluation mode with gradients disabled. Extract one or two intermediate feature maps, upsample/align spatial features consistently, and create a memory of normal training patch embeddings. Score each test patch by nearest-neighbor distance; aggregate patch distances to an image score and upsample a heatmap. State the exact layers and resize/normalization transforms.

### C. PatchCore

Use a frozen pretrained backbone and multi-layer patch features according to the selected reference/implementation. Build a normal-only patch memory and apply a deterministic coreset selection to bound it. Compute nearest-neighbor patch anomaly scores and an image score. Record deviations from the paper or reference implementation. Cite the [PatchCore paper](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf).

## 5. Preprocessing controls

Use the same input image resize for the two CNN approaches, preserve aspect ratio or explicitly justify any crop/warp, and document color order and normalization. Keep original-resolution masks for evaluation; resize masks with nearest-neighbor if scores are resized. For the classical approach, use a documented grayscale or color choice and fixed patch/grid geometry. Avoid augmentations unless they are prespecified and applied only to normal training data. Do not denoise or segment by defect-specific cues without a justified, fixed procedure.

## 6. Metrics

### Image level

- Image AUROC and average precision (AP) across all official test images.
- Confusion matrix, precision, recall, and F1 at a threshold calibrated on normal validation images only (e.g., 95th percentile of validation normal image scores); state the selected percentile and score direction.
- Report normal false-positive count/rate and anomalous detection count. Treat a thresholded result as a chosen operating point, not a universal optimum.
- Per-defect-group AUROC/AP or recall where sample counts permit, plus exact counts.

### Pixel level

- Pixel AUROC and pixel average precision (AP) using masks only in the final evaluation stage.
- IoU or Dice at a threshold chosen from normal validation anomaly maps, with threshold rule documented. If validation maps cannot be pooled consistently, provide threshold sensitivity instead of picking a test-optimal value.
- Include representative overlays at native resolution and summarize small/large defect behavior. Explain background-pixel imbalance and how normal images (all-zero masks) are handled.

## 7. Limited tuning plan

Keep tuning modest and predeclare the candidate values. Select at most 2–3 configurations per method using normal validation only where possible. Candidate parameters: HOG cell size and LBP radius/neighbors; One-Class SVM `nu` and kernel scale; CNN input size/layer choice; PatchCore coreset ratio and nearest-neighbor setting. Do not tune against test AUROC, AP, masks, defect types, or per-test visual examples. Once selected, record and freeze each config before evaluation.

## 8. Analysis, evidence, and reporting

- One comparison table with image and pixel metrics, threshold rule, runtime, and memory estimate.
- Per-defect group result table and confusion matrix.
- At least 6–10 overlays, including normal false alarms, missed defects, and localization examples, selected after aggregate evaluation.
- Error log with image ID, true status/type, score, outcome, likely visual cause, and whether the issue reflects representation, alignment, thresholding, or annotation granularity.
- Report inference latency (per image and batch context), fit/feature-extraction time, and peak/estimated memory at the same image size where possible. Separate preprocessing, feature extraction, and scoring time; disclose hardware, warm-up, repetition count, and summary statistic.
- Discuss sample-size limitations, normal variation, reflections/background cues, ImageNet domain gap, threshold calibration, mask interpolation, and the one-category scope.
- Build a compact result card for the repository README: dataset/split, method, principal metrics, threshold policy, hardware, and runtime, with explicit caveats. Do not select only favorable metrics or examples.
- Make every plotted value traceable to saved per-image outputs and a documented command/configuration.

## 9. Reproducibility record

Record dataset version/source and integrity/count check; split seed and filenames; package versions; operating system and CPU/GPU; pretrained weight ID; transform settings; model layers; all hyperparameters; metric implementation; threshold method; runtime method; random seeds; and exact commands. Save raw per-image scores and predicted maps or sufficient outputs to regenerate tables and overlays. Never store derived artifacts by modifying source images or masks.

## 10. Compute budget and stopping rule

Run CPU-first and use GPU only if available without changing the protocol. Resize inputs to a documented moderate resolution; limit batch size and memory-bank size; use a deterministic subset of training patches for exploratory runs only, then run the final configuration over the full normal fit partition. Stop optional tuning once the planned comparisons work end-to-end or when it threatens the Week 4 reporting block. Required evaluation and error analysis take priority over additional variants. Reserve the final 2–3 hours for clean setup instructions, reproducibility review, example outputs, and a short interview-ready explanation; do not spend this time on a hosted demo.

## 11. Phase A evidence and Phase B benchmark roadmap

Phase A must save a compact result bundle reproducible from its configuration and split manifest: method metrics, per-image scores, localization maps or enough data to regenerate them, run metadata, and latency measurements. Include at least one failure case per method where available, and explain why it matters. Keep claims specific to MVTec AD `bottle` and the stated protocol. Clearly distinguish test results, normal-validation threshold calibration, and qualitative observations. Never invent or extrapolate results.

In Phase B, formalize repeatable latency/memory benchmarks across hardware and optimization settings; compare ONNX only against the same baseline, inputs, and measurement procedure. Multi-category/dataset comparisons require explicit split and protocol documentation.
