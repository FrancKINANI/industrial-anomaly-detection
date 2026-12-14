"""CLI: build the SHA-256 manifest for a registered dataset.

Usage:
    DATA_ROOT=/path/to/data python -m data.build_manifest
    DATA_ROOT=... python -m data.build_manifest --dataset mvtec-bottle-v1 --out ...
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from .manifest import build_manifest, validate_manifest, write_manifest
from .registry import get_dataset


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="mvtec-bottle-v1")
    parser.add_argument("--registry", default=str(repo_root / "data" / "registry.yaml"))
    parser.add_argument("--out", default=None, help="manifest path (default: registry entry)")
    parser.add_argument("--data-root", default=os.environ.get("DATA_ROOT"))
    args = parser.parse_args(argv)

    entry = get_dataset(args.registry, args.dataset, args.data_root)
    expected = {
        **entry.get("counts", {}),
        "defect_dirs": entry.get("defect_dirs", {}),
    }
    manifest = build_manifest(
        entry["root"],
        dataset_id=args.dataset,
        version=entry["version"],
        license=entry["license"],
        seed=entry["seed"],
        expected=expected,
    )
    validate_manifest(entry["root"], manifest)

    out = Path(args.out or entry["manifest"])
    if not out.is_absolute():
        out = repo_root / out
    write_manifest(manifest, out)

    print(f"{args.dataset}: {manifest['counts']}")
    print(f"split: fit={manifest['splits']['fit']['count']} "
          f"normal_val={manifest['splits']['normal_val']['count']} seed={manifest['seed']}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
