"""Evaluation metrics for M1: image and pixel level, with uncertainty."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

BOOTSTRAP_SEED = 20260120


def wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return (float("nan"), float("nan"))
    p = successes / total
    denominator = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    margin = z * np.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return (float(max(0.0, centre - margin)), float(min(1.0, centre + margin)))


def image_metrics(
    scores: np.ndarray,
    labels: np.ndarray,
    defect_types: list[str],
    tau: float,
) -> dict:
    scores = np.asarray(scores, dtype=np.float64)
    labels = np.asarray(labels, dtype=int)
    predictions = scores >= tau

    tp = int(((predictions == 1) & (labels == 1)).sum())
    fp = int(((predictions == 1) & (labels == 0)).sum())
    tn = int(((predictions == 0) & (labels == 0)).sum())
    fn = int(((predictions == 0) & (labels == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    per_type = {}
    types = np.asarray(defect_types)
    for defect_type in sorted({t for t in defect_types if t != "normal"}):
        mask = types == defect_type
        detected = int(predictions[mask].sum())
        total = int(mask.sum())
        per_type[defect_type] = {
            "detected": detected,
            "total": total,
            "recall": detected / total if total else float("nan"),
            "wilson95": wilson_ci(detected, total),
        }

    return {
        "auroc": float(roc_auc_score(labels, scores)),
        "ap": float(average_precision_score(labels, scores)),
        "tau": float(tau),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "false_alarm_rate": float(fp / (fp + tn)) if (fp + tn) else float("nan"),
        "recall_per_type": per_type,
        "n_normal": int((labels == 0).sum()),
        "n_defect": int((labels == 1).sum()),
    }


def bootstrap_image_ci(
    scores: np.ndarray,
    labels: np.ndarray,
    tau: float,
    iterations: int = 1000,
    seed: int = BOOTSTRAP_SEED,
) -> dict:
    """Stratified bootstrap: resample normals and defects separately."""
    scores = np.asarray(scores, dtype=np.float64)
    labels = np.asarray(labels, dtype=int)
    normal_scores, defect_scores = scores[labels == 0], scores[labels == 1]
    rng = np.random.default_rng(seed)

    auroc, ap, f1, recall = [], [], [], []
    for _ in range(iterations):
        sample_normal = rng.choice(normal_scores, size=len(normal_scores), replace=True)
        sample_defect = rng.choice(defect_scores, size=len(defect_scores), replace=True)
        sample_scores = np.concatenate([sample_normal, sample_defect])
        sample_labels = np.concatenate([np.zeros(len(sample_normal)), np.ones(len(sample_defect))])
        auroc.append(roc_auc_score(sample_labels, sample_scores))
        ap.append(average_precision_score(sample_labels, sample_scores))

        predicted = sample_scores >= tau
        tp = int((predicted & (sample_labels == 1)).sum())
        fp = int((predicted & (sample_labels == 0)).sum())
        fn = int((~predicted & (sample_labels == 1)).sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        recall.append(rec)
        f1.append(2 * precision * rec / (precision + rec) if precision + rec else 0.0)

    def interval(values: list[float]) -> list[float]:
        return [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))]

    return {
        "iterations": iterations,
        "seed": seed,
        "auroc95": interval(auroc),
        "ap95": interval(ap),
        "f1_95": interval(f1),
        "recall95": interval(recall),
    }


def dice_iou(prediction: np.ndarray, ground_truth: np.ndarray) -> tuple[float, float] | None:
    pred = prediction.astype(bool)
    truth = ground_truth.astype(bool)
    union = pred | truth
    if not union.any():
        return None
    intersection = float((pred & truth).sum())
    return (2 * intersection / (pred.sum() + truth.sum()), intersection / union.sum())


def pixel_scores(scores: np.ndarray, labels: np.ndarray) -> tuple[float, float]:
    flat_scores = np.asarray(scores, dtype=np.float32).ravel()
    flat_labels = np.asarray(labels, dtype=np.uint8).ravel()
    return (
        float(roc_auc_score(flat_labels, flat_scores)),
        float(average_precision_score(flat_labels, flat_scores)),
    )
