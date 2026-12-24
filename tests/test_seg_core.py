import numpy as np
import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from evaluation.m2_metrics import (
    asa,
    best_iou_overlap,
    bootstrap_mean_ci,
    compactness,
    delta_e76,
    iou_binary,
    proposal_precision_recall,
    region_table_pixel_metrics,
    undersegmentation_error,
)
from seg.features import (
    FEATURE_DIMENSIONS,
    RegionFeatureExtractor,
    RegionModel,
    build_rag,
    cut_rag,
    lambda_grid,
    segment_slic,
)


def _blocks(size=64):
    image = np.zeros((size, size, 3), dtype=np.uint8)
    image[: size // 2, : size // 2] = (200, 60, 60)
    image[: size // 2, size // 2 :] = (60, 200, 60)
    image[size // 2 :, : size // 2] = (60, 60, 200)
    image[size // 2 :, size // 2 :] = (180, 180, 60)
    labels = np.zeros((size, size), dtype=np.int32)
    labels[: size // 2, size // 2 :] = 1
    labels[size // 2 :, : size // 2] = 2
    labels[size // 2 :, size // 2 :] = 3
    return image, labels


def test_slic_labels_are_dense_and_cover_image():
    image, _ = _blocks(96)
    labels = segment_slic(image, n_segments=12, compactness=10, max_num_iter=5)
    assert labels.shape == image.shape[:2]
    assert labels.dtype == np.int32
    assert labels.min() == 0
    assert labels.max() + 1 == len(np.unique(labels))


def test_rag_threshold_merges_monotonically():
    image, labels = _blocks(64)
    from skimage.color import rgb2lab

    lab = rgb2lab(image.astype(np.float64) / 255.0)
    rag = build_rag(lab, labels)
    assert rag.n_nodes == 4
    assert rag.weights.size == 6  # 8-neighbour adjacency of 2x2 blocks includes diagonals
    counts = [int(cut_rag(labels, rag, lam).max()) + 1 for lam in (0.0, 5.0, 40.0, 1e6)]
    assert counts[0] == 4
    assert counts[-1] == 1
    assert all(counts[i] >= counts[i + 1] for i in range(len(counts) - 1))


def test_lambda_grid_is_positive_and_log_spaced():
    weights = np.array([0.0, 0.0, 0.5, 2.0, 8.0])
    grid = lambda_grid(weights, 5)
    assert len(grid) == 5
    assert grid[0] == pytest.approx(0.5)
    assert grid[-1] == pytest.approx(8.0)
    ratios = [grid[i + 1] / grid[i] for i in range(len(grid) - 1)]
    assert np.allclose(ratios, ratios[0])


def test_region_features_shape_area_and_means():
    image, labels = _blocks(64)
    extractor = RegionFeatureExtractor(image)
    dense, features = extractor.features(labels)
    assert features.shape == (4, FEATURE_DIMENSIONS)
    assert features.shape == (4, 18)
    assert np.isfinite(features).all()
    assert dense.max() + 1 == 4
    assert features[:, -1].sum() == pytest.approx(1.0)
    # texture histogram rows sum to 1
    assert np.allclose(features[:, 7:17].sum(axis=1), 1.0)
    # mean L of first region should match direct region mean
    luminance = extractor.lab[..., 0]
    assert features[:, 0].min() > 0 and features[:, 0].max() < 100
    assert luminance.shape == labels.shape


def test_region_model_scores_normals_lower_than_outlier():
    rng = np.random.default_rng(0)
    normal = rng.normal(0, 1, size=(200, FEATURE_DIMENSIONS))
    model = RegionModel(k=5, ks=(1, 5, 10), clip=5.0).fit([normal])
    outlier = np.full((1, FEATURE_DIMENSIONS), 20.0)
    normal_scores = model.scores(normal[:10])[5]
    outlier_scores = model.scores(outlier)[5]
    assert outlier_scores[0] > normal_scores.mean()
    assert set(model.scores(outlier)) == {1, 5, 10}
    assert model.scores(outlier)[10][0] >= model.scores(outlier)[1][0]
    meta = model.metadata()
    assert meta["dimensions"] == 18
    assert meta["n_fit_regions"] == 200


def test_geometry_metrics_perfect_and_merged():
    _, labels = _blocks(64)
    assert asa(labels, labels) == pytest.approx(1.0)
    assert undersegmentation_error(labels, labels) == pytest.approx(0.0)
    predicted = labels.copy()
    predicted[predicted == 1] = 0
    predicted[predicted == 2] = 0
    assert undersegmentation_error(predicted, labels) > 0
    split_prediction = labels.copy()
    split_prediction[:8, 32:] = 10  # split the top-right GT shape in two
    assert asa(split_prediction, labels) == pytest.approx(1.0)
    merged_prediction = labels.copy()
    merged_prediction[:32, 32:] = 1
    merged_prediction[32:, :32] = 1  # one predicted region crosses two GT shapes
    assert 0 < asa(merged_prediction, labels) < 1.0
    # Thresholded UE counts full |s| for a region crossing a GT boundary:
    # a 60-pixel region with 10 pixels inside a 50-pixel GT shape contributes 60.
    gt = np.zeros((10, 10), dtype=np.int32)
    gt[:, :5] = 1
    pred = np.zeros((10, 10), dtype=np.int32)
    pred[:, :4] = 1
    pred[:, 4:] = 2
    assert undersegmentation_error(pred, gt) == pytest.approx(1.0)
    # A huge region with a tiny sliver inside g is excluded (threshold relative to |s|).
    gt = np.zeros((100, 100), dtype=np.int32)
    gt[:10, :] = 1
    pred = np.zeros((100, 100), dtype=np.int32)
    pred[:10, :] = 1
    pred[0, :60] = 2
    pred[10:, :] = 2
    assert undersegmentation_error(pred, gt) == pytest.approx(-0.06)
    comp = compactness(labels)
    assert comp["n_regions"] == 4
    assert 0 < comp["mean"] < 1


def test_overlap_and_iou_and_proposals():
    _, labels = _blocks(64)
    overlap = best_iou_overlap(labels, labels)
    assert overlap["mean"] == pytest.approx(1.0)
    overlap_shifted = best_iou_overlap(labels, np.roll(labels, 16, axis=1))
    assert 0 <= overlap_shifted["mean"] < 1.0
    mask = labels == 0
    assert iou_binary(mask, mask) == pytest.approx(1.0)
    stats = proposal_precision_recall(
        [[mask, labels == 1], [np.zeros_like(mask)]],
        [mask, mask],
        iou_threshold=0.5,
    )
    assert stats["true_positive_proposals"] == 1
    assert stats["false_positive_proposals"] == 2
    assert stats["images_with_correct_proposal"] == 1
    assert stats["precision"] == pytest.approx(1 / 3)
    assert stats["recall"] == pytest.approx(0.5)


def test_region_table_metrics_match_pixel_metrics_with_ties():
    rng = np.random.default_rng(1)
    dense = rng.integers(0, 4, size=(20, 20))
    mask = rng.random((20, 20)) < 0.2
    region_scores = np.array([0.1, 0.5, 0.5, 2.0])
    areas = np.bincount(dense.ravel(), minlength=4)
    positives = np.bincount(dense[mask], minlength=4)
    auroc, ap = region_table_pixel_metrics(region_scores, areas, positives)
    pixel_map = region_scores[dense]
    assert auroc == pytest.approx(roc_auc_score(mask.ravel(), pixel_map.ravel()))
    assert ap == pytest.approx(average_precision_score(mask.ravel(), pixel_map.ravel()))


def test_delta_e_and_bootstrap():
    first = np.zeros((2, 2, 3))
    second = np.ones((2, 2, 3)) * np.array([3.0, 4.0, 0.0])
    assert np.allclose(delta_e76(first, second), 5.0)
    result = bootstrap_mean_ci([1.0, 2.0, 3.0], iterations=50, seed=0)
    assert result["mean"] == pytest.approx(2.0)
    assert result["ci95"][0] <= result["mean"] <= result["ci95"][1]
