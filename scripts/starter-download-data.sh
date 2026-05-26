#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG="${CONFIG:-user_data/configs/starter_backtest.json}"
TIMEFRAMES=(${TIMEFRAMES:-15m 1h 4h})
scope_args=(--days "${DAYS:-180}")

if [[ -n "${TIMERANGE:-}" ]]; then
    scope_args=(--timerange "$TIMERANGE")
fi

if command -v freqtrade >/dev/null 2>&1; then
    exec freqtrade download-data --config "$CONFIG" --timeframes "${TIMEFRAMES[@]}" "${scope_args[@]}" "$@"
fi

if command -v docker >/dev/null 2>&1; then
    exec docker compose run --rm freqtrade download-data --config "$CONFIG" --timeframes "${TIMEFRAMES[@]}" "${scope_args[@]}" "$@"
fi

echo "Neither freqtrade nor docker is available in PATH." >&2
exit 127
