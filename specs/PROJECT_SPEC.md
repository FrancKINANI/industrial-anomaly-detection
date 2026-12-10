# Project Specification: Industrial Visual Anomaly Detection

**Version:** 2.0  
**Status:** Two-phase specification. The scientific core (Phase A) is unchanged from v1.2; v2.0 adds isolated course-coverage modules (M2–M5) for the four Computer Vision chapters. See `docs/COURSE_MAPPING.md` and `docs/adr/` for the French project documentation.  
**Owner:** Solo final-year AI-track project for examination and professional portfolio  
**Timebox:** 4 weeks, 10–15 hours/week (40–60 hours total)  
**Dataset scope:** MVTec AD, `bottle` category only

## 1. Problem and motivation

Design and evaluate a reproducible visual inspection prototype that learns the appearance of normal bottles and identifies unseen defects at both image and pixel level. The project focuses on the industrial anomaly-detection setting: model fitting uses normal examples only, while defective examples are reserved for evaluation. This reflects the practical difficulty of collecting examples of every possible failure.

MVTec AD provides defect-free training images and test images containing both normal and anomalous products, with pixel-accurate masks for defects. The bottle category has a manageable official split (209 normal training images, 20 normal test images, 63 defective test images, 3 defect groups), making it suitable for a focused semester project. See the [official dataset page](https://www.mvtec.com/research-teaching/datasets/mvtec-ad) and [dataset paper](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf).

## 2. Objectives

The system learns the visual appearance of normal bottles, flags potentially unseen anomalies, localizes suspicious regions, and produces interpretable scores and visualizations. It must be reproducible, testable at a scope appropriate to each phase, and demonstrable.

1. Explain anomaly detection and enforce a normal-only fitting protocol.
2. Build a transparent HOG/LBP + One-Class SVM baseline.
3. Extract frozen pretrained ResNet18 features for anomaly scoring and localization.
4. Implement or integrate PatchCore in a controlled, documented way.
5. Compare image-level detection and pixel-level localization with a common split and metrics.
6. Analyze errors and limitations; save experiment configurations and outputs.
7. Complete the Academic MVP in four weeks, then evolve it through a separate post-exam engineering roadmap.

## 3. Phase A — Academic MVP (4 weeks)

Priority: deliver a working, scientifically defensible solution within 40–60 hours. Understanding and experimental quality take precedence over feature count.

Required work: explore the dataset; justify OpenCV image operations; build HOG/LBP + One-Class SVM; extract frozen ResNet18 features; implement or carefully integrate PatchCore; compare the approaches; evaluate image-level and pixel-level results; analyze errors; record environment/configuration details; and provide a minimal offline demonstration.

The MVP may use a compact script or notebook for orchestration, but model/scoring logic should be callable as ordinary functions where practical. A full service architecture is not a four-week requirement.

### Phase A success criteria

All three methods run on the same normal-only fitting split and sealed official test set; agreed metrics and latency are reported; test masks are only opened by evaluation code; configurations and per-image results are saved; the repository has setup/run instructions, a concise result summary, example heatmaps, and limitations; and a reviewer can reproduce the main comparison and inspect a minimal local demonstration. Results are measured, never invented.

### Required MVP scope

- One product category: `bottle`.
- Three approaches: HOG/LBP + One-Class SVM; frozen ImageNet ResNet18 features; PatchCore.
- Normal-only fitting. No defect labels, defect images, or defect masks may influence model fitting, feature selection, hyperparameter selection, or threshold selection.
- Image-level and pixel-level anomaly scores.
- Evaluation on the official test set after choices are frozen.
- Appropriate image and pixel metrics, qualitative overlays, error analysis, runtime/memory notes, and reproducibility record.
- A small, explainable hyperparameter comparison with a predeclared search space.
- A clear project README, installation/run instructions, saved results and configurations, representative heatmaps, and explicit limitations.
- A minimal offline demonstration that accepts or displays an image and its score/heatmap. It may be a simple script or notebook; no REST API or modern frontend is required in Phase A.

## 4. Phase B — Portfolio Engineering Edition (after the exam)

Phase B is a progressive roadmap, not a condition for completing the four-week MVP. Add these capabilities in small increments based on time and portfolio value:

1. Modular architecture separating data, preprocessing, models, training, inference, and evaluation; keep inference callable independently from notebooks.
2. Central configuration, input validation, explicit errors, structured logging, and versioned experiment artifacts.
3. Automated unit and integration tests, including data-split and leakage safeguards.
4. REST API around the standalone inference pipeline.
5. A modern demonstration interface that calls the API; do not use Streamlit.
6. Latency and memory benchmarks with documented hardware and measurement procedure; consider ONNX optimization only after a correct baseline exists.
7. Progressively support other MVTec categories and then another suitable dataset, documenting each protocol.
8. Technical documentation, architecture/data-flow diagrams, screenshots or a short demo video, and release notes.

Not Phase A requirements: REST API, frontend, cloud deployment, authentication, Docker, ONNX, real-time guarantees, multiple categories/datasets, or a large hyperparameter sweep. Do not claim production readiness or industrial certification.

## 5. Data and leakage protocol

Expected MVTec layout for this category:

```text
bottle/
  train/good/                 # normal images only
  test/good/                  # normal evaluation images
  test/<defect_type>/         # anomalous evaluation images
  ground_truth/<defect_type>/ # masks for localization evaluation
```

- Use only `train/good` for fitting model parameters, feature statistics, and memory banks.
- Before model comparisons, create a deterministic train/validation partition from `train/good`. Use the training partition for fitting and the normal-only validation partition for unsupervised choices such as normal-score threshold calibration and limited parameter selection. Record the seed and file lists. Do not treat validation as an independent test set.
- Keep the official test set sealed until preprocessing, configurations, and thresholds are fixed. Evaluate on all `test/good` and all defect subfolders once for the final comparison.
- Never read test masks during fitting, feature selection, or threshold tuning. Join masks only in the evaluation stage for pixel-level metrics and visual overlays.
- Do not use filename, directory name, defect type, or mask-derived information as model input.
- Fit all normalization, scaling, and dimensionality-reduction steps on the fitting normals only. Apply the saved transforms unchanged to validation and test data.
- If a method cannot produce a meaningful localization map, report that limitation rather than inventing a mask predictor.

## 6. Evaluation requirements

Report **image-level** AUROC and average precision (AP), plus a confusion matrix, precision, recall, and F1 at a threshold selected without test anomalies. Report the thresholding rule and acknowledge that the normal-only calibration cannot guarantee an operational false-alarm rate.

Report **pixel-level** AUROC and average precision using ground-truth masks only during evaluation. Also report a thresholded overlap metric (IoU or Dice) at a threshold chosen from normal validation maps, and explain sensitivity to this threshold. Aggregate pixel metrics can be dominated by background pixels, so include per-image or defect-type summaries where practical and show overlays for representative cases. Define handling of normal images (all-zero mask) and resize masks with nearest-neighbor interpolation.

Include per-defect-type image results for the three bottle defect groups if the test loader can identify them. Include a confusion matrix across good/defective images and a short qualitative review of false positives, missed defects, and localization quality.

## 7. Success criteria

Phase A is complete when its success criteria above are met and a fresh run reproduces the comparison. Phase B is completed incrementally: each added service, interface, or optimization has documented inputs/outputs, tests, configuration, error handling, and benchmark evidence appropriate to the feature. Never represent the Academic MVP as a production inspection system.

## 8. Resource and reproducibility constraints

Target a standard laptop, preferably CPU-first. Use frozen pretrained weights, deterministic seeds where supported, small batch sizes, and bounded feature-bank sizes. Avoid training from scratch or GPU-dependent steps. Keep image resizing and feature extraction consistent across deep methods and record any deviation. Record software versions, hardware, pretrained weight identifier, seeds, image size, transforms, layer choices, hyperparameters, and run commands. Save score outputs and summary tables separately from source data; do not modify the dataset.

## 9. Deliverables by phase

### Phase A — Academic MVP

- Working implementations/adaptations of the three approaches and a shared evaluation protocol.
- Experiment configs, split manifest, per-image score outputs, metric tables, latency notes, representative heatmaps, and concise error analysis.
- Installation/run instructions, a short README, limitations, and a minimal offline demo.
- No dataset images, masks, checkpoints, secrets, or machine-specific paths committed to Git.

### Phase B — Portfolio Engineering Edition

- Professional README with problem framing, architecture, installation, experiment reproduction guide, measured comparative results, example detections/heatmaps, tests/quality status, known limitations, and roadmap.
- Modular implementation with notebook-independent inference, REST API, modern non-Streamlit UI, automated unit/integration tests, centralized config, validation/logging/error handling, and traceable experiment outputs.
- Reproducible latency/memory benchmark; optional ONNX result with before/after measurements; gradual category/dataset support.
- Architecture/data-flow diagrams and screenshots or a short demo video.
- Resume-ready summary written only after outcomes have been measured; claims remain specific to evaluated data and setup.

## 10. Portfolio and hiring-readiness standard

The repository should tell a truthful engineering story in two stages. Phase A proves the scientific core with reproducible experiments and a minimal demonstration. Phase B makes the result easier to integrate and evaluate through modular inference, an API, a dedicated UI, tests, operational visibility, benchmarks, and technical documentation. A reviewer should distinguish implemented features from roadmap items and measured results from intended goals. Do not claim safety certification, factory deployment, production readiness, or generalization beyond evaluated data.

## 11. Course coverage modules (v2.0)

The academic deliverable also covers the four Computer Vision chapters. These modules
are **not** part of the anomaly-detection protocol and must never influence it:

| Module | Chapter | Techniques | Own data and metrics |
|---|---|---|---|
| M2 SEG | 1 — Segmentation | SLIC, RAG, cut-threshold fusion, K-Means quantization ablation | MVTec normal images; region quality, localization AUROC, contrast loss |
| M3 OCR | 2 — Shapes and OCR | synthetic 40×40 templates, median filter, morphology, 1-NN | synthetic glyphs; accuracy, 10×10 confusion |
| M4 VID | 3 — Video and motion | temporal difference, MOG2, KNN, Lucas-Kanade, MeanShift | synthetic conveyor; mask IoU, EPE, tracking IoU |
| M5 3D | 4 — 3D vision | StereoSGBM, SfM (SIFT/Lowe/E/RANSAC), structured light, ToF | synthetic scenes with ground truth; bad-pixel rate, angular pose error, mm RMSE |

Non-interference rules (enforced by tests, see `docs/ARCHITECTURE.md` §5):

- No module reads the sealed `test/` split or the ground-truth masks of any other
  module.
- No module imports another module; only `shared/` and `data/` are common.
- Thresholds, features and scores are never shared across modules.
- A module that cannot produce a meaningful metric reports that limitation instead of
  inventing one.
- Synthetic results are labelled as simulations; they are not presented as real
  industrial validation.

The four-week core budget (40–60 h) does not include these modules. The realistic
budget and the sacrifice order are specified in `docs/ROADMAP.md`.

## References

- [MVTec AD official dataset page](https://www.mvtec.com/research-teaching/datasets/mvtec-ad)
- [MVTec AD dataset paper](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)
- [PatchCore paper, CVPR 2022](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf)
