# Starter Dry-Run Setup

`config_starter_dryrun_usdt.json` is a small paper-trading config meant for first runs, not for live funds.

The wallet is set to `1100` `USDT` on purpose: it is a practical stand-in for roughly `1000 EUR` while still using the more common `USDT` quote currency. This is simulated balance inside Freqtrade's dry-run wallet, not an exchange top-up.

The config points at `user_data/strategies/StarterTrendStrategy.py`, which is a conservative long-only starter strategy:

- It trades only when the market is already in an uptrend.
- It waits for a pullback to recover instead of buying random strength spikes.
- It exits when medium-term trend support breaks or momentum clearly weakens.

This is still only a starting point. Backtest it, inspect dry-run behavior, and tune the pairlist, stake size, and risk parameters before moving any closer to live trading.

Note: the bundled API server credentials are placeholders for local validation only. Replace them before any real persistent use.

## Repo-local backtesting

Tracked starter backtest/runtime configs live under `user_data/configs/` so both native runs and the bundled Docker setup can use them without copying files around.

Download starter data:

```bash
./scripts/starter-download-data.sh
```

Run a starter backtest:

```bash
./scripts/starter-backtest.sh
```

Both scripts default to `user_data/configs/starter_backtest.json`.

- `starter-download-data.sh` downloads `15m` and `1h` candles for the starter whitelist.
- Default download scope is `180` days; override with `DAYS=365`.
- Use `TIMERANGE=20240101-20241231` instead of `DAYS` when you want a fixed historical window.
- Extra CLI arguments are forwarded to `freqtrade`, so you can append flags like `--erase` or `--breakdown day`.

## Local UI / monitoring

For a disposable local or VM dry-run bot with the built-in UI/API enabled, use `user_data/configs/starter_dryrun_ui.json`.

If you want the best candidate preserved from the paused strategy-optimization work instead of the original starter strategy, there is also a tracked scaffold config at `user_data/configs/combined_binh_cluc_v5_tight_risk_majors_dryrun_ui.json`. That config was not promoted to active dry-run during the task; it is preserved only as the current best-known resume point.

Start it with:

```bash
./scripts/starter-dryrun-ui.sh
```

This binds the API/UI to host `127.0.0.1:8080` when Docker is used, while the in-container API server listens on `0.0.0.0` as required by Freqtrade's Docker setup.

The tracked starter runtime configs use `user_data_dir` instead of a relative `strategy_path`, which avoids the extra custom-strategy path warning for these repo-local runs.
