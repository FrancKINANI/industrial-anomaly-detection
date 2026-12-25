# Project Specification: Industrial Visual Anomaly Detection

**Version:** 3.2
**Status:** Documentation baseline (v3.2). **M1 complete: data layer, three detectors, frozen thresholds and one sealed L2 evaluation measured (image and pixel). Results, error analysis and a declared protocol deviation are in `docs/M1_RESULTS.md`.** **M2 complete: SLIC/RAG/fusion, region score, synthetic geometric and defect evaluations measured; results and limits are in `docs/M2_RESULTS.md`.** **R1 robustness extension executed: four `final` R1.1 reference runs on `synth-bottle-robust-v1.1` (`synthetic_dataset`, 28 disjoint calibration bases, 14 source evaluation bases; `results/R1_1/`, `docs/ROBUSTNESS_RESULTS_R1_1.md`) and four `final` R1 v1.0 archived runs (`results/R1/`, `docs/ROBUSTNESS_RESULTS.md`); it does not modify M1/M2 official results.** M3–M5 are `not_started`.
**Owner:** Solo final-year AI-track project for examination and professional portfolio
**Timebox:** see §12 — estimates are planning inputs, not a delivery commitment
**Dataset scope:** MVTec AD `bottle` for M1/M2; synthetic and optional light public datasets for M3–M5

---

## 0. How to read this document

This specification is the **normative technical reference** (English). The French
documentation under `docs/` is the pedagogical and operational layer: it explains,
illustrates and indexes, but it must not contradict this file. When the two disagree,
the newest ADR in `docs/adr/` decides, and this file is corrected.

Three words are never interchangeable:

| Term | Meaning | Evidence required |
|---|---|---|
| **specified** | decided and written down | this file or an ADR |
| **implemented** | code exists and runs | runnable command + tests |
| **measured** | a number was produced by a recorded run | run directory, config, per-item outputs |

A claim that mixes them is a defect in the documentation. No performance number may
appear without a `run_id`.

### 0.1 Module status vocabulary

Used identically in `README.md`, `docs/STATUS.md`, `docs/ROADMAP.md`, the ADRs and
this file:

| Status | Meaning |
|---|---|
| `not_started` | no experimental work done |
| `in_progress` | work started, exit criteria not met |
| `partially_completed` | some experiments validated, others missing |
| `completed` | exit criteria verified, evidence available |
| `blocked` | a dependency prevents progress |

A status is only valid with evidence: command, configuration, results or figure. At
the deadline, every module is reported at its real status; an unfinished module is
never presented as finished.

### 0.2 Experiment classes

Every run declares one class:

- **exploratory** — free exploration; may inform design but cannot be reported as a
  result.
- **validation** — used for pre-declared choices and threshold calibration on normal
  data only.
- **final** — frozen configuration, sealed test, reported numbers. Run once.
- **reproduction** — re-execution of a final run to measure variability.

A post-freeze change motivated by test results creates a new **exploratory** run. It
does not replace the original final result.

---

## 1. Problem and motivation

Design and evaluate a reproducible visual inspection prototype that learns the
appearance of normal bottles and identifies unseen defects at both image and pixel
level. Fitting uses normal examples only; defective examples are reserved for
evaluation. This mirrors the practical difficulty of collecting examples of every
possible failure.

MVTec AD provides defect-free training images and test images containing both normal
and anomalous products, with pixel-accurate masks. The `bottle` category has a
manageable official split (209 normal training images, 20 normal test images, 63
defective test images, 3 defect groups). See the
[official dataset page](https://www.mvtec.com/research-teaching/datasets/mvtec-ad) and
[dataset paper](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf).

## 2. Objectives

The system learns the appearance of normal bottles, flags potentially unseen
anomalies, localizes suspicious regions, and produces interpretable scores and
visualizations. Target scope is M1–M5; the depth actually reached is reported per
module.

1. Explain anomaly detection and enforce a normal-only fitting protocol (M1).
2. Build a transparent local HOG/LBP + One-Class SVM baseline (M1).
3. Extract frozen pretrained ResNet18 features for anomaly scoring and localization (M1).
4. Implement or integrate PatchCore in a controlled, documented way (M1).
5. Cover the four course chapters through isolated modules M2–M5.
6. Compare image-level detection and pixel-level localization with a common split and metrics (M1).
7. Analyze errors, limitations and failure modes; save configurations and outputs.
8. Report each module at its real status, with measured evidence only.

## 3. Target scope, execution order and progression

**Target scope:** M1, M2, M3, M4, M5, plus the transverse R1 robustness extension to M1/M2. The ambition is not reduced in advance.

**Execution order:** M1 first (scientific core), then M2, then R1 (robustness
benchmark of M1/M2, without changing their frozen configs or official results), then
M3, M4, M5. Modules have no software dependency on each other, so the order is a
priority decision, not a technical constraint; M3 starts only after M2 and R1 have
been analysed. Each step is time-boxed; remaining time determines depth, not the
scope definition.

**Progression rule:** a module may be left `not_started`, `in_progress` or
`partially_completed`. At the deadline, the report presents the real state. No
unfinished experiment is written up as a result.

### 3.1 M1 — required core

- One category: `bottle`.
- Three methods: local HOG/LBP + One-Class SVM; frozen ResNet18 patch features;
  PatchCore (fidelity level declared, see §3.2).
- Normal-only fitting. No defect labels, images or masks influence fitting, feature
  selection, hyperparameter selection or threshold selection.
- Image-level and pixel-level scores, evaluated separately.
- Official test evaluated once, after configuration freeze.
- Error analysis, runtime/memory notes, reproducibility record.
- Minimal offline demonstration.

### 3.2 Naming fidelity for PatchCore

The report must distinguish:

- **PatchCore (reproduction)** — reference architecture and selection procedure
  reproduced as published, deviations listed.
- **PatchCore-lite** — a documented simplification (different backbone, reduced
  coreset, no re-weighting). It must not be presented as the published method.

The planned default is PatchCore-lite on ResNet18, named as such. Promotion to
reproduction requires measured equivalence checks.

### 3.3 M2–M5 — course modules

Scope and exit criteria per module are in §7. Each module has its own dataset,
protocol, metrics and output directory. Synthetic experiments are labelled
`synthetic_dataset` and their conclusions are limited to what the simulation
supports.

## 4. Phase B — Portfolio Engineering Edition (after the exam)

Phase B is a progressive roadmap, not a condition for the academic deliverable:

1. Modular architecture separating data, preprocessing, models, training, inference
   and evaluation; inference independent from notebooks.
2. Central configuration, input validation, explicit errors, structured logging,
   versioned artifacts.
3. Automated unit/integration tests, including data-split and leakage safeguards.
4. REST API around standalone inference.
5. Modern demonstration interface calling the API; no Streamlit.
6. Latency/memory benchmarks with documented hardware; ONNX only after a correct
   baseline.
7. Progressive support for other MVTec categories, then another dataset.
8. Technical documentation, diagrams, screenshots or demo video, release notes.

## 5. Data and leakage protocol

### 5.1 Access levels for the M1 test split

| Level | Phase | Allowed |
|---|---|---|
| **L0 — pre-freeze** | before configuration freeze | No inspection of defective test images or masks. Dataset integrity checks and file counts only. |
| **L1 — freeze** | configurations and thresholds written and hashed | Test remains unopened. |
| **L2 — final evaluation** | after freeze, once | Read all test images and masks; compute metrics; produce overlays and error analysis. |

After L2, any change motivated by test outcomes is a new **exploratory** run. The
original final result stays the reported one; the exploratory run is labelled as
such.

Normal test images (`test/good`) are part of L2. Their pixel maps are evaluated as
all-zero masks.

### 5.2 Fitting and calibration data

- Fit only on `train/good`.
- Deterministic internal split of `train/good`: 80 % fit, 20 % normal validation.
- Validation is used for the pre-declared choices and threshold calibration only.
  It is not an independent test set.
- All normalization/scaling/dimensionality reduction is fit on the fitting normals
  and applied unchanged to validation and test.

### 5.3 Per-module datasets

| Module | Dataset | Label | Ground truth |
|---|---|---|---|
| M1 | MVTec `bottle` official split | `real_dataset` | official masks, evaluation only |
| M2 | MVTec normal images + synthetic region perturbations generated from them | `real_dataset` for images, `synthetic_dataset` for annotations | synthetic masks, never M1 test masks |
| M3 | synthetic glyphs rendered from system fonts | `synthetic_dataset` | class, rotation, noise level |
| M4 | synthetic conveyor sequences built from MVTec normal images | `synthetic_dataset` | object mask per frame, known flow |
| M5 | synthetic stereo pairs, fringe images, ToF depth maps | `synthetic_dataset` | disparity, pose, height, point cloud |

Rules:

- A module never reads another module's test split or annotations.
- Two modules may use the same **source images** only if their protocols are
  independent and the sharing is declared in `docs/DATA_PROTOCOL.md`.
- M2 must not use M1's official test masks: its region metrics rely on synthetic
  annotations. This is stated in every M2 result table.

## 6. Evaluation requirements

### 6.1 Image level (M1)

AUROC and average precision (AP); confusion matrix, precision, recall and F1 at a
threshold calibrated on normal validation data; recall per defect type. The image
threshold is the 95th percentile of the 42 normal validation scores, with linear
interpolation between order statistics and `score >= tau` as the positive rule. Its
bootstrap interval and the number of validation images at or above it are reported.
Threshold rule, percentile, interpolation convention and tie handling are recorded
in the frozen config.

### 6.2 Pixel level (M1)

Pixel AUROC and AP using masks only at L2; IoU/Dice at a pixel threshold calibrated
on normal validation maps. The pixel threshold is **not** the pooled 95th percentile
of all pixels: for each normal validation map at native resolution, take the 99.5th
percentile of its pixels, then the median across the 42 images; report the measured
false-positive area per normal image and a sensitivity curve at 99th/99.9th
percentiles. Masks resized with nearest-neighbour only; score maps returned to native
resolution before comparison. All-zero masks contribute to AUROC/AP as negatives;
Dice/IoU are undefined for them and are excluded, with false-positive area reported
separately.

AUROC, AP and Dice measure different things: global pixel ranking, performance under
class imbalance, and boundary overlap. No single one is presented as proof of good
localization.

### 6.3 Module level (M2–M5)

Each module has its own operational metric definitions in `docs/EVALUATION.md`:
evaluation unit, formula, aggregation, missing-ground-truth handling, threshold and
interpretation limits. M1 metrics do not apply to modules and vice versa.

## 7. Success criteria and definition of done

A module is `completed` only when **all** of the following hold:

1. its experiments run from a documented command;
2. its results are saved under `outputs/runs/<module>/<run_id>/`;
3. its metrics are computed by code, not by hand;
4. its limitations are written where the result is shown;
5. its conclusions are supported by the measured values, with intervals where the
   sample allows.

### M1 — anomaly detection

- Data manifest, counts and deterministic split verified.
- Three methods share `fit`/`score`/`metadata` contracts.
- Test opened once after freeze; image and pixel metrics reported with confidence
  intervals.
- Per-defect-type results reported when counts allow.
- At least one false positive, one missed defect and one good localization analyzed.
- Runtime and memory measured on declared hardware.
- Offline demo produces a score and a heatmap.

### M2 — segmentation

- SLIC → RAG → cut-threshold pipeline with the merge curve $N_{regions}(\lambda)$.
- Segmentation quality (ASA, undersegmentation error) measured on a synthetic
  geometric set with known boundaries; compactness and stability reported on normal
  images. Localization measured on synthetic defect annotations, never on M1 masks.
- Region anomaly score defined, normalized on normal regions, aggregated explicitly.
- K-Means quantization ablation reports the contrast loss on defect pixels.
- Conclusion states the relation between region size and defect size, including
  defects lost by merging.

### R1 — robustness extension (transverse, `synthetic_dataset`)

- Pre-declared configurations `configs/robust/r1_config.yaml` (v1.0 archived) and
  `configs/robust/r1_1_config.yaml` (v1.1 reference); never reads the sealed
  M1 test split or its masks and never changes M1/M2 frozen configs or results.
- Four `final` R1.1 reference runs — `hog-lbp`, `resnet-nn`, `patchcore-lite`,
  `m2` — on `synth-bottle-robust-v1.1`: same 14 source evaluation bases, 98
  evaluation normals, 294 synthetic defects, 84 perturbed `fit` copies added only
  to the `augmented` bank, plus 28 clean MVTec `calibration_bases` disjoint from
  the 14 evaluation bases to recalibrate M2 `tau_N3`. Four v1.0 runs remain
  archived in `results/R1/` with the calibration/evaluation overlap reserve.
- Metrics per condition and test-time treatment, image-AUROC block-bootstrap
  intervals by source base, explicit `synthetic_dataset` label, and written limits
  (14 bases, photometric/blur perturbations only, no industrial validation).
- Results and analysis: `docs/ROBUSTNESS_RESULTS_R1_1.md` (reference) and
  `docs/ROBUSTNESS_RESULTS.md` (v1.0 archive); protocol:
  `docs/ROBUSTNESS_PROTOCOL.md`.

### M3 — shapes and OCR

- Templates from fonts disjoint between fit and test; seeds and volumes fixed.
- Median filter, morphology and 1-NN pipeline documented with parameters.
- Accuracy, 10×10 confusion, robustness curves (noise, rotation) and rejection rate.
- Output scope stated: digits only, synthetic; not an industrial OCR validation.

### M4 — video and motion

- Three background methods compared on identical sequences and cleaning.
- Lucas–Kanade with forward–backward check; EPE against known synthetic flow.
- MeanShift tracking with initialization and update rules; tracking IoU.
- Failure scenarios covered: immobile object, lighting change, fast motion,
  occlusion, similar colours.
- FPS measured with a declared protocol.

### M5 — 3D vision

- Stereo: calibration, baseline, focal length and units declared; invalid pixels and
  occlusions handled; bad-pixel rate, depth RMSE and valid-pixel coverage.
- SfM: two views, known intrinsics; rotation error, translation-direction error and
  reprojection error; no metric scale claimed.
- Structured light: number of fringes, period, phase shift, unwrapping and
  phase-to-height calibration declared; height RMSE in mm.
- ToF: noise model written as an equation ($\sigma_Z$ or variance, not "proportional
  to $Z^2$"); mixed pixels and invalid pixels handled; cloud RMSE in mm.
- Every result labelled `synthetic_dataset`.

## 8. Resource and reproducibility constraints

Target a standard laptop, CPU-first. Frozen pretrained weights, deterministic seeds
where supported, small batches, bounded feature banks. No training from scratch, no
GPU-dependent step. Record versions, hardware, weight identifiers, seeds, image size,
transforms, layers, hyperparameters and commands. Save score outputs separately from
source data; never modify the dataset.

## 9. Deliverables

- Implementations/adaptations of the methods actually completed, with shared
  evaluation where applicable.
- Run directories, metric tables, per-item outputs, latency notes, heatmaps, error
  analysis — for completed or partially completed modules only.
- `docs/STATUS.md` stating the real state of M1–M5 at the deadline, and
  `docs/EXPERIMENT_TRACKER.md` indexing the executed runs.
- Installation/run instructions, limitations, minimal offline demo.
- No dataset images, masks, checkpoints, secrets or machine-specific paths in Git.

## 10. Portfolio and hiring-readiness standard

The repository tells a truthful two-stage story. Phase A proves the scientific core
with reproducible experiments and a minimal demonstration. Phase B makes the result
easier to integrate and evaluate. A reviewer must be able to distinguish implemented
features from roadmap items, measured results from intended goals, and completed
modules from partial ones. No safety certification, factory deployment, production
readiness or generalization beyond evaluated data is claimed.

## 11. Course coverage modules

| Module | Chapter | Techniques | Own data | Metrics |
|---|---|---|---|---|
| M2 SEG | 1 — Segmentation | SLIC, RAG, cut-threshold fusion, K-Means ablation | MVTec normals + synthetic annotations | region quality, localization AUROC, contrast loss |
| M3 OCR | 2 — Shapes and OCR | synthetic 40×40 templates, median, morphology, 1-NN | synthetic glyphs | accuracy, 10×10 confusion, rejection rate |
| M4 VID | 3 — Video and motion | temporal difference, MOG2, KNN, Lucas–Kanade, MeanShift | synthetic conveyor | mask IoU, EPE, tracking IoU, FPS |
| M5 3D | 4 — 3D vision | StereoSGBM, SfM, structured light, ToF | synthetic scenes | bad-pixel rate, angular pose error, mm RMSE |

Non-interference rules (enforced by tests, see `docs/ARCHITECTURE.md` §5):

- No module reads another module's sealed test split or annotations.
- No module imports another module; only `shared/` and `data/` are common.
- Thresholds, features and results are never shared across modules.
- Shared **source images** are allowed when declared and protocol-independent.
- A module that cannot produce a meaningful metric reports the limitation instead of
  inventing one.

## 12. Budget: estimate, available time, commitment

The hour figures in `docs/ROADMAP.md` are a **planning estimate** (~84–90 h for the
full M1–M5 target at minimum depth). They are neither a guarantee that every module
will be completed nor a condition for a valid deliverable.

Three quantities are kept distinct:

| Quantity | Nature |
|---|---|
| estimated effort | planning input, revisable |
| available time | measured in calendar weeks × weekly hours |
| commitment | deliver what is completed, at its real status, with evidence |

If available time is below the estimate, the project delivers fewer modules or lower
depth and says so. It does not claim results it does not have.

## References

- [MVTec AD official dataset page](https://www.mvtec.com/research-teaching/datasets/mvtec-ad)
- [MVTec AD dataset paper](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf)
- [PatchCore paper, CVPR 2022](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf)
