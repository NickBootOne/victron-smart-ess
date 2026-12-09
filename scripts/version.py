"""CalVer helper: YYYY.MM.RR (Europe/Amsterdam calendar month).

Usage:
  python scripts/version.py check          # verify all files carry the same version
  python scripts/version.py next           # print the next free version based on git tags
  python scripts/version.py set 2026.12.02 # write the version into all files
  python scripts/version.py validate X     # exit 1 when X is not a valid CalVer version
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PATTERN = re.compile(r"^(\d{4})\.(0[1-9]|1[0-2])\.(\d{2})$")
MANIFEST = ROOT / "custom_components" / "victron_smart_ess" / "manifest.json"
CONST = ROOT / "custom_components" / "victron_smart_ess" / "const.py"
PACKAGE = ROOT / "frontend" / "package.json"
TS_VERSION = ROOT / "frontend" / "src" / "version.ts"
PYPROJECT = ROOT / "pyproject.toml"
CHANGELOG = ROOT / "CHANGELOG.md"
# README version lines: (file, regex with one group around the version, template)
READMES = [
    (ROOT / "README.md", r"Current version: \*\*([^*]+)\*\*", "Current version: **{}**"),
    (ROOT / "README.nl.md", r"Actuele versie: \*\*([^*]+)\*\*", "Actuele versie: **{}**"),
]


def is_valid(version: str) -> bool:
    match = PATTERN.match(version)
    return bool(match) and int(match.group(3)) >= 1


def key(version: str) -> tuple[int, int, int]:
    year, month, release = version.split(".")
    return int(year), int(month), int(release)


def next_version(tags: list[str], now: datetime | None = None) -> str:
    now = now or datetime.now(ZoneInfo("Europe/Amsterdam"))
    prefix = f"{now.year:04d}.{now.month:02d}."
    used = [int(t.split(".")[2]) for t in tags if is_valid(t) and t.startswith(prefix)]
    return f"{prefix}{(max(used) + 1 if used else 1):02d}"


def current_versions() -> dict[str, str | None]:
    const = re.search(r'VERSION: Final = "([^"]+)"', CONST.read_text(encoding="utf-8"))
    ts = (
        re.search(r'VERSION = "([^"]+)"', TS_VERSION.read_text(encoding="utf-8"))
        if TS_VERSION.exists()
        else None
    )
    py = re.search(r'^version = "([^"]+)"', PYPROJECT.read_text(encoding="utf-8"), re.M)
    log = (
        re.search(r"^## (\d{4}\.\d{2}\.\d{2})", CHANGELOG.read_text(encoding="utf-8"), re.M)
        if CHANGELOG.exists()
        else None
    )
    return {
        "manifest.json": json.loads(MANIFEST.read_text(encoding="utf-8"))["version"],
        "const.py": const.group(1) if const else None,
        "frontend/package.json": json.loads(PACKAGE.read_text(encoding="utf-8"))["version"]
        if PACKAGE.exists()
        else None,
        "frontend/src/version.ts": ts.group(1) if ts else None,
        "pyproject.toml": py.group(1) if py else None,
        "CHANGELOG.md (latest)": log.group(1) if log else None,
        **{
            path.name: (
                m.group(1) if (m := re.search(rx, path.read_text(encoding="utf-8"))) else None
            )
            for path, rx, _ in READMES
            if path.exists()
        },
    }


def set_version(version: str) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["version"] = version
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    CONST.write_text(
        re.sub(
            r'VERSION: Final = "[^"]+"',
            f'VERSION: Final = "{version}"',
            CONST.read_text(encoding="utf-8"),
        ),
        encoding="utf-8",
    )
    PYPROJECT.write_text(
        re.sub(
            r'^version = "[^"]+"',
            f'version = "{version}"',
            PYPROJECT.read_text(encoding="utf-8"),
            flags=re.M,
        ),
        encoding="utf-8",
    )
    if PACKAGE.exists():
        package = json.loads(PACKAGE.read_text(encoding="utf-8"))
        package["version"] = version
        PACKAGE.write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")
    TS_VERSION.write_text(f'export const VERSION = "{version}";\n', encoding="utf-8")
    for path, rx, template in READMES:
        if path.exists():
            text = path.read_text(encoding="utf-8")
            path.write_text(re.sub(rx, template.format(version), text), encoding="utf-8")


def git_tags() -> list[str]:
    """Local tags plus the tags on origin (releases are tagged by the Release workflow on
    GitHub, so a local clone may not have them yet)."""
    local = subprocess.run(
        ["git", "tag", "--list"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    tags = {t.strip() for t in local.stdout.splitlines() if t.strip()}
    remote = subprocess.run(
        ["git", "ls-remote", "--tags", "--refs", "origin"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    tags.update(
        line.rsplit("refs/tags/", 1)[1].strip()
        for line in remote.stdout.splitlines()
        if "refs/tags/" in line
    )
    return sorted(tags)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "validate":
        return 0 if is_valid(argv[2]) else 1
    if cmd == "next":
        print(next_version(git_tags()))
        return 0
    if cmd == "set":
        if not is_valid(argv[2]):
            print(f"Invalid CalVer version: {argv[2]}")
            return 1
        set_version(argv[2])
        return 0
    if cmd == "check":
        versions = current_versions()
        values = {v for v in versions.values()}
        for name, value in versions.items():
            print(f"{name:28} {value}")
        if len(values) != 1 or None in values or not is_valid(next(iter(values))):
            print("Version mismatch or invalid version")
            return 1
        if len(argv) > 2 and argv[2] != next(iter(values)):
            print(f"Expected {argv[2]}")
            return 1
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
