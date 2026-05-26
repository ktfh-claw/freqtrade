#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG="${CONFIG:-user_data/configs/starter_backtest.json}"
timerange_args=()

if [[ -n "${TIMERANGE:-}" ]]; then
    timerange_args=(--timerange "$TIMERANGE")
fi

if command -v freqtrade >/dev/null 2>&1; then
    exec freqtrade backtesting --config "$CONFIG" --export trades --backtest-directory user_data/backtest_results "${timerange_args[@]}" "$@"
fi

if command -v docker >/dev/null 2>&1; then
    exec docker compose run --rm freqtrade backtesting --config "$CONFIG" --export trades --backtest-directory user_data/backtest_results "${timerange_args[@]}" "$@"
fi

echo "Neither freqtrade nor docker is available in PATH." >&2
exit 127
