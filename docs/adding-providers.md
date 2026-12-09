# Adding a price provider

Many sensors work without code through the **generic provider**. Set the forecast
attribute name (several comma-separated paths are allowed), the start, end and value keys,
the price kind (market or consumer) and a scale factor in the wizard.

For a native provider:

1. Create `custom_components/victron_smart_ess/providers/<name>.py` with a function

   ```python
   def parse(state: str | None, attrs: Mapping[str, Any], options: Mapping[str, Any], now: datetime) -> ProviderResult
   ```

   - It returns `RawPrice` items with aware UTC `start`/`end` and prices in EUR/kWh.
   - Set `consumer_price` and/or `market_price`, and optionally `return_price`.
   - Skip invalid items. Never return `0` for missing data; add an error code instead.
   - Do not import `homeassistant`.
2. Register it in `providers/__init__.py` (`PROVIDERS`).
3. Add detection hints in `detection.py`, if the provider has its own integration domain.
4. Add the provider option and its labels in `scripts/build_translations.py`, then run it.
5. Add a fixture under `tests/fixtures/` (via `scripts/make_fixtures.py`) and tests in
   `tests/test_providers_tariff.py`. Cover DST days, negative prices and missing items.
6. Document it in the README and in `docs/`.
