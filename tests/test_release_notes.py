"""Release notes rendering (shown in the Home Assistant update dialog)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "release_notes", ROOT / "scripts" / "release_notes.py"
)
assert _spec and _spec.loader
release_notes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_notes)

CHANGELOG = """# Changelog

## 2027.01.01

### Summary
EN: Better planning.
NL: Betere planning.

### Fixed
- Fixed a thing.

### Upgrade notes
- Re-run the wizard.

## 2026.12.01

### Added
- Old stuff.
"""


def test_renders_sections_in_order_with_restart_notice() -> None:
    sections = release_notes.parse_changelog(CHANGELOG, "2027.01.01")
    text = release_notes.render("2027.01.01", sections, prerelease=False, previous="2026.12.01")
    assert "🇬🇧 Better planning." in text
    assert "🇳🇱 Betere planning." in text
    assert "Restart Home Assistant" in text
    assert "- Re-run the wizard." in text
    assert "### 🐛 Fixed" in text
    assert "Old stuff" not in text
    assert "compare/2026.12.01...2027.01.01" in text
    assert "Pre-release" not in text
    assert text.index("Updating") < text.index("Fixed")


def test_prerelease_banner_and_missing_version() -> None:
    sections = release_notes.parse_changelog(CHANGELOG, "2026.12.01")
    assert "Pre-release" in release_notes.render("2026.12.01", sections, True, None)
    with pytest.raises(KeyError):
        release_notes.parse_changelog(CHANGELOG, "2027.02.01")


def test_current_changelog_renders() -> None:
    assert release_notes.main(["2026.12.01", "--prerelease"]) == 0
