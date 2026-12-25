# Experiment Plan

**Version:** 3.3
**Status:** specification (v3.3). M1 executed: three methods, frozen thresholds, one sealed L2 evaluation recorded; measured values in `docs/M1_RESULTS.md`. M2 executed: E1–E5 runs recorded; measured values in `docs/M2_RESULTS.md`. R1 robustness extension executed in its declared synthetic scope: four `final` R1 v1.0 runs archived (`results/R1/`, `docs/ROBUSTNESS_RESULTS.md`, see §14) and four `final` R1.1 reference runs (`results/R1_1/`, `docs/ROBUSTNESS_RESULTS_R1_1.md`, `tau_N3` calibrated on 28 calibration bases disjoint from the 14 evaluation bases); R1 never reads the sealed M1 test and does not modify M1/M2 official results. This plan stays normative. M3–M5 `not_started`; M3 starts only after the M2 and R1 analyses.
**Normative role:** this file is the English technical reference for experiments. It must not contradict `PROJECT_SPEC.md`; the French documents explain and operate it.
**Companion documents:** `DATA_PROTOCOL.md` (data), `EVALUATION.md` (metric conventions), `REPRODUCIBILITY.md` (run record).

---

## 1. Research question and hypotheses

**Question (M1).** On MVTec AD `bottle`, how do a local handcrafted-feature One-Class SVM, frozen ResNet18 nearest-neighbour features, and a compact PatchCore variant compare for normal-only image anomaly detection and pixel-level localization under a laptop-scale budget?

**Hypotheses.** These are hypotheses, not expected conclusions. The test set is small; report observations without overclaiming.

- **H1.** Frozen local CNN features will localize better than local HOG/LBP features because pretrained representations retain richer texture and context, at additional compute cost.
- **H2.** The ResNet18 nearest-neighbour baseline will improve over HOG/LBP with limited fitting effort, though ImageNet features may not represent subtle industrial defects.
- **H3.** A representative normal patch memory (PatchCore-lite) will improve or stabilize localization; a smaller coreset will reduce memory and may reduce accuracy.
- **H4.** The methods will have different failure profiles across defect size and type, so aggregate metrics alone will not explain practical behaviour.

**Module questions.** Each course module has one question, stated in §7–§10. A module that cannot answer its question reports the limitation instead of a proxy.

## 2. Data, splits, and access

The complete data specification is in `DATA_PROTOCOL.md`. The experimental rules are:

- M1 uses the official MVTec AD `bottle` split: 209 `train/good`, 20 `test/good`, 63 defective test images.
- The 209 normal training images are split deterministically into **167 fit / 42 normal validation**, `seed = 20260110`, names sorted before sampling.
- Fit only on the 167. Use the 42 normal validation images only for pre-declared choices and threshold calibration. They are not an independent test set.
- The official test is accessed at three levels: **L0** (integrity checks only), **L1** (frozen protocol, test still closed), **L2** (single final evaluation). See ADR-0002.
- Masks are loaded only at L2 by `evaluation/`. Defect type and folder name never enter a model.
- M2–M5 never read the M1 test split or its masks. They use their own declared datasets (`DATA_PROTOCOL.md` §5–§8).

## 3. Method-specific scientific protocol (M1)

| Approach | Mechanism | Protocol and evidence |
|---|---|---|
| Local HOG/LBP + One-Class SVM | Handcrafted gradient/texture descriptors on a fixed patch grid; a one-class decision function scores deviation from the normal feature distribution; local scores form a map. | Fit scaler and OC-SVM on normal fit patches only; calibrate on normal validation only; report image/pixel metrics, latency, failure examples. |
| Frozen ResNet18 features | Intermediate ImageNet feature maps; test patch embeddings compared to a normal patch bank by nearest-neighbour distance. | Freeze weights; predeclare layers and transforms; build the bank from fit normals only; aggregate distances to an image score; report the same metrics and the ImageNet domain gap. |
| PatchCore-lite | A representative normal patch memory with deterministic coreset reduction; nearest-neighbour scoring. | Document every deviation from the paper; fit memory on fit normals only; tune only on normal validation; record memory size, latency, metrics, failures. |

For every run, save the exact configuration, split ID, per-image scores and maps, and run metadata. Do not claim superiority unless final measurements support it.

## 4. M1 methods in detail

### 4.1 Local HOG/LBP + One-Class SVM

**Input and grid.**

- Convert to grayscale; resize to 256×256 with bilinear interpolation (declared; no crop).
- Patches of 64×64 px, stride 32 px, fully inside the image → 7×7 = 49 patches per image.

**Descriptors.**

- HOG per patch: 8×8 cells, 2×2-cell blocks, 9 orientations, L2-Hys normalization → 7×7 blocks × 4 cells × 9 bins = **1764** dimensions.
- LBP per patch: uniform, $P=8$, $R=1$, 10-bin normalized histogram over an 8×8 cell grid → 64 cells × 10 = **640** dimensions.
- Concatenate HOG and LBP → 2404 dimensions. The combination is justified by complementary information (gradient/shape vs local texture); a HOG-only and an LBP-only ablation are run on normal validation to check that the combination is not harmful.

**Fitting.**

- Standardize features with a scaler fit on the 167 fit images' patches only.
- One-Class SVM with RBF kernel; candidate `nu ∈ {0.05, 0.1}`, `gamma="scale"`; at most these two configurations are compared on normal validation.
- Anomaly score per patch = `-decision_function` (higher = more anomalous).

**Aggregation and map.**

- Image score = **maximum** patch score (declared primary aggregation).
- Patch map: 3×3 average on the 7×7 grid, bilinear upsample to 256×256, then bilinear upsample to native resolution; Gaussian smoothing $\sigma=4$ px at native resolution.
- The map is a low-resolution interpolation, not a pixel-accurate segmentation; this is stated with every map.

### 4.2 Frozen ResNet18 nearest-neighbour features

- Input: RGB 256×256, ImageNet normalization; ResNet18 in eval mode, gradients disabled.
- Layers: `layer2` (128 channels, 32×32) and `layer3` (256 channels, 16×16). Upsample `layer3` bilinearly ×2 to 32×32 and concatenate → 384 channels at 32×32 = **1024 patch locations** per image.
- Apply 3×3 average pooling on the feature grid (local neighbourhood smoothing) before scoring.
- L2-normalize each location embedding. Distance = Euclidean distance (equivalent ranking to cosine after normalization).
- Normal bank: patches from the 167 fit images only, deterministic reservoir cap **20,000 patches**, seed recorded. No validation or test patch enters the bank.
- Patch score = distance to the nearest normal patch ($k=1$).
- Image score = maximum patch score; map reconstructed as in §4.1.

### 4.3 PatchCore-lite

- Same backbone, layers, input size, and patch grid as §4.2 (documented deviation from the paper's WideResNet50).
- Candidate memory = all fit-normal patch embeddings (167 × 1024 = 171,008).
- Deterministic greedy k-center coreset targeting **1%** of candidates, capped at **20,000** patches; initialization at the patch farthest from the candidate mean; seed recorded.
- Score = cosine distance to the nearest coreset entry. **No local re-weighting** (documented simplification).
- **Naming:** results are labelled **PatchCore-lite (ResNet18)**, never "PatchCore". Promotion to a faithful reproduction requires the reference backbone, re-weighting, and equivalence checks; until then the name stays `lite`.
- Memory: report bank size (patches × dimensions × 4 bytes), peak RAM, fit time, and scoring time. A cap breach fails the run rather than silently reducing the bank.

### 4.4 Common rules

- All three methods expose `fit` / `score` / `metadata`; thresholding stays outside.
- Same native-resolution evaluation for all: score maps are upsampled to native, masks are never upsampled (they are used at native resolution); if a mask must be resized, nearest-neighbour only.
- No test-time augmentation, no defect-specific preprocessing, no per-image threshold.
- Image score aggregation is `max` for all three; any alternative aggregation is a declared sensitivity analysis, not a silent choice.

## 5. Threshold calibration and freezing

The complete convention is in ADR-0004 and `EVALUATION.md` §2. Summary:

- **Image threshold** $\tau_{img}$: 95th percentile of the 42 normal validation image scores, linear interpolation between order statistics; positive if `score >= tau`. Report the bootstrap interval of $\tau_{img}$ and the number of validation images at or above it (typically 3/42).
- **Pixel threshold** $\tau_{pix}$: for each of the 42 normal validation maps at native resolution, compute the 99.5th percentile of its pixels; take the median across images. Report the median and IQR false-positive area per normal image. This is **not** the pooled 95th percentile of all pixels, which would flag ~5% of normal surface.
- Sensitivity: Dice/IoU also at 99th and 99.9th percentile conventions, reported as a curve.
- Freeze: both thresholds, their convention, config hash, split hash, and date are written before L2. No recalibration on test.
- A post-freeze change motivated by test results becomes an `exploratory` run and never replaces the `final` result.

## 6. Metrics and comparisons (M1)

Use the definitions, units, aggregation, and exclusions of `EVALUATION.md` §3.

- Image level: AUROC, AP, confusion matrix at $\tau_{img}$, precision/recall/F1, recall per defect group, false-alarm rate on the 20 normal test images.
- Pixel level: pixel AUROC, pixel AP, Dice and IoU at $\tau_{pix}$ over the 63 defective images, false-positive area on the 20 normal images, per-defect-group summaries.
- All-zero masks: contribute to AUROC/AP as negatives; Dice/IoU are undefined and excluded, with false-positive area reported separately.
- Confidence intervals: stratified bootstrap, 1000 resamples, 2.5–97.5 percentiles. Do not rank methods whose intervals overlap.
- Cost: fit, extraction, and scoring time; latency median and 95th percentile over ≥30 images after warm-up; peak memory; declared hardware.
- Comparison table: one row per method with image and pixel metrics, threshold policy, memory, latency, and the run IDs. No favourable metric selection.

## 7. M2 — segmentation experiments

**Question.** To what extent does superpixel segmentation plus region merging represent and localize visually atypical zones on a bottle?

**Configuration.** SLIC $K\approx300$, $m=10$, 10 iterations, connectivity pass; RAG on LAB mean distance; cut threshold $\lambda$ from a 20-value log-spaced grid. Region features and score: ADR-0007 §Révision.

| ID | Experiment | Data | Metrics | Conclusion allowed |
|---|---|---|---|---|
| M2-E1 | Segmentation quality | synthetic geometric set (100 images, known boundaries) | ASA, undersegmentation error, compactness | quality of the segmentation algorithm on known GT only |
| M2-E2 | Merge curve and stability | 42 MVTec normal evaluation images | $N_{regions}(\lambda)$, compactness, region overlap between seeds | effect of merging; no GT claim on real images |
| M2-E3 | Region anomaly score and localization | 126 synthetic-defect images built on the 42 normal images | pixel AUROC/AP, proposal precision/recall at IoU ≥ 0.5 | localization on synthetic defects, not on MVTec defects |
| M2-E4 | K-Means ablation | synthetic-defect images | $\Delta E_{76}$ loss on defect pixels for $K \in \{4,8,16,32\}$ | what quantization destroys; never a detector input |
| M2-E5 | Cost | 42 normals | SLIC+RAG time per image | feasibility only |

**Required comparison.** Score maps before and after fusion, showing defects lost by merging. A clean segmentation with a low localization AUROC is reported as such.

## 8. M3 — OCR experiments

**Question.** Can a template-based pipeline recognize printed digits under controlled font, rotation, and noise changes, and where does it fail?

**Configuration.** Digits 0–9 only; 8 font families split 5 train / 3 test; 40×40 normalized tiles; median filter; Otsu threshold; open then close; 1-NN. Full generation parameters in `DATA_PROTOCOL.md` §6.

| ID | Experiment | Data | Metrics | Conclusion allowed |
|---|---|---|---|---|
| M3-E1 | Nominal accuracy | test set, no added noise | micro/macro accuracy, 10×10 confusion, top-3 | synthetic digit recognition on held-out fonts |
| M3-E2 | Rotation robustness | 3 angles | accuracy vs angle | sensitivity to rotation |
| M3-E3 | Noise robustness | Gaussian $\sigma \in \{0,10,25\}$; salt-and-pepper 0/1/3% | accuracy vs noise | sensitivity to noise |
| M3-E4 | Rejection behaviour | calibration + test | rejection rate, coverage, conditional accuracy | effect of the rejection threshold |
| M3-E5 | Latency | ≥1000 characters | ms/character median and 95th | cost only |

**Required statement.** High accuracy on synthetic digits does not validate reading a real printed bottle code. M3 is a pedagogical demonstration of the shapes/OCR chain, not an industrial OCR validation. Undetected characters are errors, never removed from the denominator.

## 9. M4 — video and motion experiments

**Question.** How do temporal difference, MOG2, and KNN compare for moving-object detection, how reliable is Lucas–Kanade flow on a known translation, and how does MeanShift tracking behave under failure scenarios?

**Configuration.** 320×240, 25 fps, 100 frames, 5 sequences per scenario; exact object masks and flow; five failure scenarios. Parameters in `DATA_PROTOCOL.md` §7.

| ID | Experiment | Data | Metrics | Conclusion allowed |
|---|---|---|---|---|
| M4-E1 | Background comparison | identical sequences, identical morphology | mask IoU, precision, recall per scenario | ranking of the three background methods under this simulation |
| M4-E2 | Optical flow | base and fast sequences | EPE (px), coverage, forward-backward rejection rate | flow accuracy on known synthetic translation |
| M4-E3 | Tracking | all scenarios | tracking IoU per frame | MeanShift behaviour, including failures |
| M4-E4 | Failure analysis | immobile, lighting, fast, occlusion, similar colours | per-scenario metrics and qualitative frames | failure modes and their causes |
| M4-E5 | Speed | 100 frames, 10 warm-up, 3 runs | FPS median | cost on declared hardware only |

Occluded pixels are marked non-evaluable and excluded from IoU denominators; they are not counted as errors. The three background methods share the same cleaning so the comparison isolates the background model.

## 10. M5 — 3D vision experiments

**Question.** Which 3D acquisition principle recovers depth or height on a controlled scene, with what error, and under which physical assumptions?

**Configuration.** Stereo, SfM, structured light, and ToF parameters in `DATA_PROTOCOL.md` §8.

| ID | Experiment | Data | Metrics | Conclusion allowed |
|---|---|---|---|---|
| M5-E1 | Stereo SGBM | 10 synthetic rectified pairs | bad-pixel 1/3 px, disparity RMSE, depth RMSE (mm), coverage, per-$Z$ error | stereo accuracy under known calibration; no real-sensor claim |
| M5-E2 | SfM two-view | 5 controlled pairs | rotation error (°), translation-direction error (°), reprojection RMSE (px), inlier rate, points | relative pose and reprojection; no metric scale |
| M5-E3 | Structured light | 10 height maps, 3 frequencies | height RMSE (mm), max error, coverage, SNR sensitivity | phase-to-height accuracy under simulation |
| M5-E4 | ToF | 10 scenes | cloud RMSE (mm), bias per $Z$ bin, invalid rate | error under the declared noise model only |

**Required precision.** The ToF noise model is a standard deviation: $\sigma_Z(Z)=\sigma_0+\alpha Z^2$ with units (mm, mm/m²). Invalid pixels, mixed pixels, and multi-path outliers are reported, not silently imputed. No result is written in metres when the scale is unobservable (SfM).

## 11. Run classes, stopping rule, and evidence

| Class | Purpose | Citable as a result |
|---|---|---|
| `exploratory` | free exploration, debugging | no |
| `validation` | pre-declared choices, threshold calibration on normals | no (not test performance) |
| `final` | frozen config, sealed test, one execution | yes |
| `reproduction` | re-execution of a `final` run | yes, as a variability control |

**R1 exception.** For the R1 robustness benchmark only, `final` denotes a run of the
pre-declared R1 configuration on the `synthetic_dataset` robustness set (no sealed
test; see §14). R1 `final` runs are never M1 final sealed-test runs and are never
combined with M1 official metrics.

**Stopping rule.** Stop optional tuning when the planned comparisons run end-to-end or when they threaten the reporting block. Required evaluation and error analysis take priority over additional variants. A module that runs out of time is reported at its real status (`not_started`, `in_progress`, `partially_completed`), with the missing experiments named.

**Evidence bundle per run.** `config.yaml`, `metadata.json`, `metrics.json`, `per_item.csv`, `maps/` or `figures/`, `log.txt`, `summary.md`; the command and the config hash must reproduce the numbers.

## 12. Reproducibility record

Record: dataset version/source and integrity check; split seed and hash; package versions; OS/CPU/RAM; pretrained weight ID; transforms; layers; all hyperparameters; metric implementation; threshold method; runtime method; seeds; exact commands. Save raw per-image scores and maps sufficient to regenerate tables and overlays. Never modify source images or masks.

## 13. Phase B (after the exam)

Formalize repeatable latency/memory benchmarks across hardware and optimization settings; compare ONNX only against the same baseline, inputs, and measurement procedure. Multi-category or multi-dataset comparisons require explicit split and protocol documentation. Phase B does not retroactively change Phase A results.

## 14. R1 — robustness extension (implemented and executed, synthetic scope)

**Goal.** Measure the robustness of the three M1 detectors and of the M2 region score
to controlled photometric degradations and blur, and test whether adding perturbed
`fit` copies to the normal bank improves that robustness. R1 does not modify the
official M1/M2 evaluations and never reads the M1 sealed test split or its masks.

**Data (v1.0 and v1.1).** `synth-bottle-robust-v1` and `synth-bottle-robust-v1.1`
(`synthetic_dataset` perturbations of MVTec `real_dataset` `train/good` normals;
synthetic exact masks from the M2 defect manifest; identical image and mask hashes).
Split derived from the M2 split (`mvtec-bottle-m2-v1`, seed `20260111`), defect seed
`20260112`, condition seed `20260131`. Counts: 84 `fit_augmented` (84 distinct `fit`
sources, one perturbed copy each, 14 per perturbation over 6 perturbations), 98
`eval_normal` (14 `eval_bases` × 7 conditions), 294 `eval_defect` (14 bases × 3
synthetic defect types × 7 conditions); 476 images, 294 masks, 770 files. v1.1
additionally declares 28 `calibration_bases` = exactly the 42 `normal_val` minus the
14 `eval_bases` (disjoint from evaluation; union = 42); the validation function and
runner refuse a manifest with missing, overlapping or wrongly sized calibration
bases. Perturbations are photometric and blur only (`clean`, `dark`, `uneven_light`,
`low_contrast`, `gaussian_noise`, `blur`, `combined`); no geometric/position/rotation
or specular-reflection perturbation. Masks are unchanged by these perturbations.

**Regimes and treatments.** `clean` bank (167 `fit` images) vs `augmented` bank
(167 + 84 = 251 images). M1 test-time treatments: `none`, `illum_norm`, `median3`.
M2 treatments: `raw`, `feature_illum_norm`. M2 keeps the frozen `lambda_ref`; in
R1.1 `tau_N3` is recalibrated per regime only on the 28 clean MVTec calibration
images (disjoint from the 14 evaluation bases, before opening any synthetic mask).
In archived v1.0 it was calibrated on all 42 `normal_val` images, which included the
14 evaluation bases (overlap reserve on v1.0 alert/proposal rates; threshold-independent
AUROC/AP remain valid).

**Two distinct thresholds (revision 2026-12-25).** Image score is the maximum of
N2 region scores, while region proposals use individual region scores; a threshold
on pooled region scores is therefore too low for image-level maxima and inflates
normal alert rates with the number of regions. The runner now calibrates per
regime, on the same 28 calibration images: `tau_region` = Q0.95 of pooled N2 region
scores (proposals) and `tau_image` = Q0.95 of per-image maximum N2 scores (28
maxima; image alerts). R1.1 archived runs used one `tau_N3` for both and are kept
unchanged; evaluating the separated thresholds requires a complementary experiment
(R1.2, not executed at this time).

**Metrics.** Per condition and treatment: image AUROC/AP (14 normals + 42 synthetic
defects), pixel AUROC/AP pooled over the 42 defect images with exact masks; M2 N1/N2
region-table pixel AUROC/AP, N2 max-score image diagnostic (AUROC, alert rate at
`tau_image`), and N3 proposal precision / image recall at `tau_region` (IoU >= 0.5). Results are
degradation curves by condition, with `augmented - clean` deltas for raw image AUROC.

**Bootstrap and statistical reserve (v1.1 reference; v1.0 archived).** The image-AUROC interval uses a block
bootstrap by source base: the 14 bases are resampled with replacement, drawing or
dropping all four images of a base (one normal + three synthetic defects) together,
which preserves within-base dependence. Intervals are reported only for raw image
AUROC (no pixel or treatment CI); with only 14 bases they remain wide and
indicative, so a small difference between conditions or methods must not be
over-interpreted. For M2 in R1.1, `tau_N3` is calibrated on the 28 disjoint
calibration images per regime, so alert rates and proposals are measured out of
calibration, but remain a diagnostic and not an industrial operating point; in
archived v1.0, calibration on 42 `normal_val` including evaluation bases adds the
overlap reserve on alert/proposal rates. M1 pixel AUROC/AP in R1 pool the 42
defective images only (no normal pixel negatives) and are not directly comparable
to the official M1 pixel AUROC.

**Run class and status (revised 2026-12-25).** R1 runs use module `R1`
(`outputs/runs/R1/<run_id>/`) and `run_class: final` inside their own pre-declared
benchmark; they are never final M1 sealed-test runs (`m1_official_test_used: false`,
`test_split_opened: false`, `m1_test_masks_opened: false`). Data generator, manifests
(v1.0 and v1.1), configurations (`configs/robust/r1_config.yaml` archived and
`configs/robust/r1_1_config.yaml` reference), runner and 9 robustness tests are
present. R1.1 reference runs (`hog-lbp`, `resnet-nn`, `patchcore-lite`, `m2`) are
recorded from clean tree `7e64136` (`git_dirty: false`) and copied into
`results/R1_1/`; archived v1.0 runs are in `results/R1/`. Measured values, indicative
CIs and limits are in `docs/ROBUSTNESS_RESULTS_R1_1.md` (reference) and
`docs/ROBUSTNESS_RESULTS.md` (archive); they only support the declared synthetic
scope (14 bases, photometric/blur perturbations), not an industrial robustness
claim. Changing only `tau_N3` leaves all threshold-independent M1/M2 AUROC/AP
identical to v1.0. Full French protocol, treatments and limits:
`docs/ROBUSTNESS_PROTOCOL.md`.

## Revision — 2026-12-24 (M2 execution)

Recorded deviations and operational precisions, declared in `docs/M2_RESULTS.md`:

- **E2 stability** compares neighbouring SLIC compactness settings ($m=9$ and $m=11$
  against $m=10$) by best-IoU region overlap, not different random seeds.
- **E4 K-Means** uses a single seed (`20260121`); the three-seed stability check
  mentioned in ADR-0008 was not run and is declared as a reserve, not claimed.
- **E2 λ grid** is log-spaced between the smallest strictly positive and the largest
  observed LAB RAG edge weights on the 42 M2 normal validation images (no masks);
  `lambda_ref` is the grid value nearest in log to the pooled median edge weight.
- **E1 ASA and UE** follow the standard definitions corrected in
  `docs/EVALUATION.md` §4 (dated revision).
- **Isolation** is unchanged: M2 never reads the M1 test split or masks, and its
  synthetic defect masks are opened only after `tau_N3` is calibrated on normal
  validation region scores.
