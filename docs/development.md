# Development

## Setup

```powershell
py install 3.14
py -V:3.14 -m venv .venv
.venv\Scripts\python -m pip install pytest-homeassistant-custom-component ruff mypy
cd frontend; npm ci
```

## Checks

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy custom_components/victron_smart_ess/engine custom_components/victron_smart_ess/providers custom_components/victron_smart_ess/safety
.venv\Scripts\python -m pytest -p no:homeassistant   # on Windows: pure tests only
cd frontend; npm run lint; npm run typecheck; npm test; npm run build
python scripts/version.py check
```

The Home Assistant test harness needs a POSIX system, because it imports `fcntl`. On
Windows, `tests/test_integration.py` is skipped. These tests run in GitHub Actions on
Linux (`ci.yml`), and in WSL or on Linux/macOS locally.

## Generated files

- `scripts/build_translations.py` generates `strings.json` and `translations/*.json`.
  Edit the script, not the JSON files.
- `scripts/make_fixtures.py` generates the price fixtures. Run it with the venv Python,
  because it needs tzdata.
- `frontend/` builds into `custom_components/victron_smart_ess/frontend/`. The bundle is
  committed, so a ZIP or HACS install works without Node.

## Versions and releases

CalVer `YYYY.MM.RR`. The full rules are in [`CLAUDE.md`](../CLAUDE.md).

```powershell
python scripts/version.py next          # next free version for this month (Europe/Amsterdam)
python scripts/version.py set 2026.12.02
python scripts/package.py               # dist/victron_smart_ess.zip
```

The **Release** workflow (Actions → Release → Run workflow) validates the version, runs
all checks, builds the ZIP and creates the tag and the GitHub Release. Tick
*prerelease* only for explicit test builds: HACS hides pre-releases unless *Show beta
versions* is enabled.
