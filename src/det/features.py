"""Patch grid, HOG/LBP descriptors and map reconstruction for M1."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from skimage.feature import hog, local_binary_pattern

IMAGE_SIZE = 256
PATCH = 64
STRIDE = 32
HOG_DIM = 7 * 7 * 4 * 9  # 1764
LBP_DIM = 8 * 8 * 10  # 640


def load_gray(path: str | Path, size: int = IMAGE_SIZE) -> np.ndarray:
    with Image.open(path) as image:
        gray = image.convert("L").resize((size, size), Image.BILINEAR)
    return np.asarray(gray, dtype=np.uint8)


def patch_positions(size: int = IMAGE_SIZE, patch: int = PATCH, stride: int = STRIDE) -> list[tuple[int, int]]:
    steps = range(0, size - patch + 1, stride)
    return [(row, col) for row in steps for col in steps]


def patch_grid(shape: tuple[int, int], patch: int = PATCH, stride: int = STRIDE) -> tuple[int, int]:
    rows = (shape[0] - patch) // stride + 1
    cols = (shape[1] - patch) // stride + 1
    return rows, cols


def hog_descriptor(patch: np.ndarray) -> np.ndarray:
    return hog(
        patch,
        orientations=9,
        pixels_per_cell=(8, 8),
        cells_per_block=(2, 2),
        block_norm="L2-Hys",
        feature_vector=True,
    )


def lbp_descriptor(patch: np.ndarray, cell: int = 8, bins: int = 10) -> np.ndarray:
    codes = local_binary_pattern(patch, P=8, R=1, method="uniform")
    histograms = []
    for row in range(0, patch.shape[0], cell):
        for col in range(0, patch.shape[1], cell):
            hist, _ = np.histogram(codes[row : row + cell, col : col + cell], bins=bins, range=(0, bins), density=True)
            histograms.append(hist)
    return np.concatenate(histograms)


def extract_features(image: np.ndarray, use_hog: bool = True, use_lbp: bool = True) -> np.ndarray:
    """Return a (n_patches, dim) float32 matrix for one grayscale image."""
    rows, cols = patch_grid(image.shape)
    features = []
    for row, col in patch_positions(image.shape[0]):
        patch = image[row : row + PATCH, col : col + PATCH]
        parts = []
        if use_hog:
            parts.append(hog_descriptor(patch))
        if use_lbp:
            parts.append(lbp_descriptor(patch))
        features.append(np.concatenate(parts))
    return np.asarray(features, dtype=np.float32).reshape(rows * cols, -1)


def map_from_grid(grid: np.ndarray, native_hw: tuple[int, int], sigma: float = 4.0) -> np.ndarray:
    """Smooth the patch grid, upsample bilinearly, then blur at native resolution."""
    smoothed = cv2.blur(grid.astype(np.float32), (3, 3))
    upscaled = cv2.resize(smoothed, (IMAGE_SIZE, IMAGE_SIZE), interpolation=cv2.INTER_LINEAR)
    native = cv2.resize(upscaled, (native_hw[1], native_hw[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(native, (0, 0), sigmaX=sigma, sigmaY=sigma)
