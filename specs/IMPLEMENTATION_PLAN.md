# Implementation Plan

**Version:** 3.1
**Status:** M1 steps 1–4 done: manifest and split frozen, three detectors fitted, thresholds frozen, sealed L2 evaluated, offline demo working. M1 `completed` with one declared protocol reserve. M2 `completed`: synthetic data, SLIC/RAG/fusion, region score, geometric and synthetic-defect metrics recorded (`docs/M2_RESULTS.md`). R1 robustness extension `completed` in its declared synthetic scope: four `final` R1 v1.0 runs archived (`results/R1/`, `docs/ROBUSTNESS_RESULTS.md`) and four `final` R1.1 reference runs with disjoint calibration (`results/R1_1/`, `docs/ROBUSTNESS_RESULTS_R1_1.md`). M3–M5 `not_started`; M3 starts only after the M2 and R1 analyses.
**Target scope:** M1–M5. The order is a priority, not a dependency chain; available time determines depth, not the scope definition.
**Companion documents:** `PROJECT_SPEC.md` (normative scope), `EXPERIMENT_PLAN.md` (protocols), `docs/ARCHITECTURE.md` (contracts), `docs/REPRODUCIBILITY.md` (run record).

---

## 1. Principles

1. **M1 first.** The scientific core is implemented and evaluated before module work starts; otherwise pedagogical work displaces the measured result.
2. **One module at a time.** Each module is time-boxed and closed before the next begins, unless it is `blocked`.
3. **Evidence before prose.** A feature exists when a documented command produces a recorded run, not when a notebook cell works once.
4. **No leakage by construction.** The fit API cannot receive a test path; the evaluation loader is the only access to masks.
5. **Real status.** An unfinished module is reported as `not_started`, `in_progress`, or `partially_completed`; it is never described as delivered.

## 2. Target repository structure

```text
industrial-anomaly-detection/
  specs/                     # English normative specification
  docs/                      # French operational and pedagogical documentation
    adr/                     # architecture decisions
    STATUS.md                # real state of M1–M5
    EXPERIMENT_TRACKER.md    # light registry of executed experiments
  configs/
    det/  seg/  ocr/  vid/  three_d/
  src/
    shared/                  # config, seeds, paths, run logging, metrics, viz
    data/                    # registry, manifest, splits, synthetic generators
    det/                     # M1
    seg/                     # M2
    ocr/                     # M3
    vid/                     # M4
    three_d/                 # M5
    evaluation/              # sealed loaders, metrics, reports, overlays
  outputs/runs/M1..M5/       # immutable run directories (not versioned)
  tests/
  pyproject.toml
  README.md
```

The implementation follows this structure; no directory is created before its first runnable step.

## 3. Core responsibilities

1. **Configuration:** centralize category, image size, seed, split fraction, preprocessing, method parameters, thresholds, and output paths. Validate types, bounds, and paths at load time; fail loudly.
2. **Dataset manifest:** discover the official layout, validate folders/counts, associate images with roles, persist deterministic fit/validation lists and hashes. Associate masks only for evaluation.
3. **Preprocessing:** method-specific but recorded pipelines; preserve native dimensions and mask alignment; nearest-neighbour for binary-mask resizing.
4. **Feature extraction:** local HOG/LBP; frozen ResNet18 intermediate features; shared patch-grid utilities. Save metadata; avoid recomputation where practical.
5. **Scoring methods:** One-Class SVM on normal fit features; frozen ResNet18 normal patch bank; PatchCore-lite memory and deterministic coreset. Common interface returning image score and optional map.
6. **Evaluation:** evaluation-only loader for test labels and masks; metrics, thresholded decisions, per-image predictions, defect-type summaries, overlays. Assert that fit/validation code never requests test masks.
7. **Run logging:** config snapshot, metadata, seed, split hash, timings, outputs, warnings. Never overwrite a run.
8. **Demonstration:** one offline path that displays an image, produces a score and heatmap, and states the interpretation limit. Not a service or frontend.
9. **Status and tracker:** update `docs/STATUS.md` and `docs/EXPERIMENT_TRACKER.md` at every module boundary.

## 4. Interfaces

### 4.1 M1 detector

```python
class Detector(Protocol):
    def fit(self, normal_fit_images: Sequence[Path]) -> None: ...
    def score(self, images: Sequence[Image]) -> list[ImageScore]: ...
    def metadata(self) -> dict: ...
```

- `fit` accepts only paths from the fit partition; no dataset root, label, defect type, or mask.
- `score` returns a score with "higher = more anomalous" and an optional map at a declared resolution.
- Thresholding is external to the detector.

### 4.2 Module experiment

```python
class Experiment(Protocol):
    def build_inputs(self) -> DatasetRef: ...
    def run(self, cfg: dict) -> RunArtifacts: ...
    def report(self) -> str: ...
```

A module can be removed without breaking another. Its `DatasetRef` is limited to `dataset_id`s declared for it in the registry.

## 5. Execution order and time-boxes

| Order | Module | Time-box | Entry condition | Exit evidence |
|---|---|---|---|---|
| 1 | M1 DET | 36 h | data checks and split frozen | 3 methods, sealed evaluation, metrics, error analysis |
| 2 | M2 SEG | 6 h | M1 final evaluation recorded | SLIC/RAG/fusion, region score, synthetic GT, K-Means ablation |
| 3 | R1 ROBUSTNESS | included in margin | M1 and M2 evaluations recorded; R1 config pre-declared | 4 R1 runs, clean vs augmented banks, per-condition metrics, limits |
| 4 | M3 OCR | 6 h | M2 and R1 analysed (or `blocked` documented) | disjoint fonts, 1-NN, robustness, rejection |
| 5 | M4 VID | 10 h | M3 delivered or documented `blocked` | 3 background methods, LK, MeanShift, failure scenarios |
| 6 | M5 3D | 12 h | M4 delivered or documented `blocked` | SGBM, SfM, structured light, ToF |
| — | Report | 14 h | evidence exists | report, figures, defence, clean reproduction |

If time runs out, reduce optional variants inside the current module first; leave later modules `not_started` and say so. Do not silently drop them from the documentation.

## 6. M1 implementation sequence (36 h)

### Step 1 — Data audit and scaffolding (5 h)

- Create the source/config/output structure and environment notes.
- Implement file discovery, split manifest, count checks, image/mask alignment checks, sample visualisation.
- Freeze seed and split lists. Confirm test and masks are isolated from fitting code.
- Write `tests/test_splits.py`, `tests/test_data_integrity.py`, `tests/test_no_leakage.py` (even if minimal).
- Do not fit a model until the data protocol passes.

### Step 2 — Local HOG/LBP baseline (7 h)

- Implement grayscale resize, 64×64 patches, stride 32.
- Extract HOG and LBP, visualize descriptors.
- Fit scaler and One-Class SVM on fit patches only.
- Produce image scores and patch maps; run the HOG-only/LBP-only ablation on validation.
- Save run `M1-...-exploratory` then `validation` for the chosen `nu`.

### Step 3 — Frozen ResNet18 and PatchCore-lite (19 h)

- Add pretrained ResNet18 extraction (`layer2` + `layer3`, 256×256 input).
- Build a deterministic normal patch bank with the declared 20,000-patch cap.
- Implement nearest-neighbour scoring and map reconstruction.
- Add deterministic k-center coreset (1%, cap 20,000) and PatchCore-lite scoring.
- Profile time and memory on the intended hardware; reduce resolution or bank size only through recorded config changes.
- Document deviations from PatchCore in `metadata()` and the report.

### Step 4 — Freeze, sealed evaluation, delivery (5 h)

- Freeze configs and both thresholds using normal validation only.
- Mark runs `final`, record config hash, split hash, and date.
- Open L2 once: compute image/pixel metrics, confidence intervals, per-defect summaries, overlays, failure analysis.
- Produce the reproducibility record and the offline demonstration.
- Update `STATUS.md` and `EXPERIMENT_TRACKER.md`.

## 7. M2–M5 implementation sequence

Each module follows the same five steps: generator/manifest → baseline method → measured experiment → failure analysis → report section. The detailed protocols are in `EXPERIMENT_PLAN.md` §7–§10.

### M2 — segmentation (6 h)

- SLIC + RAG + cut threshold; merge curve $N(\lambda)$.
- Region features and score per ADR-0007; normal reference from 167 fit images.
- Synthetic defect generator and exact masks on 42 evaluation images; geometric synthetic set for ASA/UE.
- K-Means ablation and contrast-loss measurement.
- Report shows maps before/after fusion and defects lost by merging.

### M3 — OCR (6 h)

- Font discovery, deterministic train/test split, glyph rendering and 40×40 normalization.
- Median filter, Otsu, morphology, 1-NN.
- Accuracy, confusion, robustness curves, rejection/coverage, latency.
- State clearly: digits only, synthetic, not an industrial OCR validation.

### M4 — video (10 h)

- Conveyor generator with exact masks and flow; five failure scenarios.
- Temporal difference, MOG2, KNN with identical cleaning.
- Shi-Tomasi + Lucas–Kanade with forward–backward check; EPE and coverage.
- MeanShift tracking with declared initialization; tracking IoU.
- FPS protocol and failure analysis.

### M5 — 3D (12 h)

- Stereo generator, SGBM, bad-pixel rates and depth RMSE.
- SfM two-view pipeline, angular and reprojection errors, no metric scale.
- Structured light: 4-step, 3 frequencies, unwrapping, phase-to-height calibration, height RMSE.
- ToF: noise model $\sigma_Z(Z)=\sigma_0+\alpha Z^2$, invalid/mixed/multi-path handling, cloud RMSE.

## 8. Data and leakage safeguards

- A single split-manifest module owns file assignment and stores relative paths plus hashes.
- A model-fitting API accepts only fit paths, never the dataset root.
- The validation loader exposes images and a normal label only; test masks are accessible only to evaluation.
- Assertions/logging verify that every training image belongs to `train/good` and every mask is read only by the evaluation path.
- Split-specific caches prevent accidental reuse of test-derived features.
- Do not inspect test defect examples to tune parameters before freezing. Exploratory visualisation for problem understanding must not drive configuration selection using known test outcomes.
- M2 never reads M1 test masks; its annotations are synthetic and generated from normal images.

## 9. Tests

| Test file | Scope |
|---|---|
| `test_data_integrity.py` | counts, formats, dimensions, image/mask pairing |
| `test_manifest.py` | SHA-256, version, licence, dataset_id, split hashes |
| `test_splits.py` | deterministic rebuild, seed recorded, sorted names |
| `test_no_leakage.py` | `fit()` rejects test paths; no `test/` access outside evaluation |
| `test_contracts.py` | `fit`/`score`/`metadata`; score direction; map shape and range |
| `test_metrics.py` | AUROC, AP, IoU, Dice, EPE, RMSE on known cases |
| `test_metrics_empty_mask.py` | empty GT mask: AUROC/AP correct, Dice excluded, FP area reported |
| `test_isolation.py` | no cross-module imports; no reading another module's runs |
| `test_reproducibility.py` | small run replayed with identical metrics within tolerance |

Guard tests are written before the methods, not after. The full suite must run on CPU in a few minutes; heavy runs are separate.

## 10. Resource practices

- CPU-first; use a GPU only if available without changing the protocol or comparisons.
- Frozen pretrained weights; no full fine-tuning.
- Moderate fixed resolution, bounded batch size, bounded memory bank.
- Extract features in batches; store only compact arrays needed for scoring.
- Measure fit/extraction/scoring time separately; record peak memory.
- Avoid broad grid search; at most 2–3 pre-declared configurations per method on normal validation.
- If a run exceeds the planned budget, reduce optional variants and preserve the full-protocol final evaluation.

## 11. Definition of done

A module is `completed` only when:

1. its experiments run from a documented command;
2. results are saved under `outputs/runs/<module>/<run_id>/`;
3. metrics are computed by code, not by hand;
4. limitations are written where the result is shown;
5. conclusions are supported by measured values, with intervals where the sample allows;
6. `STATUS.md` and `EXPERIMENT_TRACKER.md` are updated with the run IDs.

A module with code but no recorded run is `in_progress`, not `completed`.

## 12. Phase B (after the exam)

Implement incrementally after the academic deliverable: modular train/infer/evaluate layers, standalone inference, REST API, modern non-Streamlit frontend, expanded tests, centralized configuration/logging, latency/memory benchmarks, optional ONNX measured against the same baseline, progressive dataset support, diagrams and demo video. Phase B items are not Phase A gates and never retroactively change Phase A results.
