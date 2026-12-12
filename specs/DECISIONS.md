# Decision Log

**Version:** 1.2  
**Repository:** [FrancKINANI/industrial-anomaly-detection](https://github.com/FrancKINANI/industrial-anomaly-detection) (empty at planning time; intended public portfolio repository).

> **From v2.0 onward**, structured decisions are recorded as ADRs in
> [`docs/adr/`](../docs/adr/README.md) (French). This log remains the historical index
> of the v1.2 planning phase. D-01 to D-16 still apply; ADR-0001 extends D-01/D-03 with
> the course-coverage modules, and ADR-0018 supersedes the implicit scope of D-11/D-13
> by naming out-of-scope items explicitly.
>
> **Note v3.0 (2026-12-12).** The target scope is M1–M5. The 40–60 h figures in D-01,
> D-09 and D-11 describe the M1 core only and are no longer the project budget
> (~84–90 h estimated, see `docs/ROADMAP.md`). D-10 (local HOG/LBP patches) is
> mandatory, not a fallback. The revision sections of ADR-0001, ADR-0002, ADR-0004,
> ADR-0007 and ADR-0017 supersede the corresponding clauses here.

| ID | Decision | Rationale | Consequence / revisit condition |
|---|---|---|---|
| D-01 | Use MVTec AD `bottle` only. | A focused category gives enough complexity for detection and localization while staying within 4 weeks and 40–60 hours. | Results apply only to this category; add another only as optional stretch after required deliverables. |
| D-02 | Treat the task as normal-only anomaly detection. | The project question is whether defects can be detected without fitting on defective examples. | All fit-time data and learned statistics come from normal training images. |
| D-03 | Compare HOG/LBP + One-Class SVM, frozen ResNet18 features, and PatchCore. | This progression exposes handcrafted features, pretrained representations, and a patch memory-bank method. | Keep the comparison to these three required approaches; no CNN from-scratch branch. |
| D-04 | Use an internal deterministic split of official `train/good` for fitting and normal validation. | Normal-only validation enables limited choices and threshold calibration without using anomalous labels. | Save split filenames and seed. Validation remains part of the training pool conceptually and is not reported as independent test performance. |
| D-05 | Reserve the official test split for final evaluation. | It contains both normal and defective examples and avoids contaminating training decisions. | Freeze configs and thresholds before reading test outcomes. Evaluate once for the primary comparison. |
| D-06 | Restrict test ground-truth masks to localization evaluation and overlays. | Masks encode defect location and would leak target information if used during fitting or tuning. | Separate evaluation loader from model fit code; explicitly test access boundaries. |
| D-07 | Report both image-level and pixel-level metrics. | Image AUROC/AP measure detection; pixel metrics measure localization, a distinct task. | Include threshold-free and thresholded measures and explain threshold selection and pixel imbalance. |
| D-08 | Use a threshold calibrated on normal validation data. | Test anomalies cannot be used to choose an operating point without optimistic bias. | The resulting threshold controls only normal-score behavior approximately; disclose sensitivity and avoid claiming an optimal test threshold. |
| D-09 | Keep methods frozen/normal-only and CPU-first. | The project is educational, constrained to laptop-scale compute, and should emphasize experimental reasoning. | Use pretrained ResNet18 without fine-tuning; cap memory bank and image size. Record hardware/runtime. |
| D-10 | Make localization explicit for the classical approach via local patches. | A single global descriptor does not naturally yield a spatial heatmap. | Use local HOG/LBP patch scores for fair pixel-level comparison; if time is short, report global descriptor as image-only and document the limitation. |
| D-11 | Keep the four-week Academic MVP distinct from post-exam engineering. | The MVP must protect scientific understanding, evaluation, error analysis, and a minimal demonstration. | REST API, modern frontend, extensive modularization/tests, ONNX, and multi-dataset support are Phase B roadmap items, not four-week obligations. |
| D-12 | Do not download data or implement code during this planning phase. | The current request is to produce specifications and explicitly defer both actions. | Next phase can select environment and data placement, then begin implementation after this spec is reviewed. |
| D-13 | Make the result portfolio-ready through an explicit two-phase trajectory. | The project should demonstrate scientific reasoning first, then professional engineering growth after the examination. | Phase A provides reproducible evidence and a minimal demo; Phase B adds service/UI architecture, broader tests, benchmarks, and technical documentation. |
| D-14 | Use the supplied empty GitHub repository as the intended public project home. | It gives the work a durable, reviewable destination. | Do not publish or change remote repository contents during this specification task; implementation and any publication happen in a later authorized phase. |
| D-15 | Use a minimal offline demonstration in Phase A; create a dedicated inference interface in Phase B. | The MVP needs a concrete demonstration without displacing experiments; the post-exam edition can establish a stable inference contract. | Phase A may use a simple script/notebook. Phase B separates inference from notebooks, provides REST API plus modern non-Streamlit UI, and tests the integration. |
| D-16 | Keep Phase A reproducible and Phase B extensible without inventing results. | Credible portfolio evidence requires traceable experiments and a truthful roadmap. | Save configs, splits, per-image outputs, metrics, latency, and limitations in Phase A; expand software quality and benchmarks in Phase B. |

## Roadmap

| Phase | Goal | Main outputs | Exit condition |
|---|---|---|---|
| A — Academic MVP, 4 weeks | Defensible normal-only anomaly detection/localization comparison on MVTec AD `bottle`. | OpenCV exploration, HOG/LBP + OCSVM, frozen ResNet18 features, PatchCore, shared metrics, error analysis, saved runs, minimal offline demo, setup/limitations README. | Results reproduced from saved config/split; no test leakage; latency and image/pixel metrics disclosed. |
| B — Portfolio Engineering Edition, post-exam | Evolve the MVP into maintainable, testable, demonstrable software. | Modular train/infer/evaluate layers, standalone inference, REST API, modern non-Streamlit UI, unit/integration tests, centralized config, validation/logging/errors, latency/memory benchmarks, optional ONNX, progressive datasets, diagrams/video. | Each capability has an explicit contract, tests, documentation, and measured evidence; roadmap distinguishes completed from planned work. |

## Open items for the implementation phase

- Confirm available hardware and preferred Python environment.
- Pick exact transforms and image size after inspecting the environment and the official dataset files.
- Select the ResNet18 layers and PatchCore reference/adaptation; document any simplification.
- Choose metric implementation and threshold rule in code, then freeze before final test evaluation.
- Decide the exact MVP demo format and saved artifact format during implementation.
- Define Phase B interfaces and sequencing after MVP results reveal the most useful engineering bottleneck.
- Check dataset and dependency terms before selecting repository licensing or committing any assets.

## References

- [MVTec AD official page](https://www.mvtec.com/research-teaching/datasets/mvtec-ad)
- [PatchCore paper](https://openaccess.thecvf.com/content/CVPR2022/papers/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.pdf)
- [scikit-learn OneClassSVM documentation](https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html)
