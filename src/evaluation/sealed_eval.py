"""Single sealed L2 evaluation of M1 on the official test split.

Writes one ``final`` run per method. Masks and test labels are read only here,
after the frozen thresholds have been verified. Run it once:

    DATA_ROOT=/path/to/data python -m evaluation.sealed_eval
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from data.manifest import sha256_file
from data.registry import get_dataset
from det.factory import build_detector
from shared.run import RunRecord, make_run_id

from .metrics import bootstrap_image_ci, dice_iou, image_metrics, pixel_scores

REPO_ROOT = Path(__file__).resolve().parents[2]
METHOD_ORDER = ["hog-lbp", "resnet-nn", "patchcore-lite"]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", default=str(REPO_ROOT / "configs" / "det" / "m1_freeze.json"))
    parser.add_argument("--registry", default=str(REPO_ROOT / "data" / "registry.yaml"))
    parser.add_argument("--out-root", default=str(REPO_ROOT / "outputs" / "runs"))
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    parser.add_argument("--methods", nargs="+", choices=METHOD_ORDER, default=METHOD_ORDER)
    args = parser.parse_args(argv)

    freeze_path = Path(args.freeze)
    freeze = json.loads(freeze_path.read_text())
    expected_digest = freeze_path.with_suffix(".sha256").read_text().split()[0]
    actual_digest = hashlib.sha256(freeze_path.read_bytes()).hexdigest()
    if actual_digest != expected_digest:
        raise ValueError("freeze file changed after hashing; refusing sealed evaluation")

    entry = get_dataset(args.registry, freeze["dataset_id"], args.data_root)
    root = Path(entry["root"])
    manifest_path = REPO_ROOT / entry["manifest"]
    split = json.loads(manifest_path.with_name(f"{freeze['dataset_id']}-split.json").read_text())
    manifest = json.loads(manifest_path.read_text())

    fit_paths = [root / "train" / "good" / name for name in split["fit"]]
    test = _test_items(manifest)
    _check_test_counts(test)
    print(f"L2: {len(test)} test images, masks opened after freeze {actual_digest[:12]}")

    masks = _load_masks(root, test)
    latencies: dict[str, list[float]] = {}

    for method in args.methods:
        spec = freeze["methods"][method]
        config = spec["config"]
        nu_value = config.get("nu")
        features_value = config.get("features")
        detector = build_detector(
            method,
            config,
            nu=float(nu_value) if nu_value is not None else 0.1,
            features=str(features_value) if features_value else "full",
        )

        t0 = time.perf_counter()
        detector.fit(fit_paths)
        fit_seconds = time.perf_counter() - t0
        detector.score([fit_paths[0]])  # warm-up, not measured

        results, elapsed = [], []
        for item in test:
            start = time.perf_counter()
            result = detector.score([root / item["path"]])[0]
            elapsed.append((time.perf_counter() - start) * 1000.0)
            results.append(result)
        latencies[method] = elapsed
        print(f"{method}: fit {fit_seconds:.1f}s, scored {len(results)} images")

        metrics = _evaluate(results, test, masks, spec)
        metrics["cost"] = {
            "fit_seconds": fit_seconds,
            "latency_ms_per_image": {
                "median": float(np.median(elapsed)),
                "p95": float(np.quantile(elapsed, 0.95, method="linear")),
            },
            "note": "one warm-up image excluded; same machine and protocol for all methods",
        }

        payload = {
            "method": method,
            "freeze_sha256": actual_digest,
            "run_class": "final",
            "dataset_id": freeze["dataset_id"],
        }
        run = RunRecord(
            args.out_root,
            module="M1",
            run_id=make_run_id("M1", payload),
            config={
                "method": method,
                "dataset": freeze["dataset_id"],
                "freeze_sha256": actual_digest,
                "tau_img": spec["tau_img"],
                "tau_pix": spec["tau_pix"],
                "detector_config": config,
            },
            run_class="final",
        )
        run.write_metadata(
            {
                "dataset_id": freeze["dataset_id"],
                "dataset_label": "real_dataset",
                "manifest_sha256": sha256_file(manifest_path),
                "freeze_sha256": actual_digest,
                "split_sha256": freeze["split_sha256"],
                "seed": split["seed"],
                "detector": detector.metadata(),
                "n_test": {"normal": 20, "defect": 63},
                "test_masks_read": True,
                "versions": _versions(),
                "hardware": {"cpu_count": os.cpu_count(), "platform": __import__("platform").platform()},
            }
        )
        run.write_metrics(metrics)
        run.write_per_item(_per_item_rows(results, test, masks, spec))
        _save_overlays(run.path / "figures", root, results, test, masks, spec["tau_pix"], method)
        run.write_summary(_summary(method, detector.metadata(), metrics))
        run.log(f"sealed L2 evaluation; freeze {actual_digest}")
        print(f"  run {run.run_id}: image AUROC {metrics['image']['auroc']:.4f}, "
              f"pixel AUROC {metrics['pixel']['auroc']:.4f}")

    return 0


def _test_items(manifest: dict) -> list[dict]:
    files = {entry["path"] for entry in manifest["files"]}
    items = []
    for path in sorted(files):
        if not path.startswith("test/") or not path.endswith(".png"):
            continue
        parts = path.split("/")
        defect_type = parts[1]
        name = parts[2]
        is_normal = defect_type == "good"
        mask_path = None if is_normal else f"ground_truth/{defect_type}/{Path(name).stem}_mask.png"
        if mask_path is not None and mask_path not in files:
            raise ValueError(f"missing mask {mask_path} for {path}")
        items.append(
            {
                "path": path,
                "label": 0 if is_normal else 1,
                "type": "normal" if is_normal else defect_type,
                "mask_path": mask_path,
            }
        )
    return items


def _check_test_counts(test: list[dict]) -> None:
    normal = sum(1 for item in test if item["label"] == 0)
    defect = len(test) - normal
    if (normal, defect) != (20, 63):
        raise ValueError(f"unexpected test counts: normal={normal}, defect={defect}")


def _load_masks(root: Path, test: list[dict]) -> dict[str, np.ndarray]:
    masks = {}
    for item in test:
        if item["mask_path"] is None:
            continue
        with Image.open(root / item["mask_path"]) as image:
            masks[item["path"]] = np.asarray(image.convert("L")) > 0
    return masks


def _evaluate(results, test: list[dict], masks: dict[str, np.ndarray], spec: dict) -> dict:
    scores = np.array([result.score for result in results])
    labels = np.array([item["label"] for item in test])
    types = [item["type"] for item in test]
    tau_img, tau_pix = float(spec["tau_img"]), float(spec["tau_pix"])

    image = image_metrics(scores, labels, types, tau_img)
    image["bootstrap"] = bootstrap_image_ci(scores, labels, tau_img)

    maps = [result.map for result in results]
    stacked_maps = np.stack(maps)
    stacked_masks = np.stack(
        [masks.get(item["path"], np.zeros_like(maps[0], dtype=bool)) for item in test]
    )
    pixel_auroc, pixel_ap = pixel_scores(stacked_maps, stacked_masks)

    pixel = {
        "auroc": pixel_auroc,
        "ap": pixel_ap,
        "dice_at_tau_pix": _dice_stats(results, test, masks, tau_pix),
        "dice_at_tau_q99": _dice_stats(results, test, masks, float(spec["tau_pix_q99"])),
        "dice_at_tau_q999": _dice_stats(results, test, masks, float(spec["tau_pix_q999"])),
        "false_positive_area_normal_test": _fp_area(maps, labels, tau_pix),
        "per_type": {},
        "note": "pixel AUROC/AP computed once on all pixels; no bootstrap CI (cost), see docs",
    }
    for defect_type in sorted({item["type"] for item in test if item["label"] == 1}):
        indices = [i for i, item in enumerate(test) if item["type"] == defect_type]
        type_auroc, type_ap = pixel_scores(stacked_maps[indices], stacked_masks[indices])
        pixel["per_type"][defect_type] = {
            "auroc": type_auroc,
            "ap": type_ap,
            "dice": _dice_stats(
                [results[i] for i in indices], [test[i] for i in indices],
                {test[i]["path"]: masks[test[i]["path"]] for i in indices}, tau_pix,
            ),
        }

    return {
        "method": spec["config"].get("method", "unknown"),
        "dataset_label": "real_dataset",
        "n_test": {"normal": int((labels == 0).sum()), "defect": int((labels == 1).sum())},
        "thresholds": {
            "tau_img": tau_img,
            "tau_pix": tau_pix,
            "tau_pix_q99": float(spec["tau_pix_q99"]),
            "tau_pix_q999": float(spec["tau_pix_q999"]),
        },
        "image": image,
        "pixel": pixel,
    }


def _dice_stats(results, test, masks, tau: float) -> dict:
    dice, iou = [], []
    for result, item in zip(results, test):
        if item["label"] == 0:
            continue
        ground_truth = masks[item["path"]]
        value = dice_iou(result.map >= tau, ground_truth)
        if value is None:
            continue
        dice.append(value[0])
        iou.append(value[1])
    if not dice:
        return {"n": 0, "mean": None, "median": None, "iou_mean": None, "iou_median": None}
    return {
        "n": len(dice),
        "mean": float(np.mean(dice)),
        "median": float(np.median(dice)),
        "iou_mean": float(np.mean(iou)),
        "iou_median": float(np.median(iou)),
    }


def _fp_area(maps, labels, tau: float) -> dict:
    fractions = [float((score_map >= tau).mean()) for score_map, label in zip(maps, labels) if label == 0]
    return {
        "n": len(fractions),
        "median": float(np.median(fractions)),
        "iqr": [float(np.quantile(fractions, 0.25)), float(np.quantile(fractions, 0.75))],
        "max": float(np.max(fractions)),
    }


def _per_item_rows(results, test, masks, spec: dict) -> list[dict]:
    tau_img, tau_pix = float(spec["tau_img"]), float(spec["tau_pix"])
    rows = []
    for result, item in zip(results, test):
        row = {
            "path": item["path"],
            "label": item["label"],
            "type": item["type"],
            "score": f"{result.score:.6f}",
            "predicted": int(result.score >= tau_img),
        }
        if item["label"] == 0:
            row["false_positive_area"] = f"{float((result.map >= tau_pix).mean()):.6f}"
        else:
            value = dice_iou(result.map >= tau_pix, masks[item["path"]])
            row["dice"] = "" if value is None else f"{value[0]:.6f}"
            row["iou"] = "" if value is None else f"{value[1]:.6f}"
        rows.append(row)
    return rows


def _save_overlays(figures: Path, root: Path, results, test, masks, tau_pix: float, method: str) -> None:
    figures.mkdir(parents=True, exist_ok=True)
    normals = [i for i, item in enumerate(test) if item["label"] == 0]
    defects = [i for i, item in enumerate(test) if item["label"] == 1]

    false_positive = max(normals, key=lambda i: float((results[i].map >= tau_pix).mean()))
    missed = min(defects, key=lambda i: results[i].score)
    scored = [i for i in defects if (results[i].map >= tau_pix).any()]
    best = max(scored, key=lambda i: results[i].score) if scored else missed
    for label, index in [("best_localisation", best), ("false_positive", false_positive), ("weak_or_missed", missed)]:
        _overlay_image(
            figures / f"{method}_{label}.png",
            root,
            test[index],
            results[index].map,
            masks.get(test[index]["path"]),
        )


def _overlay_image(path: Path, root: Path, item: dict, score_map: np.ndarray, mask: np.ndarray | None) -> None:
    import cv2

    with Image.open(root / item["path"]) as image:
        base = np.asarray(image.convert("RGB").resize((score_map.shape[1], score_map.shape[0])), dtype=np.uint8)
    normalised = np.clip(score_map / max(float(score_map.max()), 1e-9), 0.0, 1.0)
    heat = cv2.applyColorMap((normalised * 255).astype(np.uint8), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    blended = (0.55 * base + 0.45 * heat).astype(np.uint8)
    panels = [base, blended]
    if mask is not None:
        panels.append(np.repeat((mask.astype(np.uint8) * 255)[:, :, None], 3, axis=2))
    Image.fromarray(np.hstack(panels)).save(path)


def _summary(method: str, meta: dict, metrics: dict) -> str:
    image, pixel = metrics["image"], metrics["pixel"]
    per_type = image["recall_per_type"]
    lines = [
        f"# M1 {meta['name']} — final sealed evaluation",
        "",
        f"- Method: {meta['name']}",
        "- Dataset: MVTec AD `bottle` (`real_dataset`), official test split, seeded 20260110.",
        f"- Image AUROC {image['auroc']:.3f} "
        f"(95% CI {image['bootstrap']['auroc95'][0]:.3f}–{image['bootstrap']['auroc95'][1]:.3f}), "
        f"AP {image['ap']:.3f}.",
        f"- At tau_img={image['tau']:.4f}: recall {image['recall']:.3f}, precision {image['precision']:.3f}, "
        f"F1 {image['f1']:.3f}, false alarms {image['confusion']['fp']}/20.",
        f"- Pixel AUROC {pixel['auroc']:.3f}, AP {pixel['ap']:.3f}, "
        f"Dice {pixel['dice_at_tau_pix']['mean']:.3f} at tau_pix.",
        f"- Normal-test false-positive area: median {100 * pixel['false_positive_area_normal_test']['median']:.2f}% "
        f"of the image.",
        "",
        "Recall per defect type (tau_img): "
        + ", ".join(f"{name} {value['detected']}/{value['total']}" for name, value in per_type.items()),
        "",
        "Limit: one category, 83 test images (63 defects); intervals are wide. Pixel metrics are dominated by "
        "the background and do not prove boundary accuracy. Score maps are interpolations, not segmentations.",
    ]
    return "\n".join(lines) + "\n"


def _versions() -> dict:
    from importlib.metadata import version

    names = ["numpy", "scikit-learn", "scikit-image", "opencv-python-headless", "pillow", "torch", "torchvision"]
    return {name: version(name) for name in names}


if __name__ == "__main__":
    raise SystemExit(main())
