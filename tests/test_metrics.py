import numpy as np
import pytest

from evaluation.metrics import (
    bootstrap_image_ci,
    dice_iou,
    image_metrics,
    pixel_scores,
    wilson_ci,
)


def test_image_metrics_perfect_separation():
    scores = np.array([0.1, 0.2, 0.9, 1.0])
    labels = np.array([0, 0, 1, 1])
    metrics = image_metrics(scores, labels, ["normal", "normal", "broken_large", "broken_small"], tau=0.5)
    assert metrics["auroc"] == 1.0
    assert metrics["ap"] == 1.0
    assert metrics["confusion"] == {"tp": 2, "fp": 0, "tn": 2, "fn": 0}
    assert metrics["false_alarm_rate"] == 0.0


def test_threshold_ties_are_positive():
    scores = np.array([0.5, 0.5])
    labels = np.array([0, 1])
    metrics = image_metrics(scores, labels, ["normal", "broken_large"], tau=0.5)
    assert metrics["confusion"]["tp"] == 1 and metrics["confusion"]["fp"] == 1


def test_wilson_interval_bounds():
    low, high = wilson_ci(10, 20)
    assert 0.29 < low < 0.5 < high < 0.71


def test_dice_iou_values():
    pred = np.array([[1, 1], [0, 0]], dtype=bool)
    truth = np.array([[1, 0], [1, 0]], dtype=bool)
    dice, iou = dice_iou(pred, truth)
    assert dice == pytest.approx(0.5)
    assert iou == pytest.approx(1 / 3)


def test_dice_empty_union_is_undefined():
    empty = np.zeros((4, 4), dtype=bool)
    assert dice_iou(empty, empty) is None


def test_pixel_scores_perfect():
    scores = np.array([[0.1, 0.9], [0.2, 0.8]], dtype=np.float32)
    labels = np.array([[0, 1], [0, 1]], dtype=np.uint8)
    auroc, ap = pixel_scores(scores, labels)
    assert auroc == 1.0 and ap == 1.0


def test_bootstrap_interval_contains_point_estimate():
    rng = np.random.default_rng(0)
    scores = np.concatenate([rng.normal(0, 1, 20), rng.normal(2, 1, 63)])
    labels = np.concatenate([np.zeros(20), np.ones(63)])
    point = image_metrics(scores, labels, ["normal"] * 20 + ["broken_small"] * 63, tau=1.0)
    interval = bootstrap_image_ci(scores, labels, tau=1.0, iterations=50)
    assert interval["auroc95"][0] <= point["auroc"] <= interval["auroc95"][1]


@pytest.mark.filterwarnings("ignore:Only one class is present:sklearn.exceptions.UndefinedMetricWarning")
def test_evaluate_pipeline_structure():
    from types import SimpleNamespace

    from evaluation.sealed_eval import _evaluate

    rng = np.random.default_rng(0)
    maps = [rng.random((8, 8)).astype(np.float32) for _ in range(5)]
    results = [SimpleNamespace(score=float(m.max()), map=m) for m in maps]
    test = [
        {"path": "test/good/a.png", "label": 0, "type": "normal", "mask_path": None},
        {"path": "test/good/b.png", "label": 0, "type": "normal", "mask_path": None},
        {"path": "test/broken_large/c.png", "label": 1, "type": "broken_large", "mask_path": "m1"},
        {"path": "test/broken_large/d.png", "label": 1, "type": "broken_large", "mask_path": "m2"},
        {"path": "test/contamination/e.png", "label": 1, "type": "contamination", "mask_path": "m3"},
    ]
    masks = {
        "test/broken_large/c.png": np.ones((8, 8), dtype=bool),
        "test/broken_large/d.png": np.zeros((8, 8), dtype=bool),
        "test/contamination/e.png": np.ones((8, 8), dtype=bool),
    }
    spec = {"tau_img": 0.5, "tau_pix": 0.5, "tau_pix_q99": 0.6, "tau_pix_q999": 0.7,
            "config": {"method": "fake"}}
    metrics = _evaluate(results, test, masks, spec)
    assert metrics["n_test"] == {"normal": 2, "defect": 3}
    assert metrics["pixel"]["dice_at_tau_pix"]["n"] == 3
    assert "broken_large" in metrics["pixel"]["per_type"]
    assert metrics["image"]["bootstrap"]["iterations"] == 1000
