"""Freeze M2 lambda grid/reference from the normal-only E2 run.

Writes ``configs/seg/m2_freeze.json`` and its ``.sha256`` sidecar. Refuses to
overwrite an existing freeze file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

from data.manifest import sha256_file
from seg.common import (
    CONFIG_PATH,
    FREEZE_PATH,
    MANIFEST_DIR,
    REPO_ROOT,
    config_sha256,
    load_config,
)


def _find_e2_run(runs_root: Path) -> str:
    candidates = []
    root = runs_root / "M2"
    if not root.is_dir():
        raise FileNotFoundError(f"no M2 runs under {root}")
    for run_dir in sorted(root.iterdir()):
        config_path = run_dir / "config.yaml"
        if not config_path.is_file():
            continue
        config = yaml.safe_load(config_path.read_text())
        if config.get("experiment") == "M2-E2":
            candidates.append((config_path.stat().st_mtime, run_dir.name))
    if not candidates:
        raise FileNotFoundError("no M2-E2 run found")
    return max(candidates)[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--runs-root", default=str(REPO_ROOT / "outputs" / "runs"))
    parser.add_argument("--e2-run-id", default=None)
    parser.add_argument("--out", default=str(FREEZE_PATH))
    args = parser.parse_args(argv)

    out = Path(args.out)
    if out.exists():
        raise FileExistsError(f"refusing to overwrite existing freeze: {out}")
    cfg = load_config(args.config)
    run_id = args.e2_run_id or _find_e2_run(Path(args.runs_root))
    run_dir = Path(args.runs_root) / "M2" / run_id
    e2_metrics = json.loads((run_dir / "metrics.json").read_text())
    split_path = MANIFEST_DIR / "mvtec-bottle-m2-v1-split.json"
    split = json.loads(split_path.read_text())
    if e2_metrics["split_seed"] != split["seed"]:
        raise ValueError("E2 run split seed does not match M2 split file")

    freeze = {
        "module": "M2",
        "freeze_version": "1.0",
        "created_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "config_sha256": config_sha256(cfg),
        "config": cfg,
        "e2_run_id": run_id,
        "dataset_ids": cfg["datasets"],
        "split_seed": split["seed"],
        "split_sha256": {
            "fit": split["fit_sha256"],
            "normal_val": split["normal_val_sha256"],
        },
        "manifest_sha256": {
            "mvtec-bottle-m2-v1": sha256_file(
                MANIFEST_DIR / "mvtec-bottle-m2-v1.sha256.json"
            ),
            "synth-seg-geom-v1": sha256_file(
                MANIFEST_DIR / "synth-seg-geom-v1.sha256.json"
            ),
        },
        "lambda_grid": e2_metrics["lambda_grid"],
        "lambda_ref": e2_metrics["lambda_ref"],
        "lambda_ref_rule": e2_metrics["lambda_ref_rule"],
        "conventions": {
            "tau_n3": "Q0.95 of N2 region scores pooled over the 42 normal validation images, linear interpolation, proposal if score >= tau",
            "region_score_k": cfg["region_score"]["k"],
            "lambda_never_chosen_on_m2_synthetic_masks": True,
            "m2_synthetic_annotations_label": "synthetic_dataset",
            "m2_base_images_label": "real_dataset",
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(freeze, indent=2) + "\n"
    out.write_text(payload)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    sidecar = out.with_suffix(".sha256")
    sidecar.write_text(f"{digest}  {out.name}\n")
    print(f"E2 run: {run_id}")
    print(f"lambda_ref={freeze['lambda_ref']:.6f}")
    print(f"wrote {out} sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
