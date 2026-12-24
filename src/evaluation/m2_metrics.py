"""Metrics for M2: segmentation quality, proposals, and region-table pixel metrics."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def iou_binary(first: np.ndarray, second: np.ndarray) -> float:
    first = first.astype(bool)
    second = second.astype(bool)
    union = int((first | second).sum())
    if union == 0:
        return 0.0
    return float((first & second).sum()) / union


def delta_e76(lab_first: np.ndarray, lab_second: np.ndarray) -> np.ndarray:
    return np.linalg.norm(lab_first - lab_second, axis=-1)


def _counts(pairs: tuple[np.ndarray, ...], n: int) -> np.ndarray:
    return np.bincount(np.asarray(pairs, dtype=np.int64), minlength=n).astype(np.float64)


def asa(predicted: np.ndarray, ground_truth: np.ndarray) -> float:
    """Achievable segmentation accuracy over all pixels.

    Each predicted region is assigned its majority ground-truth label; the
    score is the fraction of pixels correctly covered by that assignment.
    Background (label 0) is treated as one ground-truth label.
    """
    _, inverse = np.unique(predicted, return_inverse=True)
    dense = inverse.reshape(predicted.shape)
    n = int(dense.max()) + 1
    correct = 0
    for region in range(n):
        mask = dense == region
        _, counts = np.unique(ground_truth[mask], return_counts=True)
        correct += int(counts.max())
    return float(correct / ground_truth.size)


def undersegmentation_error(
    predicted: np.ndarray, ground_truth: np.ndarray, threshold: float = 0.05
) -> float:
    """Thresholded under-segmentation error over foreground GT regions.

    For each GT region g, add the full area |s| of every predicted region s
    with |s intersect g| > threshold * |s|; subtract GT foreground area and
    normalise. The threshold is relative to the predicted region area so a
    large region barely touching g (a sliver of overlap) is not counted.
    """
    gt_regions = [label for label in np.unique(ground_truth) if label != 0]
    if not gt_regions:
        return float("nan")
    pred_unique, pred_dense = np.unique(predicted, return_inverse=True)
    pred_dense = pred_dense.reshape(predicted.shape)
    pred_areas = np.bincount(pred_dense.ravel(), minlength=len(pred_unique))
    total_gt = 0
    total_pred = 0.0
    for gt_label in gt_regions:
        mask = ground_truth == gt_label
        area_g = int(mask.sum())
        total_gt += area_g
        overlaps = np.bincount(pred_dense[mask], minlength=len(pred_unique))
        qualifying = overlaps > threshold * pred_areas
        total_pred += float(pred_areas[qualifying].sum())
    return float((total_pred - total_gt) / total_gt)


def compactness(labels: np.ndarray) -> dict:
    """Unweighted mean of 4*pi*A/P^2 over predicted regions."""
    _, inverse = np.unique(labels, return_inverse=True)
    dense = inverse.reshape(labels.shape).astype(np.int64)
    n = int(dense.max()) + 1
    area = np.bincount(dense.ravel(), minlength=n).astype(np.float64)
    perimeter = np.zeros(n, dtype=np.float64)

    horizontal = dense[:, 1:] != dense[:, :-1]
    if horizontal.any():
        left = dense[:, :-1][horizontal]
        right = dense[:, 1:][horizontal]
        perimeter += np.bincount(left, minlength=n)
        perimeter += np.bincount(right, minlength=n)
    vertical = dense[1:, :] != dense[:-1, :]
    if vertical.any():
        up = dense[:-1, :][vertical]
        down = dense[1:, :][vertical]
        perimeter += np.bincount(up, minlength=n)
        perimeter += np.bincount(down, minlength=n)
    border = np.concatenate([dense[0, :], dense[-1, :], dense[:, 0], dense[:, -1]])
    perimeter += np.bincount(border, minlength=n)
    values = 4.0 * np.pi * area / np.maximum(perimeter, 1e-12) ** 2
    return {
        "mean": float(values.mean()),
        "median": float(np.median(values)),
        "n_regions": int(n),
    }


def best_iou_overlap(labels_a: np.ndarray, labels_b: np.ndarray) -> dict:
    """For each region of A, best IoU against any region of B."""
    _, dense_a = np.unique(labels_a, return_inverse=True)
    _, dense_b = np.unique(labels_b, return_inverse=True)
    dense_a = dense_a.ravel().astype(np.int64)
    dense_b = dense_b.ravel().astype(np.int64)
    n_a = int(dense_a.max()) + 1
    n_b = int(dense_b.max()) + 1
    area_a = np.bincount(dense_a, minlength=n_a).astype(np.float64)
    area_b = np.bincount(dense_b, minlength=n_b).astype(np.float64)
    joint = np.bincount(dense_a * n_b + dense_b, minlength=n_a * n_b).reshape(n_a, n_b)
    union = area_a[:, None] + area_b[None, :] - joint
    iou = np.where(union > 0, joint / np.maximum(union, 1e-12), 0.0)
    best = iou.max(axis=1)
    weights = area_a / area_a.sum()
    return {
        "mean": float(best.mean()),
        "area_weighted_mean": float((best * weights).sum()),
        "median": float(np.median(best)),
        "n_regions": int(n_a),
    }


def proposal_precision_recall(
    proposals_per_image: list[list[np.ndarray]],
    ground_truths: list[np.ndarray],
    iou_threshold: float = 0.5,
) -> dict:
    """Proposal quality over images with one exact GT mask each."""
    true_positive = 0
    false_positive = 0
    images_detected = 0
    total_proposals = 0
    for proposals, truth in zip(proposals_per_image, ground_truths):
        truth = truth.astype(bool)
        image_detected = False
        for proposal in proposals:
            total_proposals += 1
            if iou_binary(proposal, truth) >= iou_threshold:
                true_positive += 1
                image_detected = True
            else:
                false_positive += 1
        images_detected += int(image_detected)
    n_images = len(ground_truths)
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = images_detected / n_images if n_images else float("nan")
    return {
        "n_images": n_images,
        "total_proposals": total_proposals,
        "true_positive_proposals": true_positive,
        "false_positive_proposals": false_positive,
        "images_with_correct_proposal": images_detected,
        "precision": float(precision),
        "recall": float(recall),
        "iou_threshold": iou_threshold,
    }


def region_table_pixel_metrics(
    region_scores: np.ndarray,
    region_areas: np.ndarray,
    region_positive_pixels: np.ndarray,
) -> tuple[float, float]:
    """Exact pixel AUROC/AP from per-region score/area/positive counts.

    Each region score covers ``region_areas`` pixels, of which
    ``region_positive_pixels`` belong to the exact defect mask. The weighted
    representation is exact, including ties, and avoids storing full pixel maps.
    """
    scores = np.asarray(region_scores, dtype=np.float64)
    areas = np.asarray(region_areas, dtype=np.float64)
    positives = np.asarray(region_positive_pixels, dtype=np.float64)
    negatives = areas - positives
    values = np.concatenate([scores, scores])
    labels = np.concatenate([np.ones_like(scores), np.zeros_like(scores)])
    weights = np.concatenate([positives, negatives])
    keep = weights > 0
    if not (labels[keep] == 1).any() or not (labels[keep] == 0).any():
        return float("nan"), float("nan")
    auroc = roc_auc_score(labels[keep], values[keep], sample_weight=weights[keep])
    ap = average_precision_score(labels[keep], values[keep], sample_weight=weights[keep])
    return float(auroc), float(ap)


def bootstrap_mean_ci(
    values: list[float] | np.ndarray,
    iterations: int = 1000,
    seed: int = 20260121,
) -> dict:
    values = np.asarray(values, dtype=np.float64)
    values = values[np.isfinite(values)]
    if values.size == 0:
        return {"n": 0, "mean": None, "ci95": [None, None]}
    rng = np.random.default_rng(seed)
    means = [float(rng.choice(values, size=values.size, replace=True).mean()) for _ in range(iterations)]
    return {
        "n": int(values.size),
        "mean": float(values.mean()),
        "median": float(np.median(values)),
        "ci95": [float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))],
        "iterations": iterations,
        "seed": seed,
    }
