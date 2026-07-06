#!/usr/bin/env python3
"""Copy finished deliverables from local project back to OneDrive archive."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import os

REPO = Path(__file__).resolve().parent.parent
LOCAL = Path(os.environ.get("VIBE_PROJECTS_ROOT", "C:/vibe/projects"))
ARCHIVE = REPO / "projects"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", help="Project folder name, e.g. 2026-07-01_c0327")
    args = ap.parse_args()

    src = LOCAL / args.slug / "20_DELIVER"
    dst = ARCHIVE / args.slug / "20_DELIVER"
    if not src.is_dir():
        raise SystemExit(f"No deliverables at {src}")

    for item in src.iterdir():
        target = dst / item.name
        dst.mkdir(parents=True, exist_ok=True)
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            for f in item.iterdir():
                shutil.copy2(f, target / f.name)
        else:
            shutil.copy2(item, target)
        print(f"  synced {item.name}")
    print(f"Done: {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
