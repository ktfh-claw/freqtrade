# Fragtrade strategy optimization snapshot (2026-05-26)

This file is a stop-and-resume handoff for the `freqtrade-strategy-optimization` task.

Goal of the paused work:
- find one or more promising spot strategies for Binance majors in choppy / bearish `2025-2026` conditions
- target roughly `10-15%` backtest return as an initial success bar
- only promote something to dry-run after VM-backed validation

Current status:
- task intentionally stopped by user on `2026-05-26`
- recurring 20-minute reminder cron disabled
- no candidate reached the target bar
- best validated candidate so far is `CombinedBinHAndClucV5TightRisk` on a majors-only pair set

## Repo changes worth preserving

Strategies added or changed in this fork:
- `user_data/strategies/StarterTrendStrategy.py`
- `user_data/strategies/StarterTrendStrategyV2.py`
- `user_data/strategies/StarterSwingStrategy.py`
- `user_data/strategies/BBRSINaiveStrategy.py`
- `user_data/strategies/hlhb.py`
- `user_data/strategies/CombinedBinHAndClucV5.py`
- `user_data/strategies/CombinedBinHAndClucV5TightRisk.py`
- `user_data/strategies/CombinedBinHAndClucV5BinHOnly.py`
- `user_data/strategies/CombinedBinHAndClucV5ClucOnly.py`

Tracked configs added or changed:
- `user_data/configs/starter_backtest.json`
- `user_data/configs/starter_dryrun_ui.json`
- `user_data/configs/starter_trend_v2_backtest.json`
- `user_data/configs/starter_trend_v2_dryrun_ui.json`
- `user_data/configs/starter_trend_v2_sol_eth_backtest.json`
- `user_data/configs/starter_swing_backtest.json`
- `user_data/configs/bbrsi_naive_backtest.json`
- `user_data/configs/hlhb_backtest.json`
- `user_data/configs/combined_binh_cluc_v5_backtest.json`
- `user_data/configs/combined_binh_cluc_v5_tight_risk_backtest.json`
- `user_data/configs/combined_binh_cluc_v5_tight_risk_majors_backtest.json`
- `user_data/configs/combined_binh_cluc_v5_binh_only_backtest.json`
- `user_data/configs/combined_binh_cluc_v5_cluc_only_backtest.json`
- `user_data/configs/combined_binh_cluc_v5_tight_risk_majors_dryrun_ui.json`

Helper tooling added or changed:
- `scripts/starter-download-data.sh`
- `scripts/starter-backtest.sh`
- `scripts/starter-dryrun-ui.sh`
- `scripts/batch-backtest.sh`
- `scripts/summarize-backtests.py`
- `config_examples/config_starter_dryrun_usdt.json`
- `config_examples/README.starter-dryrun.md`

## Best known benchmark results

### First custom-strategy pass
Timerange target used through this task: `20250103-20260526`

Validated VM-backed results recorded during the work:
- `StarterTrendStrategy`: `-21.27%` on the original broader baseline run
- later comparable batch window result: `-9.57%`, `438` trades, PF `0.55`, DD `10.09%`
- `StarterTrendStrategyV2`: first pass `-8.38%`, then improved to `-4.74%`, `61` trades, PF `0.40`, DD `5.45%`
- `StarterTrendStrategyV2` on `SOL/ETH` only: `-2.70%`, `27` trades, PF `0.36`, DD `2.77%`
- `StarterSwingStrategy`: improved to `+0.15%`, `5` trades, PF `1.26`, DD `0.58%`

Interpretation:
- custom starter variants improved, but none were strong enough
- the swing idea was the first positive one, but sample size was too small

### Public strategy import pass
Imported from public/community strategy repos after research:
- `BBRSINaiveStrategy`
- `hlhb`
- `CombinedBinHAndClucV5`

Rejected before import benchmarking:
- `CryptoFrogHO3A3` (too much legacy/custom machinery for clean first-pass validation)
- `Schism2` (structurally not backtest-clean for this task)

Validated VM-backed results:
- `hlhb` (`4h`): `-2.22%`, `26` trades, PF `0.52`, DD `3.02%`
- `BBRSINaiveStrategy` (`15m`): `-16.30%`, `473` trades, PF `0.64`, DD `16.71%`
- `CombinedBinHAndClucV5` (`5m`): `+0.54%`, `23` trades, PF `1.26`, DD `1.47%`

Interpretation:
- only `CombinedBinHAndClucV5` was worth continuing

### CombinedBinHAndCluc refinement pass
Variants created to isolate what mattered:
- `CombinedBinHAndClucV5TightRisk`
- `CombinedBinHAndClucV5BinHOnly`
- `CombinedBinHAndClucV5ClucOnly`
- majors-only config for `CombinedBinHAndClucV5TightRisk`

Validated VM-backed results:
- `CombinedBinHAndClucV5` baseline (`5m`, `BTC/ETH/BNB/SOL/ADA`): `+0.54%`, `23` trades, PF `1.26`, DD `1.47%`
- `CombinedBinHAndClucV5TightRisk` (`5m`, same 5 majors): `+0.54%`, `27` trades, PF `1.28`, DD `1.38%`
- `CombinedBinHAndClucV5TightRisk` majors-only (`BTC/ETH/BNB/SOL`): `+0.87%`, `20` trades, PF `1.83`, DD `0.73%`
- `CombinedBinHAndClucV5BinHOnly`: `+0.55%`, `19` trades, PF `1.37`, DD `1.02%`
- `CombinedBinHAndClucV5ClucOnly`: `+0.37%`, `12` trades, PF `1.39`, DD `0.85%`

Interpretation:
- tighter risk did not destroy the small edge
- removing `ADA` improved the profile materially
- both entry legs contributed, with the BinH leg looking slightly stronger on this window
- current lead candidate at stop time: `CombinedBinHAndClucV5TightRisk` + `BTC/ETH/BNB/SOL`
- even this best result is still far below the task target

## Exact candidate to resume from

If this task is resumed, start from:
- strategy: `user_data/strategies/CombinedBinHAndClucV5TightRisk.py`
- backtest config: `user_data/configs/combined_binh_cluc_v5_tight_risk_majors_backtest.json`
- optional dry-run config scaffold: `user_data/configs/combined_binh_cluc_v5_tight_risk_majors_dryrun_ui.json`

Rationale:
- best validated PnL so far
- best profit factor of the tested set
- best drawdown profile of the serious candidates
- still not good enough, but the cleanest place to continue

## How to reproduce without the old disposable VM

These steps are enough even if the old VM is gone.

### 1. Clone the forked repo

```bash
git clone https://github.com/ktfh-claw/freqtrade.git
cd freqtrade
git checkout develop
```

If this snapshot lives on a dedicated branch, check out that branch or commit instead.

### 2. Prepare a runnable Freqtrade environment

Use either:
- native `freqtrade` on `PATH`, or
- the repo's Docker setup

The helper scripts already support both. They fail only if neither `freqtrade` nor `docker` exists.

### 3. Download the required market data

For the final lead candidate and public V5-family variants, `5m` candles are required.
For earlier starter and `hlhb` tests, `15m`, `1h`, and `4h` were also used.

Download all historically needed timeframes:

```bash
TIMEFRAMES="5m 15m 1h 4h" TIMERANGE=20250103-20260526 ./scripts/starter-download-data.sh
```

Important:
- several failed runs during the task were caused by missing cached OHLCV after repo syncs
- do not assume `5m` or `4h` data already exists

### 4. Run the comparison batch

To recreate the final useful comparison set:

```bash
TIMERANGE=20250103-20260526 ./scripts/batch-backtest.sh \
  user_data/configs/combined_binh_cluc_v5_backtest.json \
  user_data/configs/combined_binh_cluc_v5_tight_risk_backtest.json \
  user_data/configs/combined_binh_cluc_v5_tight_risk_majors_backtest.json \
  user_data/configs/combined_binh_cluc_v5_binh_only_backtest.json \
  user_data/configs/combined_binh_cluc_v5_cluc_only_backtest.json
```

The batch runner writes normal backtest artifacts to:
- `user_data/backtest_results/`

And then prints a compact summary table via:
- `scripts/summarize-backtests.py`

### 5. Recreate earlier custom-strategy comparisons if needed

```bash
TIMERANGE=20250103-20260526 ./scripts/batch-backtest.sh \
  user_data/configs/starter_backtest.json \
  user_data/configs/starter_trend_v2_backtest.json \
  user_data/configs/starter_trend_v2_sol_eth_backtest.json \
  user_data/configs/starter_swing_backtest.json
```

### 6. Optional dry-run continuation

No candidate was approved for dry-run promotion at stop time.
If you still want to paper trade the best-known candidate later, the scaffold config is:

```bash
CONFIG=user_data/configs/combined_binh_cluc_v5_tight_risk_majors_dryrun_ui.json ./scripts/starter-dryrun-ui.sh
```

That should be treated as a starting point only, not as a validated recommendation.
Replace API/UI secrets before any persistent use.

## Exact strategy ideas already tested or rejected

Tested and kept in repo:
- custom starters
- `hlhb`
- `BBRSINaiveStrategy`
- `CombinedBinHAndClucV5`
- `CombinedBinHAndClucV5TightRisk`
- `CombinedBinHAndClucV5BinHOnly`
- `CombinedBinHAndClucV5ClucOnly`

Considered and explicitly rejected for the first continuation path:
- `CryptoFrogHO3A3`
- `Schism2`
- immediate timeframe jumps of V5 to `15m` / `1h`
- large rewrites / hyperopt-heavy exploration before basic robustness checks

## Practical notes learned the hard way

- Syncing the repo to a disposable VM can wipe local OHLCV caches if done carelessly.
- `hlhb` needs `4h` data.
- `CombinedBinHAndClucV5` family needs `5m` data.
- Local shell validation here was limited to Python compile checks and JSON validation; full runtime validation happened on the disposable VM.
- A later planned refinement pass was not executed because the repo worker path hit a Codex usage limit, not because the strategy line was exhausted.

## Recommendation if resuming later

Resume from the majors-only tight-risk V5 line, not from the older starter strategies.
That is the narrowest path with a real validated edge, even if the edge is still small.
