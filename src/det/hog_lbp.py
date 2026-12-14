"""M1 method 1: local HOG/LBP + One-Class SVM."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from .base import ImageScore, assert_fit_paths
from .features import extract_features, load_gray, map_from_grid


class HogLbpDetector:
    def __init__(
        self,
        nu: float = 0.1,
        use_hog: bool = True,
        use_lbp: bool = True,
        sigma: float = 4.0,
    ):
        if nu <= 0 or nu > 1:
            raise ValueError("nu must be in (0, 1]")
        if not (use_hog or use_lbp):
            raise ValueError("at least one descriptor must be enabled")
        self.nu = nu
        self.use_hog = use_hog
        self.use_lbp = use_lbp
        self.sigma = sigma
        self.scaler: StandardScaler | None = None
        self.svm: OneClassSVM | None = None

    def fit(self, normal_fit_images: Sequence[Path]) -> None:
        assert_fit_paths(normal_fit_images)
        features = np.concatenate(
            [extract_features(load_gray(path), self.use_hog, self.use_lbp) for path in normal_fit_images]
        )
        self.scaler = StandardScaler().fit(features)
        self.svm = OneClassSVM(kernel="rbf", nu=self.nu, gamma="scale").fit(
            self.scaler.transform(features)
        )

    def score(self, images: Sequence[Path]) -> list[ImageScore]:
        if self.scaler is None or self.svm is None:
            raise RuntimeError("fit() must be called before score()")
        results = []
        for path in images:
            image = load_gray(path)
            features = self.scaler.transform(extract_features(image, self.use_hog, self.use_lbp))
            patch_scores = -self.svm.decision_function(features)
            grid = patch_scores.reshape(7, 7)
            with Image.open(path) as handle:
                native_hw = (handle.height, handle.width)
            results.append(
                ImageScore(
                    path=str(path),
                    score=float(patch_scores.max()),
                    map=map_from_grid(grid, native_hw, self.sigma),
                )
            )
        return results

    def metadata(self) -> dict:
        return {
            "method": "hog_lbp_ocsvm",
            "name": "local HOG/LBP + One-Class SVM",
            "features": ("HOG" if self.use_hog else "") + ("+LBP" if self.use_lbp else ""),
            "dimensions": 1764 * int(self.use_hog) + 640 * int(self.use_lbp),
            "patch": 64,
            "stride": 32,
            "image_size": 256,
            "nu": self.nu,
            "gamma": "scale",
            "image_aggregation": "max",
            "map": "3x3 mean on 7x7 grid, bilinear to 256, bilinear to native, Gaussian sigma=4 px",
        }
