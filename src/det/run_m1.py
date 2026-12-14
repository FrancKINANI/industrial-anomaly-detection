"""Run one M1 detector on fit + normal validation only.

The test split is never touched: paths are built from the frozen split file and
only ``train/good`` names can reach the detector.

Usage:
    DATA_ROOT=/path/to/data python -m det.run_m1 --method resnet-nn --run-class exploratory
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import yaml

from data.manifest import sha256_file
from data.registry import get_dataset
from shared.run import RunRecord, make_run_id

from .factory import build_detector
from .hog_lbp import HogLbpDetector

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIGS = {
    "hog-lbp": REPO_ROOT / "configs" / "det" / "m1_hog_lbp.yaml",
    "resnet-nn": REPO_ROOT / "configs" / "det" / "m1_deep.yaml",
    "patchcore-lite": REPO_ROOT / "configs" / "det" / "m1_deep.yaml",
}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=sorted(CONFIGS), default="hog-lbp")
    parser.add_argument("--config", default=None, help="defaults to the method's config")
    parser.add_argument("--nu", type=float, default=0.1)
    parser.add_argument("--features", choices=["full", "hog", "lbp"], default="full")
    parser.add_argument("--run-class", choices=["exploratory", "validation"], default="exploratory")
    parser.add_argument("--registry", default=str(REPO_ROOT / "data" / "registry.yaml"))
    parser.add_argument("--out-root", default=str(REPO_ROOT / "outputs" / "runs"))
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    args = parser.parse_args(argv)

    config_path = Path(args.config) if args.config else CONFIGS[args.method]
    config = yaml.safe_load(config_path.read_text())
    entry = get_dataset(args.registry, config["dataset"], args.data_root)
    root = Path(entry["root"])

    manifest_path = REPO_ROOT / entry["manifest"]
    split_path = manifest_path.with_name(f"{config['dataset']}-split.json")
    split = json.loads(split_path.read_text())
    if split["seed"] != entry["seed"] or len(split["normal_val"]) != 42:
        raise ValueError("split file does not match the declared seed / expected validation size")

    fit_paths = [root / "train" / "good" / name for name in split["fit"]]
    val_paths = [root / "train" / "good" / name for name in split["normal_val"]]

    detector = build_detector(args.method, config, args.nu, args.features)
    payload = {
        "config": config,
        "method": args.method,
        "run_class": args.run_class,
        "nu": args.nu if args.method == "hog-lbp" else None,
        "features": args.features if args.method == "hog-lbp" else None,
    }
    run = RunRecord(
        args.out_root,
        module="M1",
        run_id=make_run_id("M1", payload),
        config={**config, "method": args.method, "nu": payload["nu"], "features": payload["features"]},
        run_class=args.run_class,
    )

    t0 = time.perf_counter()
    detector.fit(fit_paths)
    fit_seconds = time.perf_counter() - t0
    run.log(f"fit: {len(fit_paths)} images in {fit_seconds:.2f}s")

    rows = []
    for path in val_paths:
        start = time.perf_counter()
        result = detector.score([path])[0]
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        assert result.map is not None
        rows.append(
            {
                "path": f"train/good/{path.name}",
                "score": f"{result.score:.6f}",
                "q99": f"{float(np.quantile(result.map, 0.99)):.6f}",
                "q995": f"{float(np.quantile(result.map, 0.995)):.6f}",
                "q999": f"{float(np.quantile(result.map, 0.999)):.6f}",
                "latency_ms": f"{elapsed_ms:.2f}",
            }
        )
    run.log(f"scored: {len(rows)} normal validation images")

    scores = np.array([float(row["score"]) for row in rows])
    q99 = np.array([float(row["q99"]) for row in rows])
    q995 = np.array([float(row["q995"]) for row in rows])
    q999 = np.array([float(row["q999"]) for row in rows])
    latencies = np.array([float(row["latency_ms"]) for row in rows])

    metrics = {
        "evaluation_split": "normal_validation",
        "n_images": len(rows),
        "image_score": {
            "mean": float(scores.mean()),
            "std": float(scores.std(ddof=1)),
            "min": float(scores.min()),
            "median": float(np.median(scores)),
            "max": float(scores.max()),
            "q95_candidate": float(np.quantile(scores, 0.95, method="linear")),
        },
        "pixel_threshold_candidates": {
            "median_q995": float(np.median(q995)),
            "median_q99": float(np.median(q99)),
            "median_q999": float(np.median(q999)),
        },
        "latency_ms_per_image": {
            "median": float(np.median(latencies)),
            "p95": float(np.quantile(latencies, 0.95, method="linear")),
        },
        "fit_seconds": fit_seconds,
        "peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "note": "normal validation only; no test image or mask was read; no AUROC/AP here",
    }

    run.write_metadata(
        {
            "dataset_id": config["dataset"],
            "manifest_sha256": sha256_file(manifest_path),
            "split_sha256": {"fit": split["fit_sha256"], "normal_val": split["normal_val_sha256"]},
            "seed": split["seed"],
            "detector": detector.metadata(),
            "fit_images": len(fit_paths),
            "validation_images": len(val_paths),
            "versions": _versions(),
            "test_split_opened": False,
        }
    )
    run.write_metrics(metrics)
    run.write_per_item(rows)
    run.write_summary(_summary(detector.metadata(), metrics, args.run_class))
    print(json.dumps({"run_id": run.run_id, "path": str(run.path), "metrics": metrics}, indent=2))
    return 0


def _versions() -> dict:
    from importlib.metadata import version

    names = ["numpy", "scikit-learn", "scikit-image", "opencv-python-headless", "pillow", "torch", "torchvision"]
    return {name: version(name) for name in names}


def _summary(meta: dict, metrics: dict, run_class: str) -> str:
    return f"""# M1 {meta['name']} — {run_class}

- Method: {meta['name']}
- Data: fit 167 normal images, scored on 42 normal validation images only; test closed.
- Image score (mean ± std): {metrics['image_score']['mean']:.4f} ± {metrics['image_score']['std']:.4f}
- Q95 candidate threshold: {metrics['image_score']['q95_candidate']:.4f}
- Pixel threshold candidate (median Q0.995): {metrics['pixel_threshold_candidates']['median_q995']:.4f}
- Latency: {metrics['latency_ms_per_image']['median']:.1f} ms/image (median), fit {metrics['fit_seconds']:.1f} s

Limit: normal-validation run only. No image/pixel test metric, no AUROC/AP.
Score maps are interpolations from the patch grid; they are not pixel-accurate segmentations.
"""


if __name__ == "__main__":
    raise SystemExit(main())
