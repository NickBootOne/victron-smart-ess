"""Build the release ZIP (victron_smart_ess.zip) for HACS zip_release / manual install.

Usage: python scripts/package.py [output_dir]
The ZIP contains the contents of custom_components/victron_smart_ess at its root.
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "custom_components" / "victron_smart_ess"
SKIP_DIRS = {"__pycache__"}


def build(out_dir: Path) -> Path:
    bundle = SRC / "frontend" / "victron-smart-ess-card.js"
    if not bundle.exists():
        raise SystemExit("Card bundle missing: run `npm run build` in frontend/ first")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "victron_smart_ess.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(SRC.rglob("*")):
            if path.is_dir() or SKIP_DIRS.intersection(path.parts) or path.suffix == ".pyc":
                continue
            zf.write(path, path.relative_to(SRC).as_posix())
    return target


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"))
