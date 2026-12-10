# Learning Plan: Phase A in Four Weeks

**Learner:** Solo AI-track student catching up on Computer Vision  
**Pace:** 10–15 hours/week, 40–60 hours total  
**Learning principle:** Each concept supports the four-week Academic MVP and leaves clear foundations for post-exam engineering; Phase B is not added to the 40–60-hour MVP.

## Outcomes

By the end, the student should be able to explain image representation and preprocessing; compare handcrafted descriptors with pretrained CNN features; describe one-class anomaly detection and nearest-neighbor patch scoring; distinguish image detection from pixel localization; interpret metrics and failure cases; and reproduce the comparison without using anomalous data during fitting.

## Week-by-week plan

| Week | Study focus | Guided practice | Exit artifact | Hours |
|---|---|---|---|---:|
| 1 — Problem, images, and protocol | Pixels, RGB/grayscale, resolution, luminance, contrast and histograms; MVTec layout; anomaly detection vs supervised classification; leakage and experimental controls | Inspect normal and anomalous examples only for understanding and later evaluation planning. Explore image dimensions, histograms, and defect masks without fitting a model. Write the split protocol before implementation. | Dataset map, visual exploration notes, frozen split/leakage plan, first project question | 10–15 |
| 2 — Classical vision and features | Convolution intuition; blur/denoising; Sobel/Canny; thresholding and segmentation; HOG gradients; LBP texture codes; One-Class SVM and its decision function | Compare original and filtered images, justify which operations help or harm bottle defects, visualize HOG/LBP features, fit a normal-only baseline, and inspect score distributions on normal validation data. | Classical baseline, parameter notes, first error hypotheses | 10–15 |
| 3 — CNN features and patch methods | CNN feature maps and receptive fields; transfer learning with frozen ResNet18; patch embeddings and nearest-neighbor distance; PatchCore memory bank and coreset concept | Extract features from intermediate layers, build a nearest-neighbor anomaly map, implement/adapt PatchCore with bounded memory, compare speed and map resolution. | Two deep feature methods running under the shared protocol | 10–15 |
| 4 — Evaluation and MVP delivery | Image/pixel AUROC, precision, recall, F1, thresholding, latency; uncertainty from small samples; error analysis and scientific communication | Freeze choices, evaluate on official test; produce metric tables and overlays; inspect false alarms and misses; save configurations/results; create a minimal offline demo and concise README; explain method choices and limitations. | Reproducible Academic MVP, results summary, error analysis, exam presentation | 10–15 |

## Weekly study loop

Allocate roughly 3–5 hours to concepts and reading, 5–8 hours to focused experiments, and 1–2 hours to notes and explanation. At the end of each week, write a one-page explanation in the student's own words and identify one unresolved question. Save the explanation as project documentation when it improves the repository, so learning notes become reusable evidence rather than private scratch work. Adapt the split within the weekly hour range: protect Week 4 evaluation and reporting time.

## Questions the student should be able to answer

- What changes when a model learns only from normal examples?
- Why can a global HOG/LBP descriptor detect an unusual bottle but fail to locate a small defect?
- What information do intermediate CNN feature maps preserve or discard?
- How does nearest-neighbor distance become a local anomaly score?
- Why does PatchCore store normal patch features, and what is traded off when the memory bank is reduced?
- Why can pixel AUROC look strong while a useful defect boundary is poor?
- How can the threshold be chosen without using test defects, and what limitation follows?
- Which failure modes arise from image alignment, reflections, small defects, interpolation, or ImageNet pretraining?

## Study resources

Use the [MVTec AD paper](https://www.mvtec.com/fileadmin/Redaktion/mvtec.com/company/research/datasets/mvtec_ad.pdf) for dataset design and annotations, the [PatchCore paper](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf) for memory-bank anomaly detection, and the official framework/library documentation selected during setup. Read only the sections needed for the weekly exit artifact.

## Phase B learning roadmap (after the exam)

Study modular software design, separation of training and standalone inference, REST API design, modern frontend integration (excluding Streamlit), unit/integration testing, centralized configuration and logging, error handling, latency/memory profiling, ONNX, and gradual multi-category/multi-dataset support. Add one capability at a time with a documented interface, tests, and evidence. These topics are not required in the four-week schedule.

## Portfolio communication practice

Prepare a 30-second project explanation and a 3-minute technical walkthrough. The walkthrough should cover the industrial problem, why normal-only learning matters, how the three methods differ, how leakage was prevented, what the measured results actually show, and where the prototype should not be trusted. Draft a resume bullet only after final measurements exist; include the methods, scale, and a measured outcome only when verified. A strong explanation of a modest, well-controlled result is more credible than inflated performance language.
