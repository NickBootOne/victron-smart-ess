# Local development and testing

Everything here is for development only and is not part of the integration that HACS
installs. Windows needs WSL with Ubuntu (Python ≥ 3.14.2).

## Full test suite, including the Home Assistant tests

The Home Assistant tests do not run on Windows; run them in WSL:

```powershell
wsl -u root -e apt-get install -y python3-venv python3-dev build-essential ffmpeg libturbojpeg0
wsl bash -lc "python3 -m venv ~/.venvs/vse && ~/.venvs/vse/bin/pip install pytest-homeassistant-custom-component ruff mypy"
wsl bash -lc "cd /mnt/c/Git/victron-smart-ess && ~/.venvs/vse/bin/python -m pytest -q -p no:cacheprovider"
```

## Test Home Assistant with a simulated Victron installation

`dev/ha/` holds a test Home Assistant with `vse_sim`, a simulated GX device and a
Zonneplan-style price sensor. The integration is linked to this checkout, so a restart
picks up your changes. Nothing in it can reach a real Victron installation.

```powershell
wsl bash dev/ha/setup.sh
wsl bash dev/ha/run.sh
wsl python3 dev/ha/onboard.py
```

- `setup.sh` installs the latest Home Assistant in `~/.venvs/vse-ha` and the configuration
  in `~/.vse-ha/config`.
- `run.sh` starts it on http://localhost:8123 (Ctrl+C stops it).
- `onboard.py` (in a second terminal) creates the test user and adds Victron Smart ESS
  with the simulated entities. The generated password is in `~/.vse-ha/credentials.json`.
- Open the **Victron Smart ESS** dashboard in the sidebar. The *Simulator* view shows the
  simulated GX: set the SoC, switch DESS on, or watch the RAM setpoint
  clear itself 60 s after the last write, like a real GX.

At 100 % the simulated BMS lowers its charge current limit to 0 A within a few minutes of
charging, to test charging until completely full.

The simulator model (`dev/ha/custom_components/vse_sim`): house load and solar follow the
clock, and the battery makes up the difference between them and the grid setpoint. Prices
follow realistic Dutch levels; tomorrow's prices appear after 13:00, as with Zonneplan.
