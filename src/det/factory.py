"""Detector factory shared by validation runs and the sealed evaluation."""

from __future__ import annotations

from .hog_lbp import HogLbpDetector
from .resnet import PatchCoreLite, ResNetNN


def build_detector(method: str, config: dict, nu: float = 0.1, features: str = "full"):
    if method == "hog-lbp":
        return HogLbpDetector(
            nu=nu,
            use_hog=features in ("full", "hog"),
            use_lbp=features in ("full", "lbp"),
            sigma=float(config["map_sigma_px"]),
        )
    if method == "resnet-nn":
        return ResNetNN(
            seed=int(config["bank_seed"]),
            bank_cap=int(config["bank_cap"]),
            sigma=float(config["map_sigma_px"]),
        )
    if method == "patchcore-lite":
        return PatchCoreLite(
            seed=int(config["bank_seed"]),
            ratio=float(config["coreset_ratio"]),
            cap=int(config["coreset_cap"]),
            sigma=float(config["map_sigma_px"]),
        )
    raise ValueError(f"unknown method: {method}")
