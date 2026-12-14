import numpy as np
import pytest

from det.features import (
    HOG_DIM,
    LBP_DIM,
    extract_features,
    hog_descriptor,
    lbp_descriptor,
    load_gray,
    map_from_grid,
    patch_grid,
    patch_positions,
)


def test_grid_is_7x7():
    assert len(patch_positions(256, 64, 32)) == 49
    assert patch_grid((256, 256)) == (7, 7)


def test_descriptor_dimensions():
    rng = np.random.default_rng(0)
    patch = rng.integers(0, 255, (64, 64), dtype=np.uint8)
    assert hog_descriptor(patch).shape == (HOG_DIM,)
    assert lbp_descriptor(patch).shape == (LBP_DIM,)
    assert HOG_DIM == 1764 and LBP_DIM == 640


def test_image_features_shape():
    rng = np.random.default_rng(0)
    image = rng.integers(0, 255, (256, 256), dtype=np.uint8)
    assert extract_features(image).shape == (49, 2404)
    assert extract_features(image, use_hog=False).shape == (49, 640)
    assert extract_features(image, use_lbp=False).shape == (49, 1764)


def test_load_gray_resizes(tmp_path):
    from PIL import Image

    path = tmp_path / "x.png"
    Image.new("RGB", (40, 60), (10, 20, 30)).save(path)
    assert load_gray(path).shape == (256, 256)


def test_map_from_grid_shape_and_finiteness():
    rng = np.random.default_rng(0)
    score_map = map_from_grid(rng.random((7, 7)), (60, 40))
    assert score_map.shape == (60, 40)
    assert np.isfinite(score_map).all()


@pytest.mark.parametrize("kwargs", [{"use_hog": False, "use_lbp": False}])
def test_no_descriptor_rejected(kwargs):
    from det.hog_lbp import HogLbpDetector

    with pytest.raises(ValueError, match="descriptor"):
        HogLbpDetector(**kwargs)
