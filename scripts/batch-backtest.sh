#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DEFAULT_CONFIGS=(
    "user_data/configs/starter_backtest.json"
    "user_data/configs/starter_trend_v2_backtest.json"
    "user_data/configs/starter_trend_v2_sol_eth_backtest.json"
    "user_data/configs/starter_swing_backtest.json"
    "user_data/configs/bbrsi_naive_backtest.json"
    "user_data/configs/hlhb_backtest.json"
    "user_data/configs/combined_binh_cluc_v5_backtest.json"
    "user_data/configs/combined_binh_cluc_v5_tight_risk_backtest.json"
    "user_data/configs/combined_binh_cluc_v5_tight_risk_majors_backtest.json"
    "user_data/configs/combined_binh_cluc_v5_binh_only_backtest.json"
    "user_data/configs/combined_binh_cluc_v5_cluc_only_backtest.json"
)

timerange_args=()
if [[ -n "${TIMERANGE:-}" ]]; then
    timerange_args=(--timerange "$TIMERANGE")
fi

extra_args=()
if [[ -n "${BACKTEST_ARGS:-}" ]]; then
    read -r -a extra_args <<< "${BACKTEST_ARGS}"
fi

if [[ $# -gt 0 ]]; then
    CONFIG_LIST=("$@")
elif [[ -n "${CONFIGS:-}" ]]; then
    read -r -a CONFIG_LIST <<< "${CONFIGS}"
else
    CONFIG_LIST=("${DEFAULT_CONFIGS[@]}")
fi

if command -v freqtrade >/dev/null 2>&1; then
    RUNNER=(freqtrade backtesting)
elif command -v docker >/dev/null 2>&1; then
    RUNNER=(docker compose run --rm freqtrade backtesting)
else
    echo "Neither freqtrade nor docker is available in PATH." >&2
    exit 127
fi

for config in "${CONFIG_LIST[@]}"; do
    echo "==> Running backtest for ${config}"
    "${RUNNER[@]}" \
        --config "$config" \
        --export trades \
        --backtest-directory user_data/backtest_results \
        "${timerange_args[@]}" \
        "${extra_args[@]}"
done

python3 scripts/summarize-backtests.py user_data/backtest_results
