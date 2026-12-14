import numpy as np
import pytest
from PIL import Image

from det.resnet import GRID, LOCATIONS, PatchCoreLite, ResNet18Extractor, ResNetNN, greedy_kcenter


def _noise(path, seed, size=64):
    rng = np.random.default_rng(seed)
    Image.fromarray(rng.integers(60, 200, (size, size, 3), dtype=np.uint8)).save(path)


def test_extractor_shape_and_normalization(tmp_path):
    path = tmp_path / "a.png"
    _noise(path, 0)
    embedding = ResNet18Extractor().extract([path])
    assert embedding.shape == (1, LOCATIONS, 384)
    norms = np.linalg.norm(embedding[0], axis=1)
    assert np.allclose(norms, 1.0, atol=1e-4)


def test_kcenter_is_deterministic_and_starts_at_farthest_point():
    rng = np.random.default_rng(0)
    candidates = rng.normal(size=(200, 16)).astype(np.float32)
    first = greedy_kcenter(candidates, 10)
    second = greedy_kcenter(candidates, 10)
    assert np.array_equal(first, second)
    assert first.shape == (10, 16)

    mean = candidates.mean(axis=0)
    farthest = int(np.argmax(((candidates - mean) ** 2).sum(axis=1)))
    assert np.array_equal(first[0], candidates[farthest])


def test_patchcore_coreset_size_and_score(tmp_path):
    paths = []
    for index in range(4):
        path = tmp_path / f"n{index}.png"
        _noise(path, index)
        paths.append(path)
    detector = PatchCoreLite(ratio=0.01)
    detector.fit(paths)
    expected = round(0.01 * 4 * GRID * GRID)
    assert detector.metadata()["coreset_size"] == expected
    result = detector.score([paths[0]])[0]
    assert np.isfinite(result.score)
    assert result.map.shape == (64, 64)


def test_resnet_nn_score_direction(tmp_path):
    paths = []
    for index in range(4):
        path = tmp_path / f"n{index}.png"
        _noise(path, index)
        paths.append(path)
    detector = ResNetNN(bank_cap=1000)
    detector.fit(paths)

    anomaly = tmp_path / "anomaly.png"
    array = np.full((64, 64, 3), 100, dtype=np.uint8)
    array[16:48, 16:48] = 255
    Image.fromarray(array).save(anomaly)
    normal_score, anomaly_score = detector.score([paths[0], anomaly])
    assert anomaly_score.score > normal_score.score
