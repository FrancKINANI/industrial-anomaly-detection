"""M2-E4 K-Means colour-quantization ablation (never a detector input)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation
from skimage.color import rgb2lab
from sklearn.cluster import KMeans

from evaluation.m2_metrics import delta_e76


def load_rgb(path: str | Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"), dtype=np.uint8)


def load_mask(path: str | Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image.convert("L")) > 0


def sample_fit_lab_pixels(
    paths: list[Path], *, seed: int, pixels_per_image: int = 500
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    samples = []
    for path in paths:
        rgb = load_rgb(path)
        flat = rgb.reshape(-1, 3)
        index = rng.choice(flat.shape[0], size=min(pixels_per_image, flat.shape[0]), replace=False)
        samples.append(rgb2lab(flat[index][None, :, :].astype(np.float64) / 255.0)[0])
    return np.vstack(samples).astype(np.float32)


def fit_palettes(sample_lab: np.ndarray, ks: list[int], seed: int) -> dict[int, dict]:
    palettes: dict[int, dict] = {}
    for k in ks:
        model = KMeans(n_clusters=int(k), n_init=5, random_state=seed, algorithm="lloyd")
        model.fit(sample_lab)
        palettes[int(k)] = {
            "model": model,
            "centroids": model.cluster_centers_.astype(np.float32),
            "inertia": float(model.inertia_),
        }
    return palettes


def quantization_loss(
    synthetic_rgb: np.ndarray,
    mask: np.ndarray,
    palettes: dict[int, dict],
    *,
    ring_width: int = 10,
) -> dict[int, dict]:
    """Pixel quantization error on exact defect pixels, and defect/ring contrast loss."""
    lab = rgb2lab(synthetic_rgb.astype(np.float64) / 255.0)
    ring = binary_dilation(mask, iterations=ring_width) & ~mask
    mask_pixels = lab[mask].astype(np.float32)
    ring_pixels = lab[ring].astype(np.float32)
    contrast_before = (
        float(np.linalg.norm(mask_pixels.mean(axis=0) - ring_pixels.mean(axis=0)))
        if ring.any()
        else float("nan")
    )
    results = {}
    for k, palette in palettes.items():
        centroids = palette["centroids"]
        distances = np.linalg.norm(
            mask_pixels[:, None, :] - centroids[None, :, :], axis=-1
        )
        nearest = distances.argmin(axis=1)
        errors = distances[np.arange(mask_pixels.shape[0]), nearest]
        mean_error = float(errors.mean())
        if ring.any():
            ring_distances = np.linalg.norm(
                ring_pixels[:, None, :] - centroids[None, :, :], axis=-1
            )
            ring_nearest = ring_distances.argmin(axis=1)
            quantized_mask_mean = centroids[nearest].mean(axis=0)
            quantized_ring_mean = centroids[ring_nearest].mean(axis=0)
            contrast_after = float(
                np.linalg.norm(quantized_mask_mean - quantized_ring_mean)
            )
            contrast_loss = contrast_before - contrast_after
        else:
            contrast_after = float("nan")
            contrast_loss = float("nan")
        results[int(k)] = {
            "de76_mean_on_defect_pixels": mean_error,
            "de76_median_on_defect_pixels": float(np.median(errors)),
            "contrast_before": contrast_before,
            "contrast_after": contrast_after,
            "contrast_loss": contrast_loss,
        }
    return results


def compute_quantization_error_direct(
    rgb: np.ndarray, mask: np.ndarray, centroids: np.ndarray
) -> float:
    """Reference helper used by tests: mean CIE76 distance between pixels and centroids."""
    lab = rgb2lab(rgb.astype(np.float64) / 255.0)
    pixels = lab[mask].astype(np.float32)
    distances = np.linalg.norm(pixels[:, None, :] - centroids[None, :, :], axis=-1)
    return float(distances.min(axis=1).mean())
