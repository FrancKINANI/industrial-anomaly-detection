import numpy as np
import pytest
from PIL import Image

from det.hog_lbp import HogLbpDetector


def _noise_image(path, seed):
    rng = np.random.default_rng(seed)
    array = rng.integers(60, 200, (64, 64, 3), dtype=np.uint8)
    Image.fromarray(array).save(path)


@pytest.fixture
def normal_images(tmp_path):
    paths = []
    for index in range(6):
        path = tmp_path / f"normal_{index}.png"
        _noise_image(path, seed=index)
        paths.append(path)
    return paths


def test_fit_refuses_test_and_mask_paths(tmp_path):
    detector = HogLbpDetector()
    with pytest.raises(ValueError, match="refuses"):
        detector.fit([tmp_path / "test" / "good" / "000.png"])
    with pytest.raises(ValueError, match="refuses"):
        detector.fit([tmp_path / "ground_truth" / "broken_large" / "000_mask.png"])


def test_score_is_higher_for_anomaly(normal_images, tmp_path):
    detector = HogLbpDetector(nu=0.1)
    detector.fit(normal_images)

    anomaly_path = tmp_path / "anomaly.png"
    array = np.full((64, 64, 3), 100, dtype=np.uint8)
    array[20:44, 20:44] = 255
    Image.fromarray(array).save(anomaly_path)

    normal_score, anomaly_score = detector.score([normal_images[0], anomaly_path])
    assert anomaly_score.score > normal_score.score
    assert anomaly_score.map.shape == (64, 64)
    assert np.isfinite(anomaly_score.map).all()


def test_metadata_declares_fidelity(normal_images):
    detector = HogLbpDetector()
    meta = detector.metadata()
    assert meta["method"] == "hog_lbp_ocsvm"
    assert meta["dimensions"] == 2404
    assert meta["image_aggregation"] == "max"
