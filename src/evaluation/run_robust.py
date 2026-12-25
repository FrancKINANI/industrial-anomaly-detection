"""R1 robustness benchmark for M1 detectors and the M2 region model.

The benchmark evaluates clean-trained and augmented-bank models on the frozen
synthetic perturbation dataset selected by the config (``synth-bottle-robust-v1.1``
for R1.1). It never reads the M1 official test split or its masks; all annotations
are synthetic masks on MVTec normal images (declared ``synthetic_dataset``).

R1.1 requires the manifest to declare a calibration split disjoint from the
evaluation bases; M2 calibrates thresholds only on those calibration images.
Two distinct thresholds are calibrated per regime: ``tau_region`` (Q0.95 of pooled
N2 region scores, used for region proposals) and ``tau_image`` (Q0.95 of per-image
maximum N2 scores, used for image-level alerts).

Usage:
    DATA_ROOT=/path/to/data python -m evaluation.run_robust --method hog-lbp
    DATA_ROOT=/path/to/data python -m evaluation.run_robust --method resnet-nn
    DATA_ROOT=/path/to/data python -m evaluation.run_robust --method patchcore-lite
    DATA_ROOT=/path/to/data python -m evaluation.run_robust --method m2
"""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import platform
import time
from pathlib import Path

import numpy as np
import yaml
from joblib import Parallel, delayed
from PIL import Image, ImageDraw, ImageFont
from skimage.color import rgb2lab
from sklearn.metrics import average_precision_score, roc_auc_score

from data.access import normal_image_paths
from data.manifest import sha256_file
from data.registry import get_dataset
from data.synthetic.robustness import (
    CONDITIONS,
    apply_treatment,
    illumination_normalize_lab,
    validate_dataset,
)
from det.hog_lbp import HogLbpDetector
from det.resnet import PatchCoreLite, ResNetNN
from evaluation.m2_metrics import region_table_pixel_metrics
from evaluation.metrics import pixel_scores
from seg.common import MANIFEST_DIR, load_and_verify_freeze, load_config
from seg.features import (
    RegionFeatureExtractor,
    RegionModel,
    build_rag,
    cut_rag,
    segment_slic,
)
from seg.quantize import load_mask, load_rgb
from shared.run import RunRecord, make_run_id

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "robust" / "r1_1_config.yaml"
M2_SPLIT = REPO_ROOT / "data" / "manifests" / "mvtec-bottle-m2-v1-split.json"
TREATED_CACHE = REPO_ROOT / "outputs" / "cache" / "robust_treated"
M1_METHODS = ("hog-lbp", "resnet-nn", "patchcore-lite")

_GLOBAL_DETECTOR = None


def _load_robust_dataset(args, cfg: dict) -> tuple[Path, Path, dict]:
    """Resolve the configured dataset from the registry and validate it on disk."""
    robust_entry = get_dataset(args.registry, cfg["datasets"]["robust"], args.data_root)
    robust_root = Path(robust_entry["root"])
    if args.robust_root is not None:
        robust_root = Path(args.robust_root)
    manifest_path = Path(robust_entry["manifest"])
    if not manifest_path.is_absolute():
        manifest_path = REPO_ROOT / manifest_path
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("dataset_id") != cfg["datasets"]["robust"]:
        raise ValueError(
            f"manifest dataset_id {manifest.get('dataset_id')!r} does not match config "
            f"{cfg['datasets']['robust']!r}"
        )
    validate_dataset(robust_root, manifest)
    return robust_root, manifest_path, manifest


def _calibration_bases(manifest: dict, split: dict, cfg: dict) -> list[str]:
    """Return the declared calibration bases, strictly disjoint from evaluation."""
    raw = manifest.get("calibration_bases")
    if not raw:
        raise ValueError(
            "manifest has no calibration_bases; R1 v1.0 is archived without a "
            "disjoint calibration split (use R1.1 manifest for corrected runs)"
        )
    calibration_bases = sorted(str(name) for name in raw)
    if len(calibration_bases) != len(set(calibration_bases)):
        raise ValueError("duplicate calibration_bases in manifest")
    eval_bases = set(manifest.get("eval_bases", []))
    overlap = sorted(set(calibration_bases) & eval_bases)
    if overlap:
        raise ValueError(f"calibration/evaluation base overlap: {overlap}")
    unknown = sorted(set(calibration_bases) - set(split["normal_val"]))
    if unknown:
        raise ValueError(f"calibration bases outside M2 normal_val: {unknown}")
    fit_overlap = sorted(set(calibration_bases) & set(split["fit"]))
    if fit_overlap:
        raise ValueError(f"calibration/fit base overlap: {fit_overlap}")
    expected = cfg.get("eval", {}).get("n_calibration_bases")
    if expected is not None and len(calibration_bases) != int(expected):
        raise ValueError(
            f"expected {int(expected)} calibration bases, manifest has "
            f"{len(calibration_bases)}"
        )
    return calibration_bases


# ---------------------------------------------------------------------------
# parallel scoring helpers (fork shares the fitted detector copy-on-write)


def _worker_init():
    try:
        import torch

        torch.set_num_threads(1)
    except Exception:
        pass


def _worker_score(tasks: list[tuple[str, bool]]):
    detector = _GLOBAL_DETECTOR
    if detector is None:
        raise RuntimeError("detector not initialised in worker")
    output = []
    for path, keep_map in tasks:
        result = detector.score([path])[0]
        output.append(
            {
                "path": path,
                "score": float(result.score),
                "map": result.map.astype(np.float32) if keep_map and result.map is not None else None,
            }
        )
    return output


def _score_parallel(detector, tasks: list[tuple[str, bool]], n_jobs: int) -> list[dict]:
    global _GLOBAL_DETECTOR
    if not tasks:
        return []
    if n_jobs <= 1 or len(tasks) <= 1:
        _GLOBAL_DETECTOR = detector
        _worker_init()
        return _worker_score(tasks)
    _GLOBAL_DETECTOR = detector
    chunks = [tasks[index::n_jobs] for index in range(n_jobs) if tasks[index::n_jobs]]
    context = mp.get_context("fork")
    with context.Pool(
        processes=min(n_jobs, len(chunks)), initializer=_worker_init
    ) as pool:
        parts = pool.map(_worker_score, chunks)
    _GLOBAL_DETECTOR = None
    by_path = {}
    for part in parts:
        for item in part:
            by_path[item["path"]] = item
    return [by_path[path] for path, _ in tasks]


def _ensure_treated_images(
    robust_root: Path,
    manifest: dict,
    treatment: str,
    illum_sigma_px: float,
    cache_root: Path,
) -> dict[str, str]:
    """Materialise pixel-treated evaluation images once in the ignored cache."""
    if treatment == "none":
        return {
            entry["image_path"]: str(robust_root / entry["image_path"])
            for entry in manifest["entries"]
            if entry["kind"] != "fit_augmented"
        }
    mapping = {}
    for entry in manifest["entries"]:
        if entry["kind"] == "fit_augmented":
            continue
        source = robust_root / entry["image_path"]
        relative = Path(treatment) / entry["image_path"]
        target = cache_root / relative
        if not target.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(source) as handle:
                rgb = np.asarray(handle.convert("RGB"), dtype=np.uint8)
            treated = apply_treatment(rgb, treatment, illum_sigma_px=illum_sigma_px)
            Image.fromarray(treated, mode="RGB").save(target)
        mapping[entry["image_path"]] = str(target)
    return mapping


def _image_auc(scores: list[float], labels: list[int]) -> dict:
    labels_array = np.asarray(labels, dtype=int)
    scores_array = np.asarray(scores, dtype=np.float64)
    return {
        "auroc": float(roc_auc_score(labels_array, scores_array)),
        "ap": float(average_precision_score(labels_array, scores_array)),
        "n_normal": int((labels_array == 0).sum()),
        "n_defect": int((labels_array == 1).sum()),
    }


def _bootstrap_auroc(scores, labels, groups, *, iterations: int, seed: int) -> list[float]:
    """Block bootstrap by source base: resample bases with replacement.

    All images sharing a source base (one normal + three synthetic defects) are
    drawn or dropped together, preserving within-base dependence.
    """
    scores = np.asarray(scores, dtype=np.float64)
    labels = np.asarray(labels, dtype=int)
    groups = np.asarray([str(group) for group in groups])
    bases = sorted(set(groups.tolist()))
    indices_by_base = [np.flatnonzero(groups == base) for base in bases]
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(iterations):
        chosen = rng.choice(len(indices_by_base), size=len(indices_by_base), replace=True)
        index = np.concatenate([indices_by_base[position] for position in chosen])
        sample_labels = labels[index]
        if sample_labels.min() == sample_labels.max():
            continue
        values.append(float(roc_auc_score(sample_labels, scores[index])))
    if not values:
        return [float("nan"), float("nan")]
    return [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))]


def _grouped_bar_chart(
    path: Path,
    *,
    title: str,
    labels: list[str],
    series: list[tuple[str, list[float], tuple[int, int, int]]],
    y_label: str = "AUROC",
) -> None:
    width, height = 1000, 560
    image = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    left, right, top, bottom = 80, width - 30, 55, height - 110
    draw.text((left, 14), title, fill=(0, 0, 0), font=font)
    for tick in range(6):
        value = tick / 5.0
        y = bottom - value * (bottom - top)
        draw.line([(left, y), (right, y)], fill=(230, 230, 230))
        draw.text((8, y - 5), f"{value:.1f}", fill=(0, 0, 0), font=font)
    draw.text((8, top - 22), y_label, fill=(0, 0, 0), font=font)
    group_width = (right - left) / max(len(labels), 1)
    bar_width = min(28.0, (group_width - 12) / max(len(series), 1))
    for index, label in enumerate(labels):
        centre = left + (index + 0.5) * group_width
        draw.text((centre - 25, bottom + 8), label[:18], fill=(0, 0, 0), font=font)
        for series_index, (name, values, colour) in enumerate(series):
            value = float(values[index]) if index < len(values) else 0.0
            y = bottom - max(0.0, min(1.0, value)) * (bottom - top)
            x0 = centre - (len(series) * bar_width) / 2 + series_index * bar_width
            draw.rectangle([x0, y, x0 + bar_width - 4, bottom], fill=colour)
    legend_y = 34
    x_legend = right - 190
    for name, _, colour in series:
        draw.rectangle([x_legend, legend_y, x_legend + 14, legend_y + 10], fill=colour)
        draw.text((x_legend + 20, legend_y - 2), name, fill=(0, 0, 0), font=font)
        legend_y += 16
    image.save(path)


# ---------------------------------------------------------------------------
# M1 runs


def _build_m1_detector(method: str, cfg: dict):
    sigma = float(cfg["m1"]["map_sigma_px"])
    if method == "hog-lbp":
        params = cfg["m1"]["hog_lbp"]
        return HogLbpDetector(
            nu=float(params["nu"]),
            use_hog=True,
            use_lbp=True,
            sigma=sigma,
        )
    if method == "resnet-nn":
        return ResNetNN(
            seed=int(cfg["seeds"]["bank"]),
            bank_cap=int(cfg["m1"]["resnet_nn"]["bank_cap"]),
            sigma=sigma,
        )
    if method == "patchcore-lite":
        params = cfg["m1"]["patchcore_lite"]
        return PatchCoreLite(
            seed=int(cfg["seeds"]["bank"]),
            ratio=float(params["coreset_ratio"]),
            cap=int(params["coreset_cap"]),
            sigma=sigma,
        )
    raise ValueError(f"unknown M1 method: {method}")


def _run_m1(args, cfg: dict, method: str) -> int:
    base_entry = get_dataset(args.registry, cfg["datasets"]["base"], args.data_root)
    base_root = Path(base_entry["root"])
    robust_root, manifest_path, manifest = _load_robust_dataset(args, cfg)
    manifest_sha = sha256_file(manifest_path)
    split = json.loads(M2_SPLIT.read_text())
    clean_fit = normal_image_paths(
        base_root, [f"train/good/{name}" for name in sorted(split["fit"])]
    )
    augmented_fit = [
        robust_root / entry["image_path"]
        for entry in manifest["entries"]
        if entry["kind"] == "fit_augmented"
    ]
    eval_entries = [entry for entry in manifest["entries"] if entry["kind"] != "fit_augmented"]

    protocol_version = str(cfg.get("version", "1.0"))
    experiment = f"{cfg.get('experiment', 'R1')}-M1"
    payload = {
        "experiment": experiment,
        "protocol_version": protocol_version,
        "method": method,
        "config": cfg,
    }
    run = RunRecord(
        args.out_root,
        module="R1",
        run_id=make_run_id("R1", payload),
        config={"experiment": experiment, "method": method, "parameters": cfg},
        run_class="final",
    )
    n_jobs = int(cfg.get("n_jobs", 4))
    bootstrap_iterations = int(cfg["bootstrap"]["iterations"])
    bootstrap_seed = int(cfg["seeds"]["bootstrap"])
    illum_sigma = float(cfg["treatments"]["illum_norm"]["sigma_px"])
    treatments = list(cfg["treatments"]["m1"])
    cache_key = hashlib.sha256(
        json.dumps(
            {
                "dataset_id": manifest["dataset_id"],
                "seed": manifest["seed"],
                "treatments": cfg["treatments"],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()[:10]
    cache_root = TREATED_CACHE / cache_key
    images_by_treatment = {
        treatment: _ensure_treated_images(
            robust_root, manifest, treatment, illum_sigma, cache_root
        )
        for treatment in treatments
    }

    regimes = {
        "clean": {"fit_images": clean_fit, "fit_count": len(clean_fit)},
        "augmented": {
            "fit_images": [*clean_fit, *augmented_fit],
            "fit_count": len(clean_fit) + len(augmented_fit),
        },
    }
    results: dict[str, dict] = {}
    per_item_rows: list[dict] = []
    t0 = time.perf_counter()
    for regime, spec in regimes.items():
        detector = _build_m1_detector(method, cfg)
        fit_start = time.perf_counter()
        detector.fit(spec["fit_images"])
        fit_seconds = time.perf_counter() - fit_start
        run.log(
            f"{method} {regime}: fit on {spec['fit_count']} normal images in {fit_seconds:.1f}s"
        )
        regime_metrics = {
            "fit_images": spec["fit_count"],
            "fit_seconds": fit_seconds,
            "detector": detector.metadata(),
            "conditions": {},
        }
        for condition in CONDITIONS:
            condition_entries = [
                entry for entry in eval_entries if entry["condition"] == condition
            ]
            normals = [entry for entry in condition_entries if entry["kind"] == "eval_normal"]
            defects = [entry for entry in condition_entries if entry["kind"] == "eval_defect"]
            condition_metrics = {}
            for treatment in treatments:
                tasks = [
                    (
                        images_by_treatment[treatment][entry["image_path"]],
                        entry["kind"] == "eval_defect",
                    )
                    for entry in condition_entries
                ]
                scored_list = _score_parallel(detector, tasks, n_jobs)
                scored_by_path = {item["path"]: item for item in scored_list}
                normal_scores = [
                    scored_by_path[images_by_treatment[treatment][entry["image_path"]]]["score"]
                    for entry in normals
                ]
                defect_scores = [
                    scored_by_path[images_by_treatment[treatment][entry["image_path"]]]["score"]
                    for entry in defects
                ]
                all_scores = normal_scores + defect_scores
                all_labels = [0] * len(normal_scores) + [1] * len(defect_scores)
                all_groups = [entry["source"] for entry in normals] + [
                    entry["source"] for entry in defects
                ]
                image_metrics = _image_auc(all_scores, all_labels)
                if treatment == "none":
                    image_metrics["auroc_ci95"] = _bootstrap_auroc(
                        all_scores,
                        all_labels,
                        all_groups,
                        iterations=bootstrap_iterations,
                        seed=bootstrap_seed,
                    )
                    image_metrics["auroc_ci_method"] = (
                        "block bootstrap by source base "
                        f"({len(set(all_groups))} bases)"
                    )
                maps = []
                masks = []
                for entry in defects:
                    item = scored_by_path[images_by_treatment[treatment][entry["image_path"]]]
                    if item["map"] is None:
                        raise RuntimeError(f"missing score map for defect {entry['id']}")
                    maps.append(item["map"])
                    masks.append(load_mask(robust_root / entry["mask_path"]))
                pixel_auroc, pixel_ap = pixel_scores(np.stack(maps), np.stack(masks))
                pixel_metrics = {
                    "auroc": float(pixel_auroc),
                    "ap": float(pixel_ap),
                    "n_images": len(defects),
                    "note": "pooled over defect images only; synthetic exact masks",
                }
                condition_metrics[treatment] = {
                    "image": image_metrics,
                    "pixel": pixel_metrics,
                }
                for entry in condition_entries:
                    score = scored_by_path[images_by_treatment[treatment][entry["image_path"]]]["score"]
                    per_item_rows.append(
                        {
                            "method": method,
                            "regime": regime,
                            "condition": condition,
                            "treatment": treatment,
                            "id": entry["id"],
                            "type": entry["type"],
                            "source": entry["source"],
                            "label": 0 if entry["kind"] == "eval_normal" else 1,
                            "score": f"{score:.6f}",
                        }
                    )
                run.log(
                    f"{method} {regime} {condition} {treatment}: "
                    f"image AUROC {image_metrics['auroc']:.4f}"
                    + (
                        f", pixel AUROC {pixel_metrics['auroc']:.4f}"
                        if pixel_metrics is not None
                        else ""
                    )
                )
            raw = condition_metrics["none"]["image"]
            regime_metrics["conditions"][condition] = condition_metrics
            regime_metrics.setdefault("summary_raw", {})[condition] = raw
        results[regime] = regime_metrics

    for condition in CONDITIONS:
        clean = results["clean"]["summary_raw"][condition]
        augmented = results["augmented"]["summary_raw"][condition]
        results.setdefault("deltas_raw_image_auroc", {})[condition] = (
            float(augmented["auroc"] - clean["auroc"])
        )

    figures = run.path / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    _grouped_bar_chart(
        figures / "image_auroc_clean_vs_augmented.png",
        title=f"{cfg.get('experiment', 'R1')} {method}: image AUROC by condition (raw input)",
        labels=list(CONDITIONS),
        series=[
            (
                "clean bank",
                [results["clean"]["summary_raw"][c]["auroc"] for c in CONDITIONS],
                (60, 110, 190),
            ),
            (
                "augmented bank",
                [results["augmented"]["summary_raw"][c]["auroc"] for c in CONDITIONS],
                (200, 90, 35),
            ),
        ],
    )
    _grouped_bar_chart(
        figures / "pixel_auroc_clean_vs_augmented.png",
        title=f"{cfg.get('experiment', 'R1')} {method}: pixel AUROC on synthetic defects (raw input)",
        labels=list(CONDITIONS),
        series=[
            (
                "clean bank",
                [
                    results["clean"]["conditions"][c]["none"]["pixel"]["auroc"]
                    for c in CONDITIONS
                ],
                (60, 110, 190),
            ),
            (
                "augmented bank",
                [
                    results["augmented"]["conditions"][c]["none"]["pixel"]["auroc"]
                    for c in CONDITIONS
                ],
                (200, 90, 35),
            ),
        ],
    )
    metrics = {
        "module": "R1",
        "experiment": experiment,
        "protocol_version": protocol_version,
        "target_module": "M1",
        "method": method,
        "dataset_id": cfg["datasets"]["robust"],
        "dataset_label": "synthetic_dataset",
        "base_images_label": "real_dataset",
        "statement": "perturbed normal and synthetic-defect images; not a sealed M1 test result",
        "n_eval_bases": len(manifest["eval_bases"]),
        "dataset_counts": manifest["counts"],
        "dataset_files": len(manifest["files"]),
        "eval_bases": manifest["eval_bases"],
        "conditions": list(CONDITIONS),
        "treatments": treatments,
        "seed": int(cfg["seeds"]["condition"]),
        "manifest_sha256": manifest_sha,
        "results": results,
        "cost_seconds": time.perf_counter() - t0,
    }
    run.write_metadata(
        {
            "dataset_id": cfg["datasets"]["robust"],
            "protocol_version": protocol_version,
            "dataset_label": "synthetic_dataset",
            "base_images_label": "real_dataset",
            "manifest_sha256": manifest_sha,
            "split_sha256": manifest["split_sha256"],
            "dataset_counts": manifest["counts"],
            "dataset_files": len(manifest["files"]),
            "eval_bases": manifest["eval_bases"],
            "seed": int(cfg["seeds"]["condition"]),
            "method": method,
            "versions": _versions(),
            "hardware": {"cpu_count": os.cpu_count(), "platform": platform.platform()},
            "test_split_opened": False,
            "m1_test_masks_opened": False,
            "m1_official_test_used": False,
            "robust_synthetic_masks_opened": True,
            "m2_synthetic_masks_opened": False,
        }
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(per_item_rows)
    run.write_summary(_summary_m1(method, metrics))
    run.log(f"done {method} {experiment} in {time.perf_counter() - t0:.1f}s")
    print(json.dumps({"run_id": run.run_id, "path": str(run.path)}, indent=2))
    return 0


# ---------------------------------------------------------------------------
# M2 run


def _m2_fit_worker(path: str, slic_cfg: dict, lam: float):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    extractor = RegionFeatureExtractor(rgb, lab=lab)
    _, f1 = extractor.features(labels)
    merged = cut_rag(labels, build_rag(lab, labels), lam)
    _, f2 = extractor.features(merged)
    return f1, f2


def _m2_val_worker(path: str, slic_cfg: dict, lam: float):
    rgb = load_rgb(path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    merged = cut_rag(labels, build_rag(lab, labels), lam)
    extractor = RegionFeatureExtractor(rgb, lab=lab)
    _, f2 = extractor.features(merged)
    return f2


def _m2_eval_worker(
    image_path: str,
    mask_path: str | None,
    slic_cfg: dict,
    lam: float,
    illum_sigma: float,
) -> dict:
    rgb = load_rgb(image_path)
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    labels = segment_slic(rgb, **slic_cfg)
    merged = cut_rag(labels, build_rag(lab, labels), lam)
    extractor = RegionFeatureExtractor(rgb, lab=lab)
    _, f1 = extractor.features(labels)
    _, f2 = extractor.features(merged)
    lab_norm = illumination_normalize_lab(lab, sigma_px=illum_sigma)
    extractor_norm = RegionFeatureExtractor(rgb, lab=lab_norm)
    _, f1_norm = extractor_norm.features(labels)
    _, f2_norm = extractor_norm.features(merged)
    result = {"f1": f1, "f2": f2, "f1_norm": f1_norm, "f2_norm": f2_norm}
    if mask_path is not None:
        mask = load_mask(mask_path)
        result["mask_pixels"] = int(mask.sum())
        for level, dense in (("N1", labels), ("N2", merged)):
            _, inverse = np.unique(dense, return_inverse=True)
            dense_d = inverse.reshape(dense.shape).astype(np.int32)
            n = int(dense_d.max()) + 1
            areas = np.bincount(dense_d.ravel(), minlength=n).astype(np.float64)
            positives = np.bincount(dense_d[mask], minlength=n).astype(np.float64)
            result[f"areas_{level}"] = areas
            result[f"positives_{level}"] = positives
    return result


def _aggregate_tables(tables: list[dict]) -> tuple[float, float]:
    scores = np.concatenate([table["scores"] for table in tables])
    areas = np.concatenate([table["areas"] for table in tables])
    positives = np.concatenate([table["positives"] for table in tables])
    return region_table_pixel_metrics(scores, areas, positives)


def _calibrate_thresholds(region_scores: list[np.ndarray], quantile: float) -> dict:
    """Calibrate separate image-level and region-level thresholds on normals.

    ``region_scores`` contains one array of N2 scores per calibration image.
    The pooled region scores define ``tau_region`` for N3 proposals; the
    per-image maxima define ``tau_image`` for image-level alerts, because
    comparing a maximum to a threshold calibrated on individual regions
    inflates the image-level false-alert rate with the number of regions.
    """
    score_arrays = [np.asarray(scores, dtype=np.float64) for scores in region_scores]
    if not score_arrays or any(scores.size == 0 for scores in score_arrays):
        raise ValueError("calibration requires non-empty region scores per image")
    pooled = np.concatenate(score_arrays)
    image_maxima = np.array([float(np.max(scores)) for scores in score_arrays])
    tau_region = float(np.quantile(pooled, quantile, method="linear"))
    tau_image = float(np.quantile(image_maxima, quantile, method="linear"))
    return {
        "tau_region": tau_region,
        "tau_image": tau_image,
        "tau_quantile": float(quantile),
        "n_regions": int(pooled.size),
        "n_regions_at_or_above_tau_region": int((pooled >= tau_region).sum()),
        "n_calibration_images": len(score_arrays),
        "n_images_at_or_above_tau_image": int((image_maxima >= tau_image).sum()),
        "calibration_eval_overlap": 0,
    }


def _proposal_stats(
    tables: list[dict], mask_pixels: list[int], tau: float, iou_threshold: float = 0.5
) -> dict:
    total = 0
    correct = 0
    images_detected = 0
    for table, mask_area in zip(tables, mask_pixels):
        scores = table["scores"]
        areas = table["areas"]
        positives = table["positives"]
        qualifying = scores >= tau
        union = areas + float(mask_area) - positives
        iou = np.divide(
            positives, np.maximum(union, 1e-12), out=np.zeros_like(positives)
        )
        hit = qualifying & (iou >= iou_threshold)
        n_props = int(qualifying.sum())
        n_hit = int(hit.sum())
        total += n_props
        correct += n_hit
        images_detected += int(n_hit > 0)
    return {
        "total_proposals": total,
        "true_positive": correct,
        "false_positive": total - correct,
        "precision": float(correct / total) if total else 0.0,
        "recall": float(images_detected / len(tables)) if tables else 0.0,
        "images_with_correct_proposal": images_detected,
        "n_images": len(tables),
        "iou_threshold": iou_threshold,
        "tau_region": float(tau),
    }


def _run_m2(args, cfg: dict) -> int:
    robust_root, manifest_path, manifest = _load_robust_dataset(args, cfg)
    manifest_sha = sha256_file(manifest_path)
    split = json.loads(M2_SPLIT.read_text())
    calibration_bases = _calibration_bases(manifest, split, cfg)
    base_entry = get_dataset(args.registry, cfg["datasets"]["base"], args.data_root)
    base_root = Path(base_entry["root"])
    protocol_version = str(cfg.get("version", "1.0"))
    experiment = f"{cfg.get('experiment', 'R1')}-M2"

    m2_cfg = load_config()
    freeze, freeze_sha = load_and_verify_freeze(config=m2_cfg)
    lam = float(freeze["lambda_ref"])
    slic_cfg = m2_cfg["slic"]
    region_cfg = m2_cfg["region_score"]
    k = int(region_cfg["k"])
    ks = tuple(sorted({k, *[int(value) for value in region_cfg["k_sensitivity"]]}))
    clip = float(region_cfg["clip"])
    tau_q = float(region_cfg["tau_quantile"])
    illum_sigma = float(cfg["treatments"]["illum_norm"]["sigma_px"])
    n_jobs = int(cfg.get("n_jobs", 4))
    bootstrap_iterations = int(cfg["bootstrap"]["iterations"])
    bootstrap_seed = int(cfg["seeds"]["bootstrap"])

    payload = {
        "experiment": experiment,
        "protocol_version": protocol_version,
        "method": "m2",
        "config": cfg,
        "freeze_sha256": freeze_sha,
    }
    run = RunRecord(
        args.out_root,
        module="R1",
        run_id=make_run_id("R1", payload),
        config={
            "experiment": experiment,
            "protocol_version": protocol_version,
            "method": "m2",
            "parameters": cfg,
            "freeze_sha256": freeze_sha,
            "m2_config_sha256": hashlib.sha256(
                json.dumps(m2_cfg, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
        },
        run_class="final",
    )
    t0 = time.perf_counter()

    clean_fit_paths = normal_image_paths(
        base_root, [f"train/good/{name}" for name in sorted(split["fit"])]
    )
    augmented_paths = [
        robust_root / entry["image_path"]
        for entry in manifest["entries"]
        if entry["kind"] == "fit_augmented"
    ]
    fit_start = time.perf_counter()
    chunks = [clean_fit_paths[index : index + 12] for index in range(0, len(clean_fit_paths), 12)]
    clean_features = []
    for chunk in chunks:
        clean_features.extend(
            Parallel(n_jobs=n_jobs)(
                delayed(_m2_fit_worker)(str(path), slic_cfg, lam) for path in chunk
            )
        )
    aug_chunks = [augmented_paths[index : index + 12] for index in range(0, len(augmented_paths), 12)]
    augmented_features = []
    for chunk in aug_chunks:
        augmented_features.extend(
            Parallel(n_jobs=n_jobs)(
                delayed(_m2_fit_worker)(str(path), slic_cfg, lam) for path in chunk
            )
        )
    run.log(
        f"{experiment}: extracted fit features for {len(clean_fit_paths)} clean + "
        f"{len(augmented_paths)} augmented images in {time.perf_counter() - fit_start:.1f}s"
    )

    clean_n1 = RegionModel(k=k, ks=ks, clip=clip).fit([f1 for f1, _ in clean_features])
    clean_n2 = RegionModel(k=k, ks=ks, clip=clip).fit([f2 for _, f2 in clean_features])
    all_f1 = [f1 for f1, _ in clean_features] + [f1 for f1, _ in augmented_features]
    all_f2 = [f2 for _, f2 in clean_features] + [f2 for _, f2 in augmented_features]
    aug_n1 = RegionModel(k=k, ks=ks, clip=clip).fit(all_f1)
    aug_n2 = RegionModel(k=k, ks=ks, clip=clip).fit(all_f2)
    models = {
        "clean": {"N1": clean_n1, "N2": clean_n2, "fit_images": len(clean_fit_paths)},
        "augmented": {
            "N1": aug_n1,
            "N2": aug_n2,
            "fit_images": len(clean_fit_paths) + len(augmented_paths),
        },
    }
    run.log(
        f"{experiment}: fitted banks "
        + ", ".join(
            f"{name} N1 {models[name]['N1'].n_fit_regions}/N2 {models[name]['N2'].n_fit_regions}"
            for name in models
        )
    )

    calib_paths = normal_image_paths(
        base_root, [f"train/good/{name}" for name in calibration_bases]
    )
    if len(calib_paths) != len(calibration_bases):
        raise RuntimeError("calibration image count mismatch")
    calib_chunks = [calib_paths[index : index + 12] for index in range(0, len(calib_paths), 12)]
    calib_f2 = []
    for chunk in calib_chunks:
        calib_f2.extend(
            Parallel(n_jobs=n_jobs)(
                delayed(_m2_val_worker)(str(path), slic_cfg, lam) for path in chunk
            )
        )
    taus = {}
    for regime in ("clean", "augmented"):
        scores = [models[regime]["N2"].scores(f2)[k] for f2 in calib_f2]
        calibration = _calibrate_thresholds(scores, tau_q)
        if calibration["n_calibration_images"] != len(calib_paths):
            raise RuntimeError("calibration image count mismatch")
        taus[regime] = calibration
        run.log(
            f"{experiment} {regime}: tau_region={calibration['tau_region']:.6f} "
            f"(N2 Q{tau_q:g} from {calibration['n_regions']} clean normal regions), "
            f"tau_image={calibration['tau_image']:.6f} "
            f"(N2 Q{tau_q:g} from {calibration['n_calibration_images']} per-image maxima) "
            f"across {len(calib_paths)} calibration images "
            f"(0 overlap with {len(manifest['eval_bases'])} eval bases)"
        )

    eval_entries = [entry for entry in manifest["entries"] if entry["kind"] != "fit_augmented"]
    entry_by_id = {entry["id"]: entry for entry in eval_entries}
    results: dict[str, dict] = {}
    per_item_rows: list[dict] = []
    for regime in ("clean", "augmented"):
        results[regime] = {
            "fit_images": models[regime]["fit_images"],
            "models": {
                "N1": models[regime]["N1"].metadata(),
                "N2": models[regime]["N2"].metadata(),
            },
            "calibration": taus[regime],
            "conditions": {},
        }
    for condition in CONDITIONS:
        condition_entries = [entry for entry in eval_entries if entry["condition"] == condition]
        chunks = [condition_entries[index : index + 8] for index in range(0, len(condition_entries), 8)]
        features = []
        for chunk in chunks:
            features.extend(
                Parallel(n_jobs=n_jobs)(
                    delayed(_m2_eval_worker)(
                        str(robust_root / entry["image_path"]),
                        str(robust_root / entry["mask_path"]) if entry["kind"] == "eval_defect" else None,
                        slic_cfg,
                        lam,
                        illum_sigma,
                    )
                    for entry in chunk
                )
            )
        normal_indices = [i for i, e in enumerate(condition_entries) if e["kind"] == "eval_normal"]
        defect_indices = [i for i, e in enumerate(condition_entries) if e["kind"] == "eval_defect"]
        mask_pixels = [features[i]["mask_pixels"] for i in defect_indices]

        for regime in ("clean", "augmented"):
            condition_result = {}
            for treatment in cfg["treatments"]["m2"]:
                suffix = "" if treatment == "raw" else "_norm"
                treatment_result = {"levels": {}}
                for level in ("N1", "N2"):
                    model = models[regime][level]
                    score_arrays = [
                        model.scores(features[i][f"f{level[1].lower()}{suffix}"])[k]
                        for i in range(len(features))
                    ]
                    defect_tables = []
                    for pos, index in enumerate(defect_indices):
                        entry = condition_entries[index]
                        scores = score_arrays[index]
                        table = {
                            "scores": scores,
                            "areas": features[index][f"areas_{level}"],
                            "positives": features[index][f"positives_{level}"],
                        }
                        defect_tables.append(table)
                        if treatment == "raw":
                            single_auroc, single_ap = _aggregate_tables([table])
                            per_item_rows.append(
                                {
                                    "regime": regime,
                                    "condition": condition,
                                    "treatment": treatment,
                                    "level": level,
                                    "id": entry["id"],
                                    "type": entry["type"],
                                    "source": entry["source"],
                                    "mask_pixels": entry["mask_pixels"],
                                    "auroc": f"{single_auroc:.6f}",
                                    "ap": f"{single_ap:.6f}",
                                }
                            )
                    pixel_auroc, pixel_ap = _aggregate_tables(defect_tables)
                    level_result = {
                        "pixel": {"auroc": float(pixel_auroc), "ap": float(pixel_ap)},
                    }
                    if level == "N2":
                        image_scores = [float(np.max(score_arrays[i])) for i in range(len(features))]
                        normal_scores = [image_scores[i] for i in normal_indices]
                        defect_scores = [image_scores[i] for i in defect_indices]
                        labels = [0] * len(normal_scores) + [1] * len(defect_scores)
                        groups = [condition_entries[i]["source"] for i in normal_indices] + [
                            condition_entries[i]["source"] for i in defect_indices
                        ]
                        image_metrics = _image_auc(normal_scores + defect_scores, labels)
                        if treatment == "raw":
                            image_metrics["auroc_ci95"] = _bootstrap_auroc(
                                normal_scores + defect_scores,
                                labels,
                                groups,
                                iterations=bootstrap_iterations,
                                seed=bootstrap_seed,
                            )
                            image_metrics["auroc_ci_method"] = (
                                "block bootstrap by source base "
                                f"({len(set(groups))} bases)"
                            )
                        tau_region = taus[regime]["tau_region"]
                        tau_image = taus[regime]["tau_image"]
                        level_result["image_diagnostic"] = image_metrics
                        level_result["alert_at_tau_image"] = {
                            "normal_rate": float(np.mean([s >= tau_image for s in normal_scores])),
                            "defect_rate": float(np.mean([s >= tau_image for s in defect_scores])),
                            "n_normal": len(normal_scores),
                            "n_defect": len(defect_scores),
                            "tau_image": float(tau_image),
                        }
                        level_result["proposals_N3"] = _proposal_stats(
                            defect_tables, mask_pixels, tau_region
                        )
                    treatment_result["levels"][level] = level_result
                condition_result[treatment] = treatment_result
            results[regime]["conditions"][condition] = condition_result
            run.log(
                f"{experiment} {regime} {condition} raw: N2 pixel AUROC "
                f"{condition_result['raw']['levels']['N2']['pixel']['auroc']:.4f}"
            )

    for condition in CONDITIONS:
        clean = results["clean"]["conditions"][condition]["raw"]["levels"]["N2"]["pixel"]["auroc"]
        augmented = results["augmented"]["conditions"][condition]["raw"]["levels"]["N2"]["pixel"]["auroc"]
        results.setdefault("deltas_raw_N2_pixel_auroc", {})[condition] = float(augmented - clean)

    figures = run.path / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    _grouped_bar_chart(
        figures / "N2_pixel_auroc_clean_vs_augmented.png",
        title=f"{experiment}: N2 pixel AUROC on synthetic defects by condition (raw)",
        labels=list(CONDITIONS),
        series=[
            (
                "clean bank",
                [
                    results["clean"]["conditions"][c]["raw"]["levels"]["N2"]["pixel"]["auroc"]
                    for c in CONDITIONS
                ],
                (60, 110, 190),
            ),
            (
                "augmented bank",
                [
                    results["augmented"]["conditions"][c]["raw"]["levels"]["N2"]["pixel"]["auroc"]
                    for c in CONDITIONS
                ],
                (200, 90, 35),
            ),
        ],
    )
    _grouped_bar_chart(
        figures / "N2_image_auroc_clean_vs_augmented.png",
        title=f"{experiment}: N2 max-region image diagnostic AUROC by condition (raw)",
        labels=list(CONDITIONS),
        series=[
            (
                "clean bank",
                [
                    results["clean"]["conditions"][c]["raw"]["levels"]["N2"][
                        "image_diagnostic"
                    ]["auroc"]
                    for c in CONDITIONS
                ],
                (60, 110, 190),
            ),
            (
                "augmented bank",
                [
                    results["augmented"]["conditions"][c]["raw"]["levels"]["N2"][
                        "image_diagnostic"
                    ]["auroc"]
                    for c in CONDITIONS
                ],
                (200, 90, 35),
            ),
        ],
    )
    metrics = {
        "module": "R1",
        "experiment": experiment,
        "protocol_version": protocol_version,
        "target_module": "M2",
        "method": "m2_region_score",
        "dataset_id": cfg["datasets"]["robust"],
        "dataset_label": "synthetic_dataset",
        "base_images_label": "real_dataset",
        "statement": "perturbed normal and synthetic-defect images; not a sealed M2 test result",
        "n_eval_bases": len(manifest["eval_bases"]),
        "calibration_bases": calibration_bases,
        "n_calibration_bases": len(calibration_bases),
        "calibration_eval_disjoint": True,
        "dataset_counts": manifest["counts"],
        "dataset_files": len(manifest["files"]),
        "eval_bases": manifest["eval_bases"],
        "conditions": list(CONDITIONS),
        "treatments": list(cfg["treatments"]["m2"]),
        "seed": int(cfg["seeds"]["condition"]),
        "manifest_sha256": manifest_sha,
        "lambda_ref": lam,
        "freeze_sha256": freeze_sha,
        "results": results,
        "cost_seconds": time.perf_counter() - t0,
    }
    run.write_metadata(
        {
            "dataset_id": cfg["datasets"]["robust"],
            "protocol_version": protocol_version,
            "dataset_label": "synthetic_dataset",
            "base_images_label": "real_dataset",
            "manifest_sha256": manifest_sha,
            "split_sha256": manifest["split_sha256"],
            "dataset_counts": manifest["counts"],
            "dataset_files": len(manifest["files"]),
            "eval_bases": manifest["eval_bases"],
            "calibration_bases": calibration_bases,
            "n_calibration_bases": len(calibration_bases),
            "calibration_eval_disjoint": True,
            "seed": int(cfg["seeds"]["condition"]),
            "freeze_sha256": freeze_sha,
            "lambda_ref": lam,
            "versions": _versions(),
            "hardware": {"cpu_count": os.cpu_count(), "platform": platform.platform()},
            "test_split_opened": False,
            "m1_test_masks_opened": False,
            "m1_official_test_used": False,
            "robust_synthetic_masks_opened": True,
            "m2_synthetic_masks_opened": True,
        }
    )
    run.write_metrics(_clean(metrics))
    run.write_per_item(per_item_rows)
    run.write_summary(_summary_m2(metrics))
    run.log(f"done M2 {experiment} in {time.perf_counter() - t0:.1f}s")
    print(json.dumps({"run_id": run.run_id, "path": str(run.path)}, indent=2))
    return 0


# ---------------------------------------------------------------------------
# helpers and summaries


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


def _versions() -> dict:
    from importlib.metadata import version

    names = [
        "numpy",
        "scikit-learn",
        "scikit-image",
        "scipy",
        "opencv-python-headless",
        "pillow",
        "torch",
        "torchvision",
        "joblib",
    ]
    return {name: version(name) for name in names}


def _summary_m1(method: str, metrics: dict) -> str:
    dataset_id = metrics.get("dataset_id", "synth-bottle-robust-v1")
    experiment = metrics.get("experiment", "R1-M1")
    lines = [
        f"# {experiment} {method} — robustness diagnostic",
        "",
        f"- Protocol version: `{metrics.get('protocol_version', 'unknown')}`.",
        f"- Data: `{dataset_id}` (`synthetic_dataset` perturbations of MVTec `real_dataset` train/good normals; synthetic exact masks).",
        "- Not a sealed M1 test result; the official test split and masks were never read.",
        f"- Conditions: {', '.join(metrics['conditions'])}; M1 treatments: {', '.join(metrics['treatments'])}.",
        f"- Clean-trained bank vs augmented bank (84 perturbed fit copies added); fit counts: "
        f"{metrics['results']['clean']['fit_images']} vs {metrics['results']['augmented']['fit_images']}.",
        "",
        "| Condition | Clean image AUROC | Augmented image AUROC | Delta | Clean pixel AUROC | Augmented pixel AUROC |",
        "|---|---|---|---|---|---|",
    ]
    for condition in metrics["conditions"]:
        clean = metrics["results"]["clean"]["conditions"][condition]["none"]
        aug = metrics["results"]["augmented"]["conditions"][condition]["none"]
        lines.append(
            f"| {condition} | {clean['image']['auroc']:.4f} | {aug['image']['auroc']:.4f} | "
            f"{aug['image']['auroc'] - clean['image']['auroc']:+.4f} | "
            f"{clean['pixel']['auroc']:.4f} | {aug['pixel']['auroc']:.4f} |"
        )
    lines += [
        "",
        "Pixel AUROC pooled over 42 synthetic defect images with exact masks; no normal images in the pixel pool.",
        "",
        f"Dataset size (`{dataset_id}`, `synthetic_dataset`): "
        + ", ".join(f"{key}={value}" for key, value in metrics.get("dataset_counts", {}).items())
        + f"; {metrics.get('dataset_files', '?')} PNG files; eval bases={len(metrics.get('eval_bases', []))}.",
        "",
        "Image AUROC by condition and test-time treatment (raw vs treatment; M1 pixel treatments):",
        "",
        "| Condition | clean none | clean illum_norm | clean median3 | augmented none | augmented illum_norm | augmented median3 |",
        "|---|---|---|---|---|---|---|",
    ]
    for condition in metrics["conditions"]:
        values = []
        for regime in ("clean", "augmented"):
            for treatment in metrics["treatments"]:
                values.append(
                    metrics["results"][regime]["conditions"][condition][treatment]["image"]["auroc"]
                )
        lines.append(
            f"| {condition} | "
            + " | ".join(f"{value:.4f}" for value in values[:3])
            + " | "
            + " | ".join(f"{value:.4f}" for value in values[3:])
            + " |"
        )
    return "\n".join(lines) + "\n"


def _summary_m2(metrics: dict) -> str:
    dataset_id = metrics.get("dataset_id", "synth-bottle-robust-v1")
    experiment = metrics.get("experiment", "R1-M2")
    lines = [
        f"# {experiment} — region model robustness diagnostic",
        "",
        f"- Protocol version: `{metrics.get('protocol_version', 'unknown')}`.",
        f"- Data: `{dataset_id}` (`synthetic_dataset` perturbations + synthetic exact masks); base normals from `real_dataset`.",
        "- Not a sealed M2 test result; M1 test split and masks were never read.",
        f"- Conditions: {', '.join(metrics['conditions'])}; feature treatments: {', '.join(metrics['treatments'])}.",
        f"- Fit counts: clean {metrics['results']['clean']['fit_images']} vs augmented {metrics['results']['augmented']['fit_images']}.",
        f"- Calibration: `tau_region` (Q0.95 of pooled N2 region scores, N3 proposals) and "
        f"`tau_image` (Q0.95 of per-image maximum N2 scores, image alerts) calibrated on "
        f"{metrics.get('n_calibration_bases', '?')} normal_val images "
        f"disjoint from the {metrics.get('n_eval_bases', '?')} evaluation bases "
        f"(`calibration_eval_disjoint: {metrics.get('calibration_eval_disjoint', False)}`)."
        "",
        "| Condition | Clean N2 pixel AUROC | Augmented N2 pixel AUROC | Delta | Clean image AUROC | Augmented image AUROC |",
        "|---|---|---|---|---|---|",
    ]
    for condition in metrics["conditions"]:
        clean = metrics["results"]["clean"]["conditions"][condition]["raw"]["levels"]["N2"]
        aug = metrics["results"]["augmented"]["conditions"][condition]["raw"]["levels"]["N2"]
        lines.append(
            f"| {condition} | {clean['pixel']['auroc']:.4f} | {aug['pixel']['auroc']:.4f} | "
            f"{aug['pixel']['auroc'] - clean['pixel']['auroc']:+.4f} | "
            f"{clean['image_diagnostic']['auroc']:.4f} | {aug['image_diagnostic']['auroc']:.4f} |"
        )
    lines += [
        "",
        f"Dataset size (`{dataset_id}`, `synthetic_dataset`): "
        + ", ".join(f"{key}={value}" for key, value in metrics.get("dataset_counts", {}).items())
        + f"; {metrics.get('dataset_files', '?')} PNG files; eval bases={len(metrics.get('eval_bases', []))}.",
        "",
        "N2 pixel AUROC by condition and feature treatment (raw vs feature_illum_norm):",
        "",
        "| Condition | clean raw | clean feature_illum_norm | augmented raw | augmented feature_illum_norm |",
        "|---|---|---|---|---|",
    ]
    for condition in metrics["conditions"]:
        values = []
        for regime in ("clean", "augmented"):
            for treatment in metrics["treatments"]:
                values.append(
                    metrics["results"][regime]["conditions"][condition][treatment]["levels"]["N2"]["pixel"]["auroc"]
                )
        lines.append(
            f"| {condition} | {values[0]:.4f} | {values[1]:.4f} | {values[2]:.4f} | {values[3]:.4f} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--method",
        choices=[*M1_METHODS, "m2"],
        required=True,
    )
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--registry", default=str(REPO_ROOT / "data" / "registry.yaml"))
    parser.add_argument("--out-root", default=str(REPO_ROOT / "outputs" / "runs"))
    parser.add_argument("--robust-root", default=None)
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    args = parser.parse_args(argv)
    if not args.data_root:
        parser.error("--data-root or DATA_ROOT is required")
    cfg = yaml.safe_load(Path(args.config).read_text())
    if args.method == "m2":
        return _run_m2(args, cfg)
    return _run_m1(args, cfg, args.method)


if __name__ == "__main__":
    raise SystemExit(main())
