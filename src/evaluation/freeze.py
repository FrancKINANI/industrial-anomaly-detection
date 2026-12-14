"""Freeze M1 configurations and thresholds from normal validation only.

This script must run before the sealed test is opened. It writes
``configs/det/m1_freeze.json`` plus a SHA-256 sidecar; the evaluation records that
hash in every final run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUNS = {
    "hog-lbp": "M1-20261214-b74e4576",
    "resnet-nn": "M1-20261214-e58eca85",
    "patchcore-lite": "M1-20261214-32c8f3cf",
}
BOOTSTRAP_SEED = 20260120
BOOTSTRAP_ITERATIONS = 1000


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-root", default=str(REPO_ROOT / "outputs" / "runs"))
    parser.add_argument("--out", default=str(REPO_ROOT / "configs" / "det" / "m1_freeze.json"))
    parser.add_argument("--hog-run", default=DEFAULT_RUNS["hog-lbp"])
    parser.add_argument("--resnet-run", default=DEFAULT_RUNS["resnet-nn"])
    parser.add_argument("--patchcore-run", default=DEFAULT_RUNS["patchcore-lite"])
    args = parser.parse_args(argv)

    runs = {
        "hog-lbp": args.hog_run,
        "resnet-nn": args.resnet_run,
        "patchcore-lite": args.patchcore_run,
    }
    manifest_path = REPO_ROOT / "data" / "manifests" / "mvtec-bottle-v1.sha256.json"
    split_path = REPO_ROOT / "data" / "manifests" / "mvtec-bottle-v1-split.json"
    manifest = json.loads(manifest_path.read_text())
    split = json.loads(split_path.read_text())

    methods = {}
    for method, run_id in runs.items():
        run_dir = Path(args.runs_root) / "M1" / run_id
        config = yaml.safe_load((run_dir / "config.yaml").read_text())
        metrics = json.loads((run_dir / "metrics.json").read_text())
        rows = _read_scores(run_dir / "per_item.csv")
        if len(rows) != 42:
            raise ValueError(f"{run_id}: expected 42 validation scores, found {len(rows)}")

        scores = np.array(rows)
        tau_img = float(np.quantile(scores, 0.95, method="linear"))
        rng = np.random.default_rng(BOOTSTRAP_SEED)
        bootstrap = [
            np.quantile(rng.choice(scores, size=len(scores), replace=True), 0.95, method="linear")
            for _ in range(BOOTSTRAP_ITERATIONS)
        ]

        methods[method] = {
            "run_id": run_id,
            "run_class": "exploratory",
            "config": config,
            "tau_img": tau_img,
            "tau_img95": [float(np.quantile(bootstrap, 0.025)), float(np.quantile(bootstrap, 0.975))],
            "n_validation_at_or_above_tau_img": int((scores >= tau_img).sum()),
            "tau_pix": float(metrics["pixel_threshold_candidates"]["median_q995"]),
            "tau_pix_q99": float(metrics["pixel_threshold_candidates"]["median_q99"]),
            "tau_pix_q999": float(metrics["pixel_threshold_candidates"]["median_q999"]),
        }

    freeze = {
        "module": "M1",
        "freeze_version": "1.0",
        "created_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "dataset_id": "mvtec-bottle-v1",
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "split_sha256": {
            "fit": split["fit_sha256"],
            "normal_val": split["normal_val_sha256"],
        },
        "conventions": {
            "image_threshold": "Q0.95 of the 42 normal validation image scores, linear interpolation, score >= tau",
            "pixel_threshold": "median over 42 normal validation maps of each map's Q0.995, native resolution",
            "bootstrap": {"iterations": BOOTSTRAP_ITERATIONS, "seed": BOOTSTRAP_SEED},
        },
        "methods": methods,
    }

    out = Path(args.out)
    out.write_text(json.dumps(freeze, indent=2) + "\n")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix(".sha256").write_text(f"{digest}  {out.name}\n")
    print(f"froze {len(methods)} methods -> {out}\nsha256={digest}")
    for method, entry in methods.items():
        print(
            f"  {method}: tau_img={entry['tau_img']:.6f} "
            f"(n>=tau={entry['n_validation_at_or_above_tau_img']}), "
            f"tau_pix={entry['tau_pix']:.6f}"
        )
    return 0


def _read_scores(path: Path) -> list[float]:
    lines = path.read_text().strip().splitlines()
    header = lines[0].split(",")
    column = header.index("score")
    return [float(line.split(",")[column]) for line in lines[1:]]


if __name__ == "__main__":
    raise SystemExit(main())
