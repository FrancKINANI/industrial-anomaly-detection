"""M2 segmentation primitives: SLIC, LAB RAG, threshold merge, region features, region score."""

from __future__ import annotations

import numpy as np
from skimage.color import rgb2lab
from skimage.feature import local_binary_pattern
from skimage.filters import sobel_h, sobel_v
from skimage.segmentation import slic
from sklearn.neighbors import NearestNeighbors

FEATURE_NAMES = [
    "mean_L",
    "mean_a",
    "mean_b",
    "std_L",
    "std_a",
    "std_b",
    "grad_mean",
    *[f"lbp_{index}" for index in range(10)],
    "area_fraction",
]
FEATURE_DIMENSIONS = len(FEATURE_NAMES)


def segment_slic(
    rgb: np.ndarray,
    *,
    n_segments: int = 300,
    compactness: float = 10.0,
    max_num_iter: int = 10,
    enforce_connectivity: bool = True,
) -> np.ndarray:
    """Return a dense SLIC label map (0..K-1)."""
    labels = slic(
        rgb,
        n_segments=n_segments,
        compactness=compactness,
        max_num_iter=max_num_iter,
        enforce_connectivity=enforce_connectivity,
        channel_axis=-1,
        start_label=0,
    )
    return _dense(labels)


def _dense(labels: np.ndarray) -> np.ndarray:
    _, inverse = np.unique(labels, return_inverse=True)
    return inverse.reshape(labels.shape).astype(np.int32)


class RAG:
    """Adjacency graph between SLIC regions with LAB mean-colour distance weights."""

    def __init__(self, means: np.ndarray, u: np.ndarray, v: np.ndarray, weights: np.ndarray):
        self.means = means
        self.u = u
        self.v = v
        self.weights = weights
        order = np.argsort(weights, kind="stable")
        self.u, self.v, self.weights = u[order], v[order], weights[order]

    @property
    def n_nodes(self) -> int:
        return int(self.means.shape[0])


def build_rag(lab: np.ndarray, labels: np.ndarray) -> RAG:
    """4- and 8-neighbour region adjacency, edge weight = Euclidean LAB mean distance."""
    dense = _dense(labels)
    n = int(dense.max()) + 1
    flat = dense.ravel().astype(np.int64)
    counts = np.bincount(flat, minlength=n).astype(np.float64)
    means = np.stack(
        [
            np.bincount(flat, weights=lab[..., channel].ravel(), minlength=n)
            / np.maximum(counts, 1.0)
            for channel in range(3)
        ],
        axis=1,
    )
    pairs = []
    for a, b in (
        (dense[:, :-1], dense[:, 1:]),
        (dense[:-1, :], dense[1:, :]),
        (dense[:-1, :-1], dense[1:, 1:]),
        (dense[:-1, 1:], dense[1:, :-1]),
    ):
        mask = a != b
        if mask.any():
            left = a[mask].astype(np.int64)
            right = b[mask].astype(np.int64)
            pairs.append((np.minimum(left, right), np.maximum(left, right)))
    if not pairs:
        return RAG(means, np.array([], dtype=np.int64), np.array([], dtype=np.int64), np.array([]))
    left = np.concatenate([p[0] for p in pairs])
    right = np.concatenate([p[1] for p in pairs])
    keys = left * n + right
    _, unique_index = np.unique(keys, return_index=True)
    left, right = left[unique_index], right[unique_index]
    weights = np.linalg.norm(means[left] - means[right], axis=1)
    return RAG(means, left, right, weights.astype(np.float64))


def cut_rag(labels: np.ndarray, rag: RAG, threshold: float) -> np.ndarray:
    """Merge RAG edges with weight < threshold (same rule as skimage cut_threshold)."""
    dense = _dense(labels)
    parent = np.arange(rag.n_nodes, dtype=np.int64)

    def find(node: int) -> int:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = int(parent[node])
        return node

    for u, v, weight in zip(rag.u, rag.v, rag.weights):
        if weight >= threshold:
            break
        root_u, root_v = find(int(u)), find(int(v))
        if root_u != root_v:
            parent[root_v] = root_u

    roots = np.array([find(node) for node in range(rag.n_nodes)], dtype=np.int64)
    _, component = np.unique(roots, return_inverse=True)
    return component.astype(np.int32)[dense]


def lambda_grid(weights: np.ndarray, size: int = 20) -> list[float]:
    """Log-spaced grid between smallest strictly positive and largest observed weight."""
    weights = np.asarray(weights, dtype=np.float64)
    positive = weights[weights > 0]
    if positive.size == 0:
        raise ValueError("no positive RAG edge weight")
    low, high = float(positive.min()), float(weights.max())
    if high <= low:
        return [low] * size
    return [float(value) for value in np.geomspace(low, high, size)]


class RegionFeatureExtractor:
    """18-dimensional region descriptor from ADR-0007 §Révision."""

    def __init__(self, rgb: np.ndarray, lab: np.ndarray | None = None):
        self.lab = rgb2lab(rgb.astype(np.float64) / 255.0) if lab is None else lab
        luminance = self.lab[..., 0]
        self.grad = np.hypot(sobel_h(luminance), sobel_v(luminance))
        luminance_u8 = np.clip(luminance * 2.55, 0, 255).astype(np.uint8)
        self.lbp = local_binary_pattern(luminance_u8, P=8, R=1, method="uniform").astype(np.uint8)
        self.shape = self.lab.shape[:2]

    def features(self, labels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return ``(dense_labels, features)`` with rows in dense label order."""
        _, inverse = np.unique(labels, return_inverse=True)
        dense = inverse.reshape(labels.shape).astype(np.int32)
        n = int(dense.max()) + 1
        flat = dense.ravel().astype(np.int64)
        counts = np.bincount(flat, minlength=n).astype(np.float64)
        means, stds = [], []
        for channel in range(3):
            values = self.lab[..., channel].ravel()
            mean = np.bincount(flat, weights=values, minlength=n) / counts
            mean_sq = np.bincount(flat, weights=values * values, minlength=n) / counts
            means.append(mean)
            stds.append(np.sqrt(np.maximum(mean_sq - mean * mean, 0.0)))
        grad_mean = np.bincount(flat, weights=self.grad.ravel(), minlength=n) / counts
        combined = flat * 10 + self.lbp.ravel().astype(np.int64)
        histogram = np.bincount(combined, minlength=n * 10).reshape(n, 10) / counts[:, None]
        area_fraction = counts / float(self.shape[0] * self.shape[1])
        features = np.column_stack(
            [*means, *stds, grad_mean, histogram, area_fraction]
        ).astype(np.float64)
        if features.shape != (n, FEATURE_DIMENSIONS):
            raise AssertionError(f"unexpected feature shape {features.shape}")
        return dense, features


class RegionModel:
    """Robust z-score + k-NN distance to the normal region bank."""

    def __init__(self, *, k: int = 5, ks: tuple[int, ...] = (1, 5, 10), clip: float = 5.0):
        self.k = k
        self.ks = tuple(sorted(set(ks) | {k}))
        self.clip = clip
        self.median = None
        self.scale = None
        self.bank = None
        self.neighbours = None
        self.n_fit_regions = 0

    def fit(self, feature_batches: list[np.ndarray]) -> "RegionModel":
        if not feature_batches:
            raise ValueError("no fitting regions")
        matrix = np.vstack(feature_batches).astype(np.float64)
        if matrix.shape[1] != FEATURE_DIMENSIONS:
            raise ValueError(f"expected {FEATURE_DIMENSIONS} features, got {matrix.shape[1]}")
        self.median = np.median(matrix, axis=0)
        q1, q3 = np.quantile(matrix, [0.25, 0.75], axis=0, method="linear")
        iqr = q3 - q1
        scale = iqr / 1.349
        fallback = matrix.std(axis=0)
        scale = np.where(scale > 1e-12, scale, np.where(fallback > 1e-12, fallback, 1.0))
        self.scale = scale
        self.bank = self._transform(matrix).astype(np.float32)
        self.n_fit_regions = int(matrix.shape[0])
        self.neighbours = NearestNeighbors(
            n_neighbors=max(self.ks), algorithm="brute", metric="euclidean"
        ).fit(self.bank)
        return self

    def _transform(self, features: np.ndarray) -> np.ndarray:
        z = (features - self.median) / self.scale
        return np.clip(z, -self.clip, self.clip)

    def scores(self, features: np.ndarray) -> dict[int, np.ndarray]:
        z = self._transform(np.atleast_2d(features)).astype(np.float32)
        distances, _ = self.neighbours.kneighbors(z)
        cumulative = np.cumsum(distances, axis=1)
        return {k: cumulative[:, k - 1] / float(k) for k in self.ks}

    def metadata(self) -> dict:
        return {
            "feature_names": FEATURE_NAMES,
            "dimensions": FEATURE_DIMENSIONS,
            "n_fit_regions": self.n_fit_regions,
            "k": self.k,
            "k_sensitivity": list(self.ks),
            "clip": self.clip,
            "normalizer": "robust z-score (median, IQR/1.349), clipped to +/-5",
            "score": "mean Euclidean distance to k nearest normal regions",
            "normalizer_median": [float(v) for v in self.median],
            "normalizer_scale": [float(v) for v in self.scale],
        }
