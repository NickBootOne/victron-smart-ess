"""CalVer rules: format, ordering, next version per Europe/Amsterdam month."""

from __future__ import annotations

import importlib.util
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("version_tool", ROOT / "scripts" / "version.py")
assert spec and spec.loader
version_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(version_tool)

AMS = ZoneInfo("Europe/Amsterdam")


@pytest.mark.parametrize("value", ["2026.12.01", "2027.01.01", "2027.02.10"])
def test_valid(value):
    assert version_tool.is_valid(value)


@pytest.mark.parametrize(
    "value", ["v2026.12.01", "2026.12.1", "2026.13.01", "2026.12.00", "1.0.0", "2026.12.01b1"]
)
def test_invalid(value):
    assert not version_tool.is_valid(value)


def test_ordering_is_numeric():
    versions = ["2026.12.10", "2026.12.02", "2027.01.01", "2026.12.09"]
    assert sorted(versions, key=version_tool.key) == [
        "2026.12.02",
        "2026.12.09",
        "2026.12.10",
        "2027.01.01",
    ]


def test_awesomeversion_ordering_matches_if_available():
    awesome = pytest.importorskip("awesomeversion")
    v = awesome.AwesomeVersion
    assert v("2026.12.10") > v("2026.12.09") > v("2026.12.02")
    assert v("2027.01.01") > v("2026.12.10")


def test_next_version_per_month():
    now = datetime(2026, 12, 9, 12, tzinfo=AMS)
    assert version_tool.next_version([], now) == "2026.12.01"
    assert (
        version_tool.next_version(["2026.12.01", "2026.12.02", "2026.11.07"], now) == "2026.12.03"
    )
    jan = datetime(2027, 1, 1, 0, 30, tzinfo=AMS)  # still 31 Dec in UTC
    assert version_tool.next_version(["2026.12.05"], jan) == "2027.01.01"


def test_repository_versions_consistent():
    versions = version_tool.current_versions()
    assert len(set(versions.values())) == 1, versions
