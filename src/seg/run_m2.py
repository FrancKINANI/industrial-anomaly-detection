"""Run M2 (SLIC + RAG + fusion + region score) experiments E1-E5.

Examples (DATA_ROOT must point to the folder containing ``mvtec/bottle``):
    DATA_ROOT=/data python -m seg.run_m2 --experiment e2
    DATA_ROOT=/data python -m seg.run_m2 --experiment e1
    DATA_ROOT=/data python -m seg.run_m2 --experiment e3
    DATA_ROOT=/data python -m seg.run_m2 --experiment e4
    DATA_ROOT=/data python -m seg.run_m2 --experiment e5
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import time
from pathlib import Path

import numpy as np
import yaml
from joblib import Parallel, delayed
from PIL import Image
from skimage.color import rgb2lab
from sklearn.metrics import roc_auc_score

from data.access import normal_image_paths
from data.manifest import sha256_file
from data.registry import get_dataset
from data.split import names_sha256
from data.synthetic.geom_shapes import validate_dataset as validate_geom_dataset
from data.synthetic.m2_defects import validate_manifest as validate_defect_manifest
from evaluation.m2_metrics import (
    asa,
    best_iou_overlap,
    bootstrap_mean_ci,
    compactness,
    region_table_pixel_metrics,
    undersegmentation_error,
)
from seg.common import (
    CONFIG_PATH,
    FREEZE_PATH,
    MANIFEST_DIR,
    REPO_ROOT,
    config_sha256,
    load_and_verify_freeze,
    load_config,
)
from seg.features import (
    RegionFeatureExtractor,
    RegionModel,
    build_rag,
    cut_rag,
    lambda_grid,
    segment_slic,
)
from seg.plots import heat_blend, line_chart, mask_rgb, save_panel_grid
from seg.quantize import (
    fit_palettes,
    load_mask,
    load_rgb,
    quantization_loss,
    sample_fit_lab_pixels,
)
from shared.run import RunRecord, make_run_id

DEFECT_TYPES = ("scratch", "blob", "tint")
MODULE = "M2"


# ---------------------------------------------------------------------------
# joblib workers (module-level so they are picklable)


def _fit_feature_worker(path: str, slic_cfg: dict, lam: float):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    extractor = RegionFeatureExtractor(rgb, lab=lab)
    _, f1 = extractor.features(labels)
    merged = cut_rag(labels, build_rag(lab, labels), lam)
    _, f2 = extractor.features(merged)
    return f1, f2


def _val_feature_worker(path: str, slic_cfg: dict, lam: float):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    merged = cut_rag(labels, build_rag(lab, labels), lam)
    extractor = RegionFeatureExtractor(rgb, lab=lab)
    _, f2 = extractor.features(merged)
    return f2


def _eval_worker(path: str, slic_cfg: dict, lam: float):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    extractor = RegionFeatureExtractor(rgb, lab=lab)
    dense1, f1 = extractor.features(labels)
    merged = cut_rag(labels, build_rag(lab, labels), lam)
    dense2, f2 = extractor.features(merged)
    return dense1, f1, dense2, f2


def _e2_worker(path: str, slic_cfg: dict):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    rag = build_rag(lab, labels)
    return labels.astype(np.int16), rag, compactness(labels)["mean"], int(labels.max()) + 1


def _stability_worker(path: str, slic_cfg: dict, lam: float, neighbors: list[int]):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    base_labels = segment_slic(rgb, **slic_cfg)
    baseline = cut_rag(base_labels, build_rag(lab, base_labels), lam)
    result = {}
    for neighbor in neighbors:
        changed = dict(slic_cfg)
        changed["compactness"] = float(neighbor)
        labels = segment_slic(rgb, **changed)
        merged = cut_rag(labels, build_rag(lab, labels), lam)
        result[int(neighbor)] = best_iou_overlap(baseline, merged)
    return result


def _e1_worker(image_path: str, label_path: str, slic_cfg: dict, lam: float):
    rgb = load_rgb(image_path)
    with Image.open(label_path) as handle:
        gt = np.asarray(handle)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    merged = cut_rag(labels, build_rag(lab, labels), lam)

    def metrics(partition: np.ndarray) -> dict:
        return {
            "asa": asa(partition, gt),
            "undersegmentation_error": undersegmentation_error(partition, gt),
            "compactness": compactness(partition)["mean"],
            "n_regions": int(partition.max()) + 1,
        }

    return {"n1": metrics(labels), "n2": metrics(merged)}


def _e4_worker(image_path: str, mask_path: str, centroids: dict, ring_width: int):
    rgb = load_rgb(image_path)
    mask = load_mask(mask_path)
    return quantization_loss(rgb, mask, centroids, ring_width=ring_width)


# ---------------------------------------------------------------------------
# helpers


def _clean(value):
    if isinstance(value, dict):
        return {str(key): _clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


def _chunks(items: list, size: int):
    for start in range(0, len(items), size):
        yield items[start : start + size]


def _distribution(values) -> dict:
    array = np.asarray(values, dtype=np.float64)
    return {
        "n": int(array.size),
        "mean": float(array.mean()),
        "median": float(np.median(array)),
        "q25": float(np.quantile(array, 0.25)),
        "q75": float(np.quantile(array, 0.75)),
        "min": float(array.min()),
        "max": float(array.max()),
    }


def _versions() -> dict:
    from importlib.metadata import version

    names = [
        "numpy",
        "scikit-learn",
        "scikit-image",
        "scipy",
        "opencv-python-headless",
        "pillow",
        "joblib",
    ]
    return {name: version(name) for name in names}


def _m2_context(args):
    if not args.data_root:
        raise SystemExit("DATA_ROOT or --data-root is required")
    cfg = load_config(args.config)
    base = get_dataset(args.registry, cfg["datasets"]["base"], args.data_root)
    root = Path(base["root"])
    split_path = MANIFEST_DIR / "mvtec-bottle-m2-v1-split.json"
    split = json.loads(split_path.read_text())
    if split["dataset_id"] != "mvtec-bottle-m2-v1" or split["seed"] != cfg["seeds"]["split"]:
        raise ValueError("M2 split file does not match declared dataset_id / split seed")
    if len(split["fit"]) != 167 or len(split["normal_val"]) != 42:
        raise ValueError("M2 split must be 167 fit / 42 normal validation")
    if names_sha256(split["fit"]) != split["fit_sha256"] or names_sha256(split["normal_val"]) != split["normal_val_sha256"]:
        raise ValueError("M2 split hashes do not match persisted name lists")
    return cfg, root, split, split_path


def _make_run(args, cfg, experiment: str, run_class: str, freeze_sha: str | None):
    payload = {"experiment": experiment, "config": cfg, "freeze_sha256": freeze_sha}
    run_id = make_run_id(MODULE, payload)
    run_config = {"experiment": experiment, "parameters": cfg}
    if freeze_sha:
        run_config["freeze_sha256"] = freeze_sha
    run = RunRecord(
        args.out_root,
        module=MODULE,
        run_id=run_id,
        config=run_config,
        run_class=run_class,
    )
    return run, payload


def _base_metadata(cfg: dict, split: dict, extra: dict | None = None) -> dict:
    payload = {
        "dataset_ids": cfg["datasets"],
        "split_seed": cfg["seeds"]["split"],
        "split_sha256": {
            "fit": split["fit_sha256"],
            "normal_val": split["normal_val_sha256"],
        },
        "versions": _versions(),
        "hardware": {"cpu_count": os.cpu_count(), "platform": platform.platform()},
        "n_jobs": int(cfg.get("n_jobs", 4)),
    }
    if extra:
        payload.update(extra)
    return payload


def _write_figures_copy(run_path: Path) -> None:
    """Copy figures to outputs/figures_m2/<run_id>/ for easy local browsing."""
    source = run_path / "figures"
    if not source.is_dir():
        return
    target = REPO_ROOT / "outputs" / "figures_m2" / run_path.name
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob("*.png")):
        (target / path.name).write_bytes(path.read_bytes())


# ---------------------------------------------------------------------------
# E2 — merge curve and stability on 42 real normal validation images


def run_e2(args, cfg, root, split, split_path) -> int:
    run, _ = _make_run(args, cfg, "M2-E2", "validation", None)
    val_paths = normal_image_paths(
        root, [f"train/good/{name}" for name in sorted(split["normal_val"])]
    )
    n_jobs = int(cfg.get("n_jobs", 4))
    run.log(f"E2: {len(val_paths)} normal validation images, split seed {split['seed']}")

    t0 = time.perf_counter()
    baseline = Parallel(n_jobs=n_jobs)(
        delayed(_e2_worker)(str(path), cfg["slic"]) for path in val_paths
    )
    run.log(f"baseline SLIC+RAG pass: {time.perf_counter() - t0:.1f}s")
    all_weights = np.concatenate([item[1].weights for item in baseline])
    grid = lambda_grid(all_weights, int(cfg["rag"]["lambda_grid_size"]))
    median_weight = float(np.median(all_weights))
    lambda_ref = float(
        min(grid, key=lambda value: abs(np.log(value) - np.log(max(median_weight, 1e-12))))
    )
    run.log(
        f"grid {len(grid)} values [{grid[0]:.4f}, {grid[-1]:.4f}], "
        f"pooled median edge weight {median_weight:.4f}, lambda_ref {lambda_ref:.4f}"
    )

    curve = []
    for lam in grid:
        n_regions, comp_values = [], []
        for labels, rag, compact_n1, n_regions_n1 in baseline:
            merged = cut_rag(labels.astype(np.int32), rag, lam)
            n_regions.append(int(merged.max()) + 1)
            comp_values.append(compactness(merged)["mean"])
        n_array = np.asarray(n_regions, dtype=np.float64)
        c_array = np.asarray(comp_values, dtype=np.float64)
        curve.append(
            {
                "lambda": float(lam),
                "n_regions_median": float(np.median(n_array)),
                "n_regions_q25": float(np.quantile(n_array, 0.25)),
                "n_regions_q75": float(np.quantile(n_array, 0.75)),
                "n_regions_min": float(n_array.min()),
                "n_regions_max": float(n_array.max()),
                "compactness_mean": float(c_array.mean()),
                "compactness_median": float(np.median(c_array)),
            }
        )

    neighbors = [int(value) for value in cfg["stability"]["neighbor_compactness"]]
    run.log(f"stability pass with neighbor compactness {neighbors}")
    stability_results = Parallel(n_jobs=n_jobs)(
        delayed(_stability_worker)(str(path), cfg["slic"], lambda_ref, neighbors)
        for path in val_paths
    )
    stability_summary = {}
    for neighbor in neighbors:
        mean_values = np.array([item[neighbor]["mean"] for item in stability_results])
        weighted_values = np.array(
            [item[neighbor]["area_weighted_mean"] for item in stability_results]
        )
        stability_summary[str(neighbor)] = {
            "mean_over_images": float(mean_values.mean()),
            "median_over_images": float(np.median(mean_values)),
            "area_weighted_mean_over_images": float(weighted_values.mean()),
        }

    per_item_rows = []
    per_image_n_regions_n1, per_image_n_regions_n2 = [], []
    per_image_compact_n1, per_image_compact_n2 = [], []
    for index, (path, (labels, rag, compact_n1, n_regions_n1)) in enumerate(
        zip(val_paths, baseline)
    ):
        merged = cut_rag(labels.astype(np.int32), rag, lambda_ref)
        n_regions_n2 = int(merged.max()) + 1
        compact_n2 = compactness(merged)["mean"]
        per_image_n_regions_n1.append(n_regions_n1)
        per_image_n_regions_n2.append(n_regions_n2)
        per_image_compact_n1.append(compact_n1)
        per_image_compact_n2.append(compact_n2)
        row = {
            "path": f"train/good/{path.name}",
            "n_regions_n1": n_regions_n1,
            "compactness_n1": f"{compact_n1:.6f}",
            "n_regions_n2": n_regions_n2,
            "compactness_n2": f"{compact_n2:.6f}",
        }
        for neighbor in neighbors:
            row[f"stability_m{neighbor}"] = f"{stability_results[index][neighbor]['mean']:.6f}"
        per_item_rows.append(row)

    figures = run.path / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    xs = [entry["lambda"] for entry in curve]
    line_chart(
        figures / "n_regions_vs_lambda.png",
        title="M2-E2: merged region count N(lambda) on 42 normal validation images",
        x_label="lambda (log scale, LAB RAG edge weight)",
        y_label="number of regions",
        series=[
            ("median", xs, [entry["n_regions_median"] for entry in curve], (30, 90, 200)),
            ("Q25", xs, [entry["n_regions_q25"] for entry in curve], (120, 160, 220)),
            ("Q75", xs, [entry["n_regions_q75"] for entry in curve], (120, 160, 220)),
            ("min", xs, [entry["n_regions_min"] for entry in curve], (160, 160, 160)),
            ("max", xs, [entry["n_regions_max"] for entry in curve], (160, 160, 160)),
        ],
        vline=lambda_ref,
        log_x=True,
    )
    line_chart(
        figures / "compactness_vs_lambda.png",
        title="M2-E2: mean region compactness vs lambda",
        x_label="lambda (log scale, LAB RAG edge weight)",
        y_label="compactness 4*pi*A/P^2",
        series=[
            ("mean", xs, [entry["compactness_mean"] for entry in curve], (200, 80, 30)),
            ("median", xs, [entry["compactness_median"] for entry in curve], (230, 150, 60)),
        ],
        vline=lambda_ref,
        log_x=True,
    )

    metrics = {
        "module": MODULE,
        "experiment": "M2-E2",
        "dataset_id": cfg["datasets"]["base"],
        "dataset_label": "real_dataset",
        "note": "merge curve and stability on real normal images; no GT claim on real images",
        "n_images": len(val_paths),
        "split_seed": split["seed"],
        "lambda_grid": [float(value) for value in grid],
        "lambda_ref": lambda_ref,
        "lambda_ref_rule": cfg["rag"]["lambda_ref_rule"],
        "pooled_median_edge_weight": median_weight,
        "edge_weight_stats": {
            "n_edges": int(all_weights.size),
            "min": float(all_weights.min()),
            "min_positive": float(all_weights[all_weights > 0].min()),
            "median": median_weight,
            "max": float(all_weights.max()),
        },
        "n_regions_n1_mean": float(np.mean(per_image_n_regions_n1)),
        "n_regions_n2_median": float(np.median(per_image_n_regions_n2)),
        "n_regions_n2_mean": float(np.mean(per_image_n_regions_n2)),
        "compactness_n1_mean": float(np.mean(per_image_compact_n1)),
        "compactness_n2_mean": float(np.mean(per_image_compact_n2)),
        "curve": curve,
        "stability": {
            "definition": "for each region of run A, best IoU with any region of run B (neighbor compactness)",
            "neighbors": stability_summary,
        },
    }
    run.write_metadata(
        _base_metadata(
            cfg,
            split,
            {
                "dataset_id": cfg["datasets"]["base"],
                "dataset_label": "real_dataset",
                "split_file_sha256": sha256_file(split_path),
                "test_split_opened": False,
                "m2_synthetic_masks_opened": False,
            },
        )
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(per_item_rows)
    run.write_summary(_summary_e2(metrics))
    run.log(f"done E2 in {time.perf_counter() - t0:.1f}s")
    _write_figures_copy(run.path)
    print(json.dumps({"run_id": run.run_id, "path": str(run.path), "lambda_ref": lambda_ref}, indent=2))
    return 0


def _summary_e2(metrics: dict) -> str:
    return f"""# M2-E2 — merge curve and stability

- Data: `real_dataset`, MVTec `bottle` train/good normal validation split (n = {metrics['n_images']}, seed {metrics['split_seed']}).
- SLIC K~300, m=10, 10 iterations; LAB RAG; 20-value log-spaced lambda grid.
- lambda_ref = {metrics['lambda_ref']:.4f} (rule: {metrics['lambda_ref_rule']}, pooled median edge weight {metrics['pooled_median_edge_weight']:.4f}).
- N_regions: N1 mean {metrics['n_regions_n1_mean']:.1f}; N2 at lambda_ref median {metrics['n_regions_n2_median']:.1f}.
- Compactness mean: N1 {metrics['compactness_n1_mean']:.3f}; N2 {metrics['compactness_n2_mean']:.3f}.
- Stability (neighbor compactness): {metrics['stability']['neighbors']}.

No object/part ground truth exists for real MVTec images: no ASA/UE claim here.
"""


# ---------------------------------------------------------------------------
# Freeze helper shared by E1/E3/E4/E5


def _load_frozen(args, cfg):
    freeze, freeze_sha = load_and_verify_freeze(args.freeze, config=cfg)
    return freeze, freeze_sha


# ---------------------------------------------------------------------------
# E1 — segmentation quality on synthetic geometric set


def run_e1(args, cfg, split, split_path) -> int:
    freeze, freeze_sha = _load_frozen(args, cfg)
    lam = float(freeze["lambda_ref"])
    geom_entry = get_dataset(args.registry, cfg["datasets"]["geometric"], args.data_root)
    geom_root = Path(geom_entry["root"])
    geom_manifest_path = MANIFEST_DIR / "synth-seg-geom-v1.sha256.json"
    manifest = json.loads(geom_manifest_path.read_text())
    validate_geom_dataset(geom_root, manifest)

    run, _ = _make_run(args, cfg, "M2-E1", "final", freeze_sha)
    image_paths = sorted((geom_root / "images").glob("*.png"))
    label_paths = [geom_root / "labels" / path.name for path in image_paths]
    n_jobs = int(cfg.get("n_jobs", 4))
    t0 = time.perf_counter()
    results = Parallel(n_jobs=n_jobs)(
        delayed(_e1_worker)(str(image), str(label), cfg["slic"], lam)
        for image, label in zip(image_paths, label_paths)
    )
    run.log(f"E1: {len(results)} geometric images in {time.perf_counter() - t0:.1f}s")

    per_item_rows = []
    summary = {}
    for level in ("n1", "n2"):
        summary[level] = {}
        for metric in ("asa", "undersegmentation_error", "compactness", "n_regions"):
            values = [item[level][metric] for item in results]
            if metric == "n_regions":
                summary[level][metric] = {
                    "mean": float(np.mean(values)),
                    "median": float(np.median(values)),
                }
            else:
                summary[level][metric] = bootstrap_mean_ci(
                    values,
                    iterations=int(cfg["bootstrap"]["iterations"]),
                    seed=cfg["seeds"]["bootstrap"],
                )
    for image, item in zip(image_paths, results):
        per_item_rows.append(
            {
                "image": image.name,
                **{f"{key}_n1": f"{item['n1'][key]:.6f}" for key in ("asa", "undersegmentation_error", "compactness")},
                "n_regions_n1": item["n1"]["n_regions"],
                **{f"{key}_n2": f"{item['n2'][key]:.6f}" for key in ("asa", "undersegmentation_error", "compactness")},
                "n_regions_n2": item["n2"]["n_regions"],
            }
        )

    figures = run.path / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    panels = []
    for index in (0, 1, 2):
        image_path = image_paths[index]
        label_path = label_paths[index]
        rgb = load_rgb(image_path)
        lab = rgb2lab(rgb.astype(np.float64) / 255.0)
        gt = np.asarray(Image.open(label_path))
        labels = segment_slic(rgb, **cfg["slic"])
        merged = cut_rag(labels, build_rag(lab, labels), lam)
        item = results[index]
        panels.extend(
            [
                (f"{image_path.name} RGB", rgb),
                (f"N1 labels (K={item['n1']['n_regions']})", _colorize(labels)),
                (f"N2 labels (lambda={lam:.2f})", _colorize(merged)),
                (f"GT labels", _colorize(gt)),
            ]
        )
    save_panel_grid(
        figures / "segmentation_examples.png",
        panels,
        columns=4,
        title="M2-E1: synthetic geometric set examples (exact known boundaries)",
    )

    metrics = {
        "module": MODULE,
        "experiment": "M2-E1",
        "dataset_id": cfg["datasets"]["geometric"],
        "dataset_label": "synthetic_dataset",
        "note": "segmentation quality on synthetic geometric GT only; no MVTec object/part GT claim",
        "n_images": len(results),
        "seed": cfg["seeds"]["geometric"],
        "lambda_ref": lam,
        "freeze_sha256": freeze_sha,
        "n1": summary["n1"],
        "n2": summary["n2"],
    }
    run.write_metadata(
        _base_metadata(
            cfg,
            split,
            {
                "dataset_id": cfg["datasets"]["geometric"],
                "dataset_label": "synthetic_dataset",
                "geom_manifest_sha256": sha256_file(geom_manifest_path),
                "freeze_sha256": freeze_sha,
                "m2_synthetic_defect_masks_opened": False,
            },
        )
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(per_item_rows)
    run.write_summary(_summary_e1(metrics))
    run.log(f"done E1 in {time.perf_counter() - t0:.1f}s")
    _write_figures_copy(run.path)
    print(json.dumps({"run_id": run.run_id, "path": str(run.path)}, indent=2))
    return 0


def _colorize(labels: np.ndarray) -> np.ndarray:
    unique = np.unique(labels)
    palette = np.random.default_rng(0).integers(40, 230, size=(len(unique), 3), dtype=np.uint8)
    mapping = np.zeros((int(labels.max()) + 1, 3), dtype=np.uint8)
    mapping[unique] = palette
    mapping[0] = (18, 18, 18)
    return mapping[labels.astype(np.int64)]


def _summary_e1(metrics: dict) -> str:
    n1, n2 = metrics["n1"], metrics["n2"]
    return f"""# M2-E1 — segmentation quality on synthetic geometric set

- Data: `synthetic_dataset` `synth-seg-geom-v1` (n = {metrics['n_images']}, 512x512, exact known boundaries, seed {metrics['seed']}).
- SLIC parameters: K~300, m=10, 10 iterations; N2 merged at frozen lambda_ref = {metrics['lambda_ref']:.4f}.
- N1: ASA {n1['asa']['mean']:.4f} (95% CI {n1['asa']['ci95'][0]:.4f}-{n1['asa']['ci95'][1]:.4f}), UE {n1['undersegmentation_error']['mean']:.4f}, compactness {n1['compactness']['mean']:.4f}.
- N2: ASA {n2['asa']['mean']:.4f} (95% CI {n2['asa']['ci95'][0]:.4f}-{n2['asa']['ci95'][1]:.4f}), UE {n2['undersegmentation_error']['mean']:.4f}, compactness {n2['compactness']['mean']:.4f}.

Limit: quality of segmentation on known geometric GT only; no ASA/UE claim on MVTec images.
"""


# ---------------------------------------------------------------------------
# E3 — region score and localization on synthetic defects


def _new_proposal_counts() -> dict:
    return {
        "n_images": 0,
        "total_proposals": 0,
        "true_positive_proposals": 0,
        "false_positive_proposals": 0,
        "images_with_correct_proposal": 0,
    }


def _finalize_proposals(counts: dict, iou_threshold: float) -> dict:
    output = dict(counts)
    tp = counts["true_positive_proposals"]
    fp = counts["false_positive_proposals"]
    output["precision"] = float(tp / (tp + fp)) if tp + fp else 0.0
    output["recall"] = (
        float(counts["images_with_correct_proposal"] / counts["n_images"])
        if counts["n_images"]
        else float("nan")
    )
    output["iou_threshold"] = iou_threshold
    return output


def _aggregate_region_tables(records: list[dict]) -> tuple[float, float]:
    scores = np.concatenate([record["scores"] for record in records])
    areas = np.concatenate([record["areas"] for record in records])
    positives = np.concatenate([record["positives"] for record in records])
    return region_table_pixel_metrics(scores, areas, positives)


def run_e3(args, cfg, root, split, split_path) -> int:
    freeze, freeze_sha = _load_frozen(args, cfg)
    lam = float(freeze["lambda_ref"])
    run, _ = _make_run(args, cfg, "M2-E3", "final", freeze_sha)

    defect_manifest_path = MANIFEST_DIR / "mvtec-bottle-m2-v1.sha256.json"
    manifest_hash = sha256_file(defect_manifest_path)
    if manifest_hash != freeze["manifest_sha256"]["mvtec-bottle-m2-v1"]:
        raise ValueError("synthetic defect manifest changed after M2 freeze")
    if freeze["split_sha256"] != {
        "fit": split["fit_sha256"],
        "normal_val": split["normal_val_sha256"],
    }:
        raise ValueError("M2 split changed after freeze")

    fit_paths = normal_image_paths(root, [f"train/good/{name}" for name in sorted(split["fit"])])
    val_paths = normal_image_paths(
        root, [f"train/good/{name}" for name in sorted(split["normal_val"])]
    )
    n_jobs = int(cfg.get("n_jobs", 4))
    k = int(cfg["region_score"]["k"])
    ks = tuple(sorted({k, *[int(value) for value in cfg["region_score"]["k_sensitivity"]]}))
    clip = float(cfg["region_score"]["clip"])
    tau_q = float(cfg["region_score"]["tau_quantile"])
    bootstrap_iterations = int(cfg["bootstrap"]["iterations"])
    bootstrap_seed = int(cfg["seeds"]["bootstrap"])

    t0 = time.perf_counter()
    fit_n1, fit_n2 = [], []
    for chunk in _chunks(fit_paths, 12):
        results = Parallel(n_jobs=n_jobs)(
            delayed(_fit_feature_worker)(str(path), cfg["slic"], lam) for path in chunk
        )
        for f1, f2 in results:
            fit_n1.append(f1)
            fit_n2.append(f2)
    fit_feature_seconds = time.perf_counter() - t0
    run.log(f"E3: extracted fit features for {len(fit_paths)} images in {fit_feature_seconds:.1f}s")
    t_fit = time.perf_counter()
    model_n1 = RegionModel(k=k, ks=ks, clip=clip).fit(fit_n1)
    model_n2 = RegionModel(k=k, ks=ks, clip=clip).fit(fit_n2)
    fit_seconds = time.perf_counter() - t_fit
    run.log(
        f"E3: fitted N1 bank ({model_n1.n_fit_regions} regions) and N2 bank "
        f"({model_n2.n_fit_regions} regions) in {fit_seconds:.1f}s"
    )

    # Normal validation calibration happens before any synthetic defect mask is opened.
    val_scores, val_max_scores, val_n_regions = [], [], []
    for chunk in _chunks(val_paths, 12):
        results = Parallel(n_jobs=n_jobs)(
            delayed(_val_feature_worker)(str(path), cfg["slic"], lam) for path in chunk
        )
        for f2 in results:
            score = model_n2.scores(f2)[k]
            val_scores.append(score)
            val_max_scores.append(float(score.max()))
            val_n_regions.append(int(score.size))
    pooled_val_scores = np.concatenate(val_scores)
    tau_n3 = float(np.quantile(pooled_val_scores, tau_q, method="linear"))
    n_val_above = int((pooled_val_scores >= tau_n3).sum())
    run.log(
        f"E3: tau_N3={tau_n3:.6f} from {pooled_val_scores.size} normal-val regions "
        f"({n_val_above} at or above); synthetic defect masks not opened before this point"
    )

    manifest = json.loads(defect_manifest_path.read_text())
    validate_defect_manifest(args.datasets_root, manifest)
    entries = manifest["entries"]
    run.log(f"E3: verified synthetic defect manifest, {len(entries)} images")

    tables = {
        level: {kk: [] for kk in ks} for level in ("N1", "N2")
    }
    overall_proposals = _new_proposal_counts()
    type_proposals = {name: _new_proposal_counts() for name in DEFECT_TYPES}
    per_image_records = []
    per_item_rows = []
    defect_max_scores = []
    defect_areas = {name: [] for name in DEFECT_TYPES}
    all_defect_areas = []
    all_n2_region_areas = []
    defect_to_median_region_ratios = []
    eval_start = time.perf_counter()

    for chunk in _chunks(entries, 6):
        results = Parallel(n_jobs=n_jobs)(
            delayed(_eval_worker)(
                str(Path(args.datasets_root) / entry["image_path"]), cfg["slic"], lam
            )
            for entry in chunk
        )
        for entry, (dense1, f1, dense2, f2) in zip(chunk, results):
            mask = load_mask(Path(args.datasets_root) / entry["mask_path"])
            mask_area = int(mask.sum())
            scores1 = model_n1.scores(f1)
            scores2 = model_n2.scores(f2)
            record = {
                "id": entry["id"],
                "type": entry["type"],
                "source": entry["source"],
                "mask_pixels": mask_area,
            }
            per_level = {"N1": (dense1, scores1), "N2": (dense2, scores2)}
            for level, (dense, score_dict) in per_level.items():
                n = int(dense.max()) + 1
                areas = np.bincount(dense.ravel(), minlength=n).astype(np.float64)
                positives = np.bincount(dense[mask], minlength=n).astype(np.float64)
                for kk in ks:
                    scores = score_dict[kk].astype(np.float64)
                    tables[level][kk].append(
                        {
                            "type": entry["type"],
                            "scores": scores,
                            "areas": areas,
                            "positives": positives,
                        }
                    )
                    if kk == k:
                        auroc, ap = region_table_pixel_metrics(scores, areas, positives)
                        record[f"auroc_{level}"] = auroc
                        record[f"ap_{level}"] = ap
                if level == "N2":
                    n2_scores = score_dict[k]
                    n2_areas = areas
                    n2_positives = positives
            n2_scores = scores2[k].astype(np.float64)
            n2_median_area = float(np.median(n2_areas))
            defect_areas[entry["type"]].append(mask_area)
            all_defect_areas.append(mask_area)
            all_n2_region_areas.append(n2_areas)
            defect_to_median_region_ratios.append(mask_area / max(n2_median_area, 1.0))
            defect_max_scores.append(float(n2_scores.max()))
            qualifying = n2_scores >= tau_n3
            union = n2_areas + mask_area - n2_positives
            iou = np.divide(
                n2_positives, np.maximum(union, 1e-12), out=np.zeros_like(n2_positives)
            )
            correct = qualifying & (iou >= 0.5)
            n_proposals = int(qualifying.sum())
            n_correct = int(correct.sum())
            image_detected = int(n_correct > 0)
            for accumulator in (overall_proposals, type_proposals[entry["type"]]):
                accumulator["n_images"] += 1
                accumulator["total_proposals"] += n_proposals
                accumulator["true_positive_proposals"] += n_correct
                accumulator["false_positive_proposals"] += n_proposals - n_correct
                accumulator["images_with_correct_proposal"] += image_detected
            record["n_proposals_n2"] = n_proposals
            record["n_correct_proposals_n2"] = n_correct
            record["image_detected_n2"] = image_detected
            record["max_score_n2"] = float(n2_scores.max())
            record["n2_region_area_median"] = n2_median_area
            per_image_records.append(record)
            per_item_rows.append(
                {
                    "id": entry["id"],
                    "type": entry["type"],
                    "source": entry["source"],
                    "mask_pixels": mask_area,
                    "n2_region_area_median": f"{n2_median_area:.2f}",
                    "auroc_n1": f"{record['auroc_N1']:.6f}",
                    "ap_n1": f"{record['ap_N1']:.6f}",
                    "auroc_n2": f"{record['auroc_N2']:.6f}",
                    "ap_n2": f"{record['ap_N2']:.6f}",
                    "max_score_n2": f"{record['max_score_n2']:.6f}",
                    "n_proposals_n2": n_proposals,
                    "n_correct_proposals_n2": n_correct,
                    "image_detected_n2": image_detected,
                }
            )
    eval_seconds = time.perf_counter() - eval_start
    run.log(f"E3: scored {len(entries)} synthetic defect images in {eval_seconds:.1f}s")

    pixel_level = {}
    for level in ("N1", "N2"):
        sensitivity = {}
        for kk in ks:
            auroc, ap = _aggregate_region_tables(tables[level][kk])
            sensitivity[str(kk)] = {"auroc": auroc, "ap": ap}
        all_records = tables[level][k]
        per_type = {}
        for defect_type in DEFECT_TYPES:
            subset = [record for record in all_records if record["type"] == defect_type]
            auroc, ap = _aggregate_region_tables(subset)
            per_type[defect_type] = {"auroc": auroc, "ap": ap, "n_images": len(subset)}
        per_image_auroc = [record[f"auroc_{level}"] for record in per_image_records]
        per_image_ap = [record[f"ap_{level}"] for record in per_image_records]
        pixel_level[level] = {
            "auroc": sensitivity[str(k)]["auroc"],
            "ap": sensitivity[str(k)]["ap"],
            "per_type": per_type,
            "sensitivity_k": sensitivity,
            "per_image_auroc": bootstrap_mean_ci(
                per_image_auroc, iterations=bootstrap_iterations, seed=bootstrap_seed
            ),
            "per_image_ap": bootstrap_mean_ci(
                per_image_ap, iterations=bootstrap_iterations, seed=bootstrap_seed
            ),
        }

    n1_auroc = np.array([record["auroc_N1"] for record in per_image_records], dtype=np.float64)
    n2_auroc = np.array([record["auroc_N2"] for record in per_image_records], dtype=np.float64)
    finite = np.isfinite(n1_auroc) & np.isfinite(n2_auroc)
    difference = n2_auroc[finite] - n1_auroc[finite]
    delta_ci = bootstrap_mean_ci(difference, iterations=bootstrap_iterations, seed=bootstrap_seed)
    delta_values = n2_auroc - n1_auroc
    lost_indices = [
        int(index) for index in np.argsort(np.nan_to_num(delta_values, nan=np.inf))
        if finite[index] and delta_values[index] < 0
    ][:2]
    preserved_index = int(np.nanargmax(n2_auroc))

    normal_labels = [0] * len(val_max_scores)
    defect_labels = [1] * len(defect_max_scores)
    diagnostic_auroc = float(
        roc_auc_score(
            normal_labels + defect_labels, list(val_max_scores) + list(defect_max_scores)
        )
    )
    image_diagnostic = {
        "normal_val_max_region_score": {
            "mean": float(np.mean(val_max_scores)),
            "median": float(np.median(val_max_scores)),
            "max": float(np.max(val_max_scores)),
        },
        "defect_max_region_score": {
            "mean": float(np.mean(defect_max_scores)),
            "median": float(np.median(defect_max_scores)),
            "max": float(np.max(defect_max_scores)),
        },
        "auroc_normal_val_vs_synthetic_defect": diagnostic_auroc,
        "normal_val_alert_rate_at_tau_n3": float(
            np.mean([score >= tau_n3 for score in val_max_scores])
        ),
        "defect_alert_rate_at_tau_n3": float(
            np.mean([score >= tau_n3 for score in defect_max_scores])
        ),
        "note": "diagnostic only: max N2 region score, not an M2 detector claim",
    }

    figures = run.path / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    by_id = {entry["id"]: entry for entry in entries}
    selected_lost = [per_image_records[index] for index in lost_indices]
    selected_preserved = per_image_records[preserved_index]
    _save_fusion_figure(
        figures / "fusion_lost_examples.png",
        [by_id[record["id"]] for record in selected_lost],
        [record for record in selected_lost],
        cfg,
        lam,
        model_n1,
        model_n2,
        args.datasets_root,
        "M2-E3: synthetic defects with largest N1 -> N2 localization loss",
    )
    _save_fusion_figure(
        figures / "fusion_preserved_example.png",
        [by_id[selected_preserved["id"]]],
        [selected_preserved],
        cfg,
        lam,
        model_n1,
        model_n2,
        args.datasets_root,
        "M2-E3: best N2 synthetic-defect localization example",
    )
    # copy panels for N1/N2 score maps without fusion loss only if list non-empty
    metrics = {
        "module": MODULE,
        "experiment": "M2-E3",
        "dataset_id": cfg["datasets"]["base"],
        "dataset_labels": {"base_images": "real_dataset", "synthetic_defects": "synthetic_dataset"},
        "statement": "localization is measured on synthetic defects, not on MVTec defects",
        "n_fit_images": len(fit_paths),
        "n_normal_val_images": len(val_paths),
        "n_synthetic_defect_images": len(entries),
        "split_seed": split["seed"],
        "defect_seed": manifest["seed"],
        "freeze_sha256": freeze_sha,
        "manifest_sha256": manifest_hash,
        "lambda_ref": lam,
        "tau_n3": tau_n3,
        "tau_n3_convention": cfg["region_score"]["tau_convention"],
        "tau_n3_quantile": tau_q,
        "normal_val_regions": {
            "n_regions_total": int(pooled_val_scores.size),
            "n_at_or_above_tau": n_val_above,
            "score_median": float(np.median(pooled_val_scores)),
            "score_max": float(pooled_val_scores.max()),
        },
        "region_models": {"N1": model_n1.metadata(), "N2": model_n2.metadata()},
        "pixel_level": pixel_level,
        "proposals_N3": {
            "definition": "N2 region with score >= tau_n3; correct proposal if IoU with exact synthetic mask >= 0.5",
            "overall": _finalize_proposals(overall_proposals, 0.5),
            "per_type": {
                name: _finalize_proposals(counts, 0.5)
                for name, counts in type_proposals.items()
            },
        },
        "fusion_comparison": {
            "per_image_auroc_N1_minus_N2": delta_ci,
            "lost_examples": selected_lost,
            "best_preserved_example": selected_preserved,
            "note": "score maps before (N1 superpixel) and after (N2 merged region) fusion",
        },
        "image_score_diagnostic": image_diagnostic,
        "size_relation": {
            "defect_area_px": _distribution(all_defect_areas),
            "defect_area_px_per_type": {
                name: _distribution(values) for name, values in defect_areas.items()
            },
            "n2_region_area_px": _distribution(
                np.concatenate(all_n2_region_areas)
            ),
            "defect_area_over_image_median_region_area": _distribution(
                defect_to_median_region_ratios
            ),
            "fraction_images_defect_smaller_than_median_region": float(
                np.mean(
                    np.asarray(all_defect_areas, dtype=np.float64)
                    < np.asarray(
                        [record["n2_region_area_median"] for record in per_image_records],
                        dtype=np.float64,
                    )
                )
            ),
        },
        "cost": {
            "fit_feature_seconds": fit_feature_seconds,
            "fit_seconds": fit_seconds,
            "eval_seconds_126_images": eval_seconds,
        },
    }
    run.write_metadata(
        _base_metadata(
            cfg,
            split,
            {
                "dataset_id": cfg["datasets"]["base"],
                "dataset_labels": metrics["dataset_labels"],
                "split_file_sha256": sha256_file(split_path),
                "manifest_sha256": manifest_hash,
                "freeze_sha256": freeze_sha,
                "tau_n3": tau_n3,
                "test_split_opened": False,
                "m1_test_masks_opened": False,
                "m2_synthetic_masks_opened": True,
                "masks_opened_after_tau_n3_calibration": True,
            },
        )
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(per_item_rows)
    run.write_summary(_summary_e3(metrics))
    run.log(f"done E3 in {time.perf_counter() - t0:.1f}s")
    _write_figures_copy(run.path)
    print(json.dumps({"run_id": run.run_id, "path": str(run.path), "tau_n3": tau_n3}, indent=2))
    return 0


def _save_fusion_figure(
    path: Path,
    entries: list[dict],
    records: list[dict],
    cfg: dict,
    lam: float,
    model_n1: RegionModel,
    model_n2: RegionModel,
    datasets_root: str | Path,
    title: str,
) -> None:
    panels = []
    for entry, record in zip(entries, records):
        root = Path(datasets_root)
        image_path = root / entry["image_path"]
        mask = load_mask(root / entry["mask_path"])
        rgb = load_rgb(image_path)
        dense1, f1, dense2, f2 = _eval_worker(str(image_path), cfg["slic"], lam)
        scores1 = model_n1.scores(f1)[model_n1.k]
        scores2 = model_n2.scores(f2)[model_n2.k]
        map1 = scores1.astype(np.float64)[dense1]
        map2 = scores2.astype(np.float64)[dense2]
        vmax = float(max(map1.max(), map2.max(), 1e-9))
        panels.extend(
            [
                (f"{entry['id']} original", rgb),
                (
                    f"N1 AUROC={record['auroc_N1']:.3f}",
                    heat_blend(rgb, map1, vmax=vmax),
                ),
                (
                    f"N2 AUROC={record['auroc_N2']:.3f}",
                    heat_blend(rgb, map2, vmax=vmax),
                ),
                ("exact synthetic mask", mask_rgb(mask)),
            ]
        )
    save_panel_grid(path, panels, columns=4, title=title)


def _summary_e3(metrics: dict) -> str:
    pixel = metrics["pixel_level"]
    proposals = metrics["proposals_N3"]["overall"]
    lines = [
        "# M2-E3 — region score and localization",
        "",
        "- Base images: `real_dataset` (MVTec train/good); synthetic defects and exact masks: `synthetic_dataset`.",
        "- Localization is measured on synthetic defects, not on MVTec defects.",
        f"- Fit: {metrics['n_fit_images']} normal images; normal validation: {metrics['n_normal_val_images']} images; synthetic defects: {metrics['n_synthetic_defect_images']}.",
        f"- Frozen lambda_ref = {metrics['lambda_ref']:.4f}; tau_N3 = {metrics['tau_n3']:.6f} (Q0.95 of N2 region scores on normal validation, calibrated before opening synthetic masks).",
        f"- Pixel AUROC/AP N1 (superpixel): {pixel['N1']['auroc']:.4f} / {pixel['N1']['ap']:.4f}",
        f"- Pixel AUROC/AP N2 (merged): {pixel['N2']['auroc']:.4f} / {pixel['N2']['ap']:.4f}",
        f"- N2 proposals (IoU >= 0.5): precision {proposals['precision']:.4f}, recall {proposals['recall']:.4f}, "
        f"{proposals['images_with_correct_proposal']}/{proposals['n_images']} images detected, "
        f"{proposals['total_proposals']} proposals.",
        f"- Per-image N2 AUROC mean {pixel['N2']['per_image_auroc']['mean']:.4f} "
        f"(95% CI {pixel['N2']['per_image_auroc']['ci95'][0]:.4f}-{pixel['N2']['per_image_auroc']['ci95'][1]:.4f}).",
        f"- Per-image N1 AUROC mean {pixel['N1']['per_image_auroc']['mean']:.4f} "
        f"(95% CI {pixel['N1']['per_image_auroc']['ci95'][0]:.4f}-{pixel['N1']['per_image_auroc']['ci95'][1]:.4f}).",
        "- Per-type pixel AUROC/AP: "
        + ", ".join(
            f"{name} N1 {pixel['N1']['per_type'][name]['auroc']:.4f}/{pixel['N1']['per_type'][name]['ap']:.4f} "
            f"vs N2 {pixel['N2']['per_type'][name]['auroc']:.4f}/{pixel['N2']['per_type'][name]['ap']:.4f}"
            for name in ("scratch", "blob", "tint")
        )
        + ".",
        "- N2 proposals per type (IoU >= 0.5): "
        + ", ".join(
            f"{name} recall {metrics['proposals_N3']['per_type'][name]['recall']:.4f} "
            f"precision {metrics['proposals_N3']['per_type'][name]['precision']:.4f}"
            for name in ("scratch", "blob", "tint")
        )
        + ".",
        "- Largest fusion losses (N2 - N1 per-image AUROC): "
        + ", ".join(
            f"{record['id']} {record['auroc_N1']:.3f} -> {record['auroc_N2']:.3f}"
            for record in metrics["fusion_comparison"]["lost_examples"]
        )
        + ".",
        f"- Image diagnostic (max N2 region score) AUROC normal-val vs synthetic defect: {metrics['image_score_diagnostic']['auroc_normal_val_vs_synthetic_defect']:.4f} (diagnostic only).",
        f"- Size relation: defect mask median {metrics['size_relation']['defect_area_px']['median']:.0f} px "
        f"(Q25 {metrics['size_relation']['defect_area_px']['q25']:.0f}, Q75 {metrics['size_relation']['defect_area_px']['q75']:.0f}) "
        f"vs N2 region median {metrics['size_relation']['n2_region_area_px']['median']:.0f} px; "
        f"{metrics['size_relation']['fraction_images_defect_smaller_than_median_region']:.3f} of defects are smaller than their image's median N2 region.",
        "",
        "Limit: synthetic defects only; pixel AUROC is dominated by background; N2 maps are staircases.",
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# E4 — K-Means quantization ablation


def run_e4(args, cfg, root, split, split_path) -> int:
    freeze, freeze_sha = _load_frozen(args, cfg)
    run, _ = _make_run(args, cfg, "M2-E4", "final", freeze_sha)
    fit_paths = normal_image_paths(root, [f"train/good/{name}" for name in sorted(split["fit"])])
    defect_manifest_path = MANIFEST_DIR / "mvtec-bottle-m2-v1.sha256.json"
    manifest_hash = sha256_file(defect_manifest_path)
    if manifest_hash != freeze["manifest_sha256"]["mvtec-bottle-m2-v1"]:
        raise ValueError("synthetic defect manifest changed after M2 freeze")
    manifest = json.loads(defect_manifest_path.read_text())
    validate_defect_manifest(args.datasets_root, manifest)
    entries = manifest["entries"]
    n_jobs = int(cfg.get("n_jobs", 4))
    ablation = cfg["kmeans_ablation"]
    ks = [int(value) for value in ablation["ks"]]
    t0 = time.perf_counter()
    sample = sample_fit_lab_pixels(
        fit_paths,
        seed=int(cfg["seeds"]["kmeans"]),
        pixels_per_image=int(ablation["fit_pixels_per_image"]),
    )
    palettes = fit_palettes(sample, ks, int(cfg["seeds"]["kmeans"]))
    centroids = {k: {"centroids": palettes[k]["centroids"]} for k in ks}
    run.log(
        f"E4: fit K-Means on {sample.shape[0]} sampled LAB pixels from {len(fit_paths)} normals "
        f"for K={ks} in {time.perf_counter() - t0:.1f}s"
    )
    eval_start = time.perf_counter()
    results = []
    for chunk in _chunks(entries, 12):
        chunk_results = Parallel(n_jobs=n_jobs)(
            delayed(_e4_worker)(
                str(Path(args.datasets_root) / entry["image_path"]),
                str(Path(args.datasets_root) / entry["mask_path"]),
                centroids,
                int(ablation["ring_width_px"]),
            )
            for entry in chunk
        )
        for entry, result in zip(chunk, chunk_results):
            results.append((entry, result))
    run.log(f"E4: quantization loss on {len(entries)} defect images in {time.perf_counter() - eval_start:.1f}s")

    per_item_rows = []
    overall = {}
    for k in ks:
        error_values = [result[k]["de76_mean_on_defect_pixels"] for _, result in results]
        contrast_losses = [result[k]["contrast_loss"] for _, result in results]
        per_type = {}
        for defect_type in DEFECT_TYPES:
            subset = [
                result[k]["de76_mean_on_defect_pixels"]
                for entry, result in results
                if entry["type"] == defect_type
            ]
            per_type[defect_type] = {
                "mean_de76": float(np.mean(subset)),
                "median_de76": float(np.median(subset)),
                "n_images": len(subset),
            }
        overall[str(k)] = {
            "inertia_J_K": float(palettes[k]["inertia"]),
            "de76_mean_on_defect_pixels": float(np.mean(error_values)),
            "de76_median_on_defect_pixels": float(np.median(error_values)),
            "de76_per_type": per_type,
            "contrast_loss_mean": float(np.nanmean(contrast_losses)),
            "contrast_loss_median": float(np.nanmedian(contrast_losses)),
            "n_images": len(results),
        }
    for entry, result in results:
        for k in ks:
            per_item_rows.append(
                {
                    "id": entry["id"],
                    "type": entry["type"],
                    "K": k,
                    "de76_mean_on_defect_pixels": f"{result[k]['de76_mean_on_defect_pixels']:.6f}",
                    "contrast_before": f"{result[k]['contrast_before']:.6f}",
                    "contrast_after": f"{result[k]['contrast_after']:.6f}",
                    "contrast_loss": f"{result[k]['contrast_loss']:.6f}",
                }
            )

    figures = run.path / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    line_chart(
        figures / "kmeans_delta_e76_vs_k.png",
        title="M2-E4: quantization error on synthetic defect pixels (never a detector input)",
        x_label="K (number of LAB centroids)",
        y_label="mean CIE76 error on defect pixels",
        series=[
            (
                "mean",
                ks,
                [overall[str(k)]["de76_mean_on_defect_pixels"] for k in ks],
                (200, 80, 30),
            ),
            (
                "median",
                ks,
                [overall[str(k)]["de76_median_on_defect_pixels"] for k in ks],
                (30, 90, 200),
            ),
        ],
    )
    line_chart(
        figures / "kmeans_inertia_vs_k.png",
        title="M2-E4: K-Means inertia J(K) on sampled fit-normal LAB pixels",
        x_label="K (number of LAB centroids)",
        y_label="sum of squared distances to centroids",
        series=[
            ("J(K)", ks, [overall[str(k)]["inertia_J_K"] for k in ks], (30, 130, 60))
        ],
    )
    metrics = {
        "module": MODULE,
        "experiment": "M2-E4",
        "dataset_id": cfg["datasets"]["base"],
        "dataset_labels": {"base_images": "real_dataset", "synthetic_defects": "synthetic_dataset"},
        "statement": "K-Means ablation on synthetic defect pixels; never a detector input",
        "n_fit_images": len(fit_paths),
        "n_synthetic_defect_images": len(results),
        "seed": cfg["seeds"]["kmeans"],
        "manifest_sha256": manifest_hash,
        "fit_sample_pixels": int(sample.shape[0]),
        "fit_sample_pixels_per_image": int(ablation["fit_pixels_per_image"]),
        "ring_width_px": int(ablation["ring_width_px"]),
        "ks": ks,
        "per_k": overall,
        "note": "contrast_loss = mean LAB contrast between defect and surrounding ring before minus after quantization",
    }
    run.write_metadata(
        _base_metadata(
            cfg,
            split,
            {
                "dataset_id": cfg["datasets"]["base"],
                "dataset_labels": metrics["dataset_labels"],
                "manifest_sha256": manifest_hash,
                "freeze_sha256": freeze_sha,
                "test_split_opened": False,
                "m1_test_masks_opened": False,
                "m2_synthetic_masks_opened": True,
            },
        )
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(per_item_rows)
    run.write_summary(_summary_e4(metrics))
    run.log(f"done E4 in {time.perf_counter() - t0:.1f}s")
    _write_figures_copy(run.path)
    print(json.dumps({"run_id": run.run_id, "path": str(run.path)}, indent=2))
    return 0


def _summary_e4(metrics: dict) -> str:
    lines = [
        "# M2-E4 — K-Means colour quantization ablation",
        "",
        "- Base images: `real_dataset` (fit normals); synthetic defect pixels/masks: `synthetic_dataset`.",
        "- Quantization ablation only: never used as a detector input.",
        f"- K-Means fit on {metrics['fit_sample_pixels']} LAB pixels ({metrics['fit_sample_pixels_per_image']} per fit normal image, n = {metrics['n_fit_images']}).",
    ]
    for k in metrics["ks"]:
        entry = metrics["per_k"][str(k)]
        lines.append(
            f"- K={k}: mean CIE76 error on defect pixels {entry['de76_mean_on_defect_pixels']:.3f}, "
            f"median {entry['de76_median_on_defect_pixels']:.3f}, contrast loss {entry['contrast_loss_mean']:.3f}, "
            f"inertia J(K) {entry['inertia_J_K']:.1f}."
        )
    lines.append("")
    lines.append("Limit: quantization error is measured on synthetic defect pixels against exact synthetic masks.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# E5 — SLIC+RAG cost


def run_e5(args, cfg, root, split, split_path) -> int:
    freeze, freeze_sha = _load_frozen(args, cfg)
    lam = float(freeze["lambda_ref"])
    run, _ = _make_run(args, cfg, "M2-E5", "final", freeze_sha)
    val_paths = normal_image_paths(
        root, [f"train/good/{name}" for name in sorted(split["normal_val"])]
    )

    def timed(path: Path) -> dict:
        rgb = load_rgb(path)
        lab = rgb2lab(rgb.astype(np.float64) / 255.0)
        start = time.perf_counter()
        labels = segment_slic(rgb, **cfg["slic"])
        slic_seconds = time.perf_counter() - start
        start = time.perf_counter()
        rag = build_rag(lab, labels)
        rag_seconds = time.perf_counter() - start
        start = time.perf_counter()
        merged = cut_rag(labels, rag, lam)
        cut_seconds = time.perf_counter() - start
        return {
            "slic_ms": slic_seconds * 1000.0,
            "rag_ms": rag_seconds * 1000.0,
            "cut_ms": cut_seconds * 1000.0,
            "total_ms": (slic_seconds + rag_seconds + cut_seconds) * 1000.0,
            "n_regions_n1": int(labels.max()) + 1,
            "n_regions_n2": int(merged.max()) + 1,
        }

    timed(val_paths[0])  # warm-up excluded
    rows = []
    for path in val_paths:
        result = timed(path)
        rows.append(
            {
                "path": f"train/good/{path.name}",
                **{key: f"{result[key]:.3f}" if isinstance(result[key], float) else result[key] for key in result},
            }
        )
    summary = {}
    for key in ("slic_ms", "rag_ms", "cut_ms", "total_ms"):
        values = np.array([float(row[key]) for row in rows])
        summary[key] = {
            "median": float(np.median(values)),
            "p95": float(np.quantile(values, 0.95, method="linear")),
            "mean": float(values.mean()),
        }
    metrics = {
        "module": MODULE,
        "experiment": "M2-E5",
        "dataset_id": cfg["datasets"]["base"],
        "dataset_label": "real_dataset",
        "n_images": len(rows),
        "warmup_images": 1,
        "lambda_ref": lam,
        "cost_ms": summary,
        "note": "single-threaded SLIC+LAB+RAG+cut timing on 42 normal validation images; feasibility only",
    }
    run.write_metadata(
        _base_metadata(
            cfg,
            split,
            {
                "dataset_id": cfg["datasets"]["base"],
                "dataset_label": "real_dataset",
                "test_split_opened": False,
                "m2_synthetic_masks_opened": False,
            },
        )
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(rows)
    run.write_summary(_summary_e5(metrics))
    run.log(f"done E5: {len(rows)} images")
    print(json.dumps({"run_id": run.run_id, "path": str(run.path)}, indent=2))
    return 0


def _summary_e5(metrics: dict) -> str:
    cost = metrics["cost_ms"]
    return f"""# M2-E5 — SLIC + RAG cost

- Data: `real_dataset`, 42 MVTec normal validation images (1 warm-up excluded).
- Single-threaded per-image median / p95:
  - SLIC: {cost['slic_ms']['median']:.1f} / {cost['slic_ms']['p95']:.1f} ms
  - RAG build (LAB): {cost['rag_ms']['median']:.1f} / {cost['rag_ms']['p95']:.1f} ms
  - cut at lambda_ref={metrics['lambda_ref']:.3f}: {cost['cut_ms']['median']:.1f} / {cost['cut_ms']['p95']:.1f} ms
  - total: {cost['total_ms']['median']:.1f} / {cost['total_ms']['p95']:.1f} ms
- Feasibility only; declared hardware and single-threaded protocol.
"""


# ---------------------------------------------------------------------------
# CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", choices=["e1", "e2", "e3", "e4", "e5"], required=True)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--freeze", default=str(FREEZE_PATH))
    parser.add_argument("--registry", default=str(REPO_ROOT / "data" / "registry.yaml"))
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    parser.add_argument("--out-root", default=str(REPO_ROOT / "outputs" / "runs"))
    parser.add_argument(
        "--datasets-root",
        default=str(REPO_ROOT / "outputs" / "datasets" / "mvtec-bottle-m2-v1"),
    )
    args = parser.parse_args(argv)

    cfg, root, split, split_path = _m2_context(args)
    if args.experiment == "e2":
        return run_e2(args, cfg, root, split, split_path)
    if args.experiment == "e1":
        return run_e1(args, cfg, split, split_path)
    if args.experiment == "e3":
        return run_e3(args, cfg, root, split, split_path)
    if args.experiment == "e4":
        return run_e4(args, cfg, root, split, split_path)
    return run_e5(args, cfg, root, split, split_path)


if __name__ == "__main__":
    raise SystemExit(main())
