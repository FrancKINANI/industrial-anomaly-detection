# Learning Plan

**Version:** 3.0 · **Status:** planning only, no experiment executed
**Learner:** solo AI-track student catching up on Computer Vision
**Target scope:** M1–M5. Learning depth follows available time; the scope is not reduced in advance.
**Pace:** 13–15 h/week over ~6 weeks (~84–90 h estimated). The estimate is a planning input, not a delivery guarantee.
**Principle:** each concept supports a runnable experiment and leaves a reusable artifact. Phase B is not part of the academic budget.

---

## 1. Outcomes

By the end, the student should be able to:

- explain image representation, filtering, and local descriptors;
- compare handcrafted features with frozen pretrained CNN features;
- describe one-class anomaly detection and nearest-neighbour patch scoring;
- distinguish image-level detection from pixel-level localization and choose metrics accordingly;
- define and defend a threshold calibrated without test data;
- explain segmentation, template OCR, motion/flow/tracking, and 3D acquisition principles;
- recognize where a synthetic result stops being evidence about the real world;
- reproduce a run from its configuration and report the real status of each module.

## 2. Six-week learning sequence

| Week | Study focus | Guided practice | Exit artifact | Hours |
|---|---|---|---|---:|
| 1 — Images, protocol, classical features | pixels, RGB/grayscale, resolution, luminance, contrast, histograms; MVTec layout; anomaly detection vs supervised classification; leakage and controls; HOG gradients; LBP texture; One-Class SVM | build manifest and split; integrity checks without fitting; local HOG/LBP baseline; score distributions on normal validation | frozen split; first M1 baseline run | 14 |
| 2 — Deep features and memory methods | CNN feature maps and receptive fields; frozen ResNet18; patch embeddings and NN distance; PatchCore memory/coreset | ResNet18 patch bank; PatchCore-lite; profiling time and memory | two deep M1 methods | 14 |
| 3 — Evaluation and sealed test | image/pixel AUROC, AP, Dice/IoU; threshold conventions; uncertainty from small samples; error analysis | calibrate image and pixel thresholds on validation; freeze; one sealed evaluation; overlays and failure analysis | M1 `final` run and error analysis | 14 |
| 4 — Segmentation and OCR | SLIC, RAG, cut threshold, region features, K-Means; templates, median filter, morphology, 1-NN | M2 pipeline and synthetic GT; M3 pipeline and robustness | M2 and M3 runs | 14 |
| 5 — Motion and stereo | temporal difference, MOG2, KNN; Lucas–Kanade and forward–backward check; MeanShift; stereo geometry and SGBM | M4 background/flow/tracking; M5 stereo | M4 run; M5 stereo run | 14 |
| 6 — Active 3D and synthesis | structured light, phase unwrapping, ToF noise; scientific writing and oral defence | M5 structured light, ToF, SfM; report, figures, clean reproduction | M5 runs; report; `STATUS.md` | 14 |

Weeks are indicative. If a week slips, reduce optional variants inside the current module; do not silently move the sealed evaluation.

## 3. Weekly study loop

Allocate roughly 3–5 h to concepts and reading, 6–8 h to experiments, and 1–2 h to notes and explanation. At the end of each week, write a one-page explanation in your own words and name one unresolved question. Save it as documentation when it improves the repository: learning notes become reusable evidence, not private scratch work.

## 4. Questions the student should be able to answer

- What changes when a model learns only from normal examples?
- Why can a global HOG/LBP descriptor detect an unusual bottle but fail to locate a small defect?
- What do intermediate CNN feature maps preserve or discard?
- How does a nearest-neighbour distance become a local anomaly score, and how is it aggregated?
- Why does PatchCore store normal patch features, and what is traded off when the memory is reduced?
- Why can pixel AUROC look strong while a useful defect boundary is poor?
- How can a threshold be chosen without test defects, and what uncertainty follows from 42 normal images?
- Why is the pixel threshold distribution different from the image threshold distribution?
- When does a segmentation look clean but fail to detect a defect?
- Why does a template OCR need disjoint fonts, and what does its accuracy not prove?
- Why does background subtraction absorb an immobile object?
- Why does Lucas–Kanade need corners, and what does the forward–backward check measure?
- Why does stereo error grow with $Z^2$, and why does monocular SfM have no metric scale?
- What exactly does the ToF noise model specify: variance, standard deviation, or neither?

## 5. Study resources

- [MVTec AD paper](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf) for dataset design and annotations.
- [PatchCore paper](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf) for memory-bank anomaly detection.
- Official documentation of OpenCV, scikit-image, scikit-learn, and PyTorch for the exact functions used.
- Read only the sections needed for the current week's exit artifact; record the reference in the run notes.

## 6. Phase B learning roadmap (after the exam)

Modular software design, separation of training and standalone inference, REST API design, modern frontend integration (excluding Streamlit), unit/integration testing, centralized configuration and logging, error handling, latency/memory profiling, ONNX, and progressive multi-category support. Add one capability at a time with a documented interface, tests, and evidence.

## 7. Portfolio communication

Prepare a 30-second explanation and a 3-minute technical walkthrough. Cover the industrial problem, why normal-only learning matters, how the three methods differ, how leakage was prevented, what the measured results show with their uncertainty, and where the prototype should not be trusted. Draft a resume bullet only after final measurements exist; include methods and a measured outcome only when verified. A modest, well-controlled result explained honestly is more credible than inflated performance language.
