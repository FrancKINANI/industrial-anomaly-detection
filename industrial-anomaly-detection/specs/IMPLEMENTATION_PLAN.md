# Implementation Plan

**Status:** Planning only; no code implementation or dataset download in this specification update.
**Repository target:** [FrancKINANI/industrial-anomaly-detection](https://github.com/FrancKINANI/industrial-anomaly-detection) (currently empty; use as the public portfolio home when implementation begins).

## 1. Phase A implementation plan — Academic MVP

Deliver the scientific workflow first: a working comparison, correct training/evaluation separation, saved evidence, and a minimal offline demonstration. Avoid premature service infrastructure.

## 1.1 Suggested MVP structure

```text
industrial-anomaly-detection/
  specs/
    PROJECT_SPEC.md
    LEARNING_PLAN.md
    EXPERIMENT_PLAN.md
    IMPLEMENTATION_PLAN.md
    DECISIONS.md
  configs/                 # small, versioned experiment settings
  src/
    data/                   # path discovery, manifest, split checks
    features/               # HOG/LBP and CNN feature extraction
    methods/                # OC-SVM, nearest-neighbor, PatchCore
    evaluation/             # metrics, masks, overlays, summaries
  outputs/                  # generated metrics, logs, overlays (not source data)
  reports/                  # report, figures, and presentation assets
  tests/                    # small checks for splits, masks, metrics, and score shapes
  README.md                 # MVP overview, setup, experiment commands, measured results, limits
  pyproject.toml            # environment and dependency metadata
  .gitignore                # dataset, caches, and generated artifacts
```

Do not create implementation directories during this specification task; this layout describes the Academic MVP target. Phase B architecture is specified separately below.

## 2. Core modules and responsibilities

1. **Configuration:** centralize category, image size, seed, split fraction, preprocessing, method parameters, thresholds, and output paths. Keep configs human-readable and version controlled.
2. **Dataset manifest:** discover the official folder layout, validate expected folders/counts, associate images with labels, and associate masks only for evaluation. Persist deterministic train-fit and normal-validation file lists. Fail loudly on missing/duplicate files or unexpected mask matches.
3. **Preprocessing:** transform RGB/grayscale images using method-specific but recorded pipelines; preserve original image dimensions and mask alignment metadata. Use nearest-neighbor for binary-mask resizing.
4. **Feature extraction:** HOG/LBP local descriptors; frozen ResNet18 intermediate features; shared patch-grid alignment utilities where appropriate. Save feature metadata and avoid recomputing where practical.
5. **Scoring methods:** fit One-Class SVM on normal fit features; build frozen ResNet normal patch bank; build PatchCore memory and deterministic coreset. Expose a common interface returning image score and optional anomaly map.
6. **Evaluation:** keep test labels/masks in an evaluation-only loader. Produce metrics, thresholded decisions, per-image predictions, defect-type summaries, and overlays. Assert that training/validation code never requests test masks.
7. **Run logging:** write config snapshot, environment, seed, split manifest, timings, outputs, and any warnings to a run directory. Do not overwrite a prior run; use unique or explicitly versioned run IDs.
8. **Minimal demonstration:** provide one simple offline path (script or notebook) that displays an image, produces a score and heatmap, and explains interpretation. It is not a service or frontend.
9. **Project presentation:** maintain an MVP README, setup/run instructions, saved result tables and overlays, dataset placement notes, and educational-use limitations.

## 2. MVP method interface

Each method should support:

- `fit(normal_fit_images)` — uses only the declared normal fit split.
- `score(images)` — returns one anomaly score per image and, when supported, a spatial anomaly map.
- `metadata()` — returns method name, version/weights, parameters, and resource details.

Keep thresholding outside the model scorer. Calibrate thresholds from normal validation scores/maps in a separate evaluation utility. Avoid passing labels, defect type, or masks to the method API.

## 3. Four-week implementation sequence

### Week 1: data audit and scaffolding

- Create the eventual source/config/output structure and environment notes.
- Implement file discovery, split manifest, count checks, image/mask alignment checks, and visualization of samples.
- Freeze seed and split file lists. Confirm the test set and masks are isolated from fitting code.
- Create no model fitting until the data protocol passes.

### Week 2: classical baseline

- Implement the minimal grayscale/local patch preprocessing required.
- Extract HOG and LBP features and visualize examples.
- Fit feature scaler and One-Class SVM on normal fit data only.
- Produce image scores and patch score maps; log the first exploratory outputs.

### Week 3: frozen features and PatchCore

- Add pretrained ResNet18 feature extraction and a bounded normal patch bank.
- Implement nearest-neighbor scoring and spatial reconstruction.
- Add deterministic coreset reduction for PatchCore-style comparison; record differences from the reference method.
- Profile time and memory on the intended hardware; reduce resolution or bank size only through recorded config changes.

### Week 4: final evaluation and delivery

- Freeze configurations and thresholds using normal validation only.
- Enable evaluation-only access to official test labels and masks; compute all agreed metrics once.
- Generate per-image outputs, defect summaries, overlays, failure analysis, and reproducibility report.
- Produce README quickstart, architecture sketch, clear CLI examples, curated visual evidence, and a short screen-recording or static demo sequence if time permits.
- Check the report against success criteria and remove unsupported performance claims.
- Perform a clean-environment reproduction from documented setup steps before calling the repository portfolio-ready.

## 4. Data and leakage safeguards

- A single split-manifest module owns file assignment and stores relative paths plus a hash/checksum where practical.
- A model-fitting API accepts only fit paths, not the whole dataset root.
- Validation loader exposes images and a normal label only; test masks are accessible only to evaluation.
- Add assertions/logging that each training image belongs to `train/good` and each mask is read only by the evaluation path.
- Use split-specific caches to prevent accidental reuse of test-derived features.
- Do not inspect test defect examples to tune parameters before freezing. Exploratory visualization of the dataset for initial problem understanding must not drive configuration selection using known test outcomes.

## 5. Resource practices

- Prefer CPU-compatible libraries and frozen weights; avoid full CNN fine-tuning.
- Start with a moderate fixed resolution and bounded batch size and memory bank.
- Extract feature tensors in batches; store only compact arrays needed for subsequent scoring.
- Measure wall-clock fit/extraction and scoring separately; record peak memory if supported.
- Avoid a broad grid search. If a run exceeds the planned budget, reduce optional variants and preserve full-protocol final evaluation.

## 6. Validation checklist before final evaluation

- File counts and split paths match the data protocol.
- Transform and mask alignment are verified on visual samples.
- Re-running the split builder with the same seed yields identical lists.
- No fit function accepts labels, defect types, or masks.
- Normal validation threshold is reproducible and configuration is frozen.
- All three methods return compatible score directions and documented output shapes.
- Metrics handle all-zero normal masks and resize masks correctly.
- Evaluation exports raw per-image outputs and can regenerate summary tables and overlays.

## 7. Phase A engineering minimum

- Keep the repository self-explanatory: meaningful module boundaries, typed/documented public functions where useful, helpful error messages, configuration examples, and outputs that do not overwrite source data.
- Add focused automated checks for split integrity, mask pairing, metric behavior, score/map shapes, deterministic splitting, and a guard that fitting never receives test masks. Keep the suite small enough for the four-week timebox.
- Document environment setup, dataset acquisition/placement, configuration, the main experiment command, and minimal demo. Include one lightweight smoke path if feasible.
- Record dependency versions or bounds and pretrained weight identifiers. Exclude dataset images/masks, caches, checkpoints, and machine-specific outputs from Git.
- Check dataset terms and attribution requirements before documenting redistribution. Do not commit MVTec data or masks. Add a project license only after confirming its compatibility with the dataset and dependencies.
- Never commit credentials, tokens, private paths, dataset files, or unverified metric claims.

## 8. Phase B roadmap — Portfolio Engineering Edition

Implement after the exam, incrementally:

1. Refactor data, preprocessing, model adapters, training, inference, and evaluation into modules with explicit contracts. Keep inference independent of notebooks.
2. Centralize configuration; validate paths, image types/sizes, and config values; return clear errors; add structured logging and traceable run IDs/artifacts.
3. Expand unit and integration tests for data contracts, model adapters, train/evaluation access boundaries, inference outputs, and API behavior.
4. Wrap standalone inference in a REST API. Add a modern frontend that consumes the API; do not use Streamlit.
5. Benchmark latency and memory with documented hardware, warm-up, repetitions, and batch sizes. Explore ONNX only as an optional measured optimization.
6. Add category/dataset abstractions progressively. Validate each new dataset's terms, layout, labels, masks, and split protocol before comparison.
7. Add technical/data-flow diagrams, API documentation, screenshots or video demo, limitations, and a maintained roadmap.

These items are not MVP gates. Do not build cloud deployment, authentication, a database, Docker, or real-time guarantees unless a later portfolio need justifies them. Preserve leakage safeguards and evidence standards in every phase.
