"""M1 methods 2 and 3: frozen ResNet18 patch bank and PatchCore-lite.

Both use the same backbone, input size and patch grid. PatchCore-lite is a
documented simplification: ResNet18 instead of WideResNet50, no local
re-weighting. It is never named PatchCore in results.
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from sklearn.neighbors import NearestNeighbors
from torchvision.models import ResNet18_Weights, resnet18

from .base import ImageScore, assert_fit_paths
from .features import map_from_grid

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
GRID = 32
LOCATIONS = GRID * GRID  # 1024
DIMS = 384


class ResNet18Extractor:
    """Frozen ImageNet ResNet18; layer2 + upsampled layer3, L2-normalized."""

    def __init__(self) -> None:
        self.model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1).eval()
        for parameter in self.model.parameters():
            parameter.requires_grad_(False)

    @torch.no_grad()
    def extract(self, paths: Sequence[Path], batch_size: int = 16) -> np.ndarray:
        batches = [paths[i : i + batch_size] for i in range(0, len(paths), batch_size)]
        outputs = [self._extract_batch(batch) for batch in batches]
        return np.concatenate(outputs, axis=0)

    @torch.no_grad()
    def _extract_batch(self, paths: Sequence[Path]) -> np.ndarray:
        batch = torch.stack([_to_tensor(path) for path in paths])
        model = self.model
        x = model.maxpool(model.relu(model.bn1(model.conv1(batch))))
        x = model.layer1(x)
        layer2 = model.layer2(x)
        layer3 = model.layer3(layer2)
        layer3 = F.interpolate(layer3, size=(GRID, GRID), mode="bilinear", align_corners=False)
        features = torch.cat([layer2, layer3], dim=1)
        features = F.avg_pool2d(features, 3, stride=1, padding=1)
        features = features.flatten(2).transpose(1, 2)
        features = F.normalize(features, p=2, dim=2)
        return features.cpu().numpy().astype(np.float32)


def _to_tensor(path: Path) -> torch.Tensor:
    with Image.open(path) as image:
        rgb = image.convert("RGB").resize((256, 256), Image.BILINEAR)
    array = np.asarray(rgb, dtype=np.float32) / 255.0
    array = (array - IMAGENET_MEAN) / IMAGENET_STD
    return torch.from_numpy(array.transpose(2, 0, 1))


def _sample_bank(flat: np.ndarray, cap: int, seed: int) -> np.ndarray:
    if len(flat) <= cap:
        return flat
    indices = np.random.default_rng(seed).choice(len(flat), size=cap, replace=False)
    return flat[np.sort(indices)]


def greedy_kcenter(candidates: np.ndarray, k: int) -> np.ndarray:
    """Deterministic greedy k-center: start at the point farthest from the mean."""
    mean = candidates.mean(axis=0)
    norms = np.einsum("ij,ij->i", candidates, candidates)
    first_distance = norms - 2.0 * candidates @ mean + float(mean @ mean)
    selected = [int(np.argmax(first_distance))]
    min_distance = norms - 2.0 * candidates @ candidates[selected[0]] + norms[selected[0]]
    for _ in range(1, min(k, len(candidates))):
        min_distance[selected] = -np.inf
        nxt = int(np.argmax(min_distance))
        selected.append(nxt)
        updated = norms - 2.0 * candidates @ candidates[nxt] + norms[nxt]
        min_distance = np.minimum(min_distance, updated)
    return candidates[selected]


class _NearestNeighbourDetector:
    """Shared scoring for the ResNet18 bank and the PatchCore-lite coreset."""

    def __init__(self, seed: int, sigma: float = 4.0):
        self.seed = seed
        self.sigma = sigma
        self.extractor: ResNet18Extractor | None = None
        self.index: NearestNeighbors | None = None
        self.bank_size = 0

    def fit(self, normal_fit_images: Sequence[Path]) -> None:
        assert_fit_paths(normal_fit_images)
        self.extractor = ResNet18Extractor()
        embeddings = self.extractor.extract(normal_fit_images)
        flat = embeddings.reshape(-1, DIMS)
        bank = self._build_bank(flat)
        self.bank_size = len(bank)
        self.index = NearestNeighbors(n_neighbors=1, metric="cosine", algorithm="brute").fit(bank)

    def score(self, images: Sequence[Path]) -> list[ImageScore]:
        if self.extractor is None or self.index is None:
            raise RuntimeError("fit() must be called before score()")
        results = []
        for path in images:
            embedding = self.extractor.extract([path])[0]
            distances, _ = self.index.kneighbors(embedding)
            grid = distances.reshape(GRID, GRID)
            with Image.open(path) as handle:
                native_hw = (handle.height, handle.width)
            results.append(
                ImageScore(
                    path=str(path),
                    score=float(grid.max()),
                    map=map_from_grid(grid, native_hw, self.sigma),
                )
            )
        return results

    def _build_bank(self, flat: np.ndarray) -> np.ndarray:
        raise NotImplementedError


class ResNetNN(_NearestNeighbourDetector):
    def __init__(self, seed: int = 20260110, bank_cap: int = 20000, sigma: float = 4.0):
        super().__init__(seed, sigma)
        self.bank_cap = bank_cap

    def _build_bank(self, flat: np.ndarray) -> np.ndarray:
        return _sample_bank(flat, self.bank_cap, self.seed)

    def metadata(self) -> dict:
        return {
            "method": "resnet18_nn",
            "name": "Frozen ResNet18 + 1-NN patch bank",
            "layers": ["layer2", "layer3"],
            "dimensions": DIMS,
            "locations": LOCATIONS,
            "bank_size": self.bank_size,
            "bank_cap": self.bank_cap,
            "seed": self.seed,
            "image_aggregation": "max",
            "map": "3x3 mean on 32x32 grid, bilinear to 256, bilinear to native, Gaussian sigma=4 px",
        }


class PatchCoreLite(_NearestNeighbourDetector):
    def __init__(
        self,
        seed: int = 20260110,
        ratio: float = 0.01,
        cap: int = 20000,
        sigma: float = 4.0,
    ):
        super().__init__(seed, sigma)
        self.ratio = ratio
        self.cap = cap

    def _build_bank(self, flat: np.ndarray) -> np.ndarray:
        target = min(self.cap, max(1, round(self.ratio * len(flat))))
        return greedy_kcenter(flat, target)

    def metadata(self) -> dict:
        return {
            "method": "patchcore_lite_resnet18",
            "name": "PatchCore-lite (ResNet18)",
            "layers": ["layer2", "layer3"],
            "dimensions": DIMS,
            "locations": LOCATIONS,
            "coreset_size": self.bank_size,
            "coreset_ratio": self.ratio,
            "coreset_cap": self.cap,
            "reweighting": False,
            "backbone_deviation": "ResNet18 instead of WideResNet50",
            "seed": self.seed,
            "image_aggregation": "max",
            "map": "3x3 mean on 32x32 grid, bilinear to 256, bilinear to native, Gaussian sigma=4 px",
        }
