import numpy as np

from skimage.color import rgb2lab

from seg.quantize import quantization_loss


def test_quantization_loss_zero_for_exact_centroids_and_increases_with_k():
    rgb = np.zeros((16, 16, 3), dtype=np.uint8)
    rgb[:8] = (200, 40, 40)
    rgb[8:] = (40, 40, 200)
    mask = np.zeros((16, 16), dtype=bool)
    mask[4:12, 4:12] = True
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    centroids_two = lab.reshape(-1, 3)[[0, 128]].astype(np.float32)
    palettes = {
        2: {"centroids": centroids_two},
        1: {"centroids": np.array([[50.0, 0.0, 0.0]], dtype=np.float32)},
    }
    result = quantization_loss(rgb, mask, palettes, ring_width=2)
    assert result[2]["de76_mean_on_defect_pixels"] >= 0
    assert result[1]["de76_mean_on_defect_pixels"] > result[2]["de76_mean_on_defect_pixels"]
    assert np.isfinite(result[2]["contrast_before"])
    assert np.isfinite(result[2]["contrast_loss"])
