"""Reconstruct the persisted split file from a manifest and dataset root.

Usage:
    DATA_ROOT=/path/to/data python -m data.build_split
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .manifest import scan_dataset
from .registry import get_dataset
from .split import names_sha256, split_names


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="mvtec-bottle-v1")
    parser.add_argument("--registry", default=str(repo_root / "data" / "registry.yaml"))
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    parser.add_argument("--seed", type=int, default=None, help="override the registry seed (M2 split uses 20260111)")
    args = parser.parse_args(argv)

    entry = get_dataset(args.registry, args.dataset, args.data_root)
    layout = scan_dataset(entry["root"], entry.get("counts"))
    split_seed = entry["seed"] if args.seed is None else args.seed
    fit, normal_val = split_names([p.name for p in layout.train_good], split_seed)

    split = {
        "dataset_id": args.dataset,
        "seed": split_seed,
        "fit": fit,
        "normal_val": normal_val,
        "fit_sha256": names_sha256(fit),
        "normal_val_sha256": names_sha256(normal_val),
    }
    out = repo_root / "data" / "manifests" / f"{args.dataset}-split.json"
    out.write_text(json.dumps(split, indent=2) + "\n")
    print(f"fit={len(fit)} normal_val={len(normal_val)} seed={split['seed']}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
