#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG="${CONFIG:-user_data/configs/starter_dryrun_ui.json}"

if command -v freqtrade >/dev/null 2>&1; then
    exec freqtrade trade --config "$CONFIG" "$@"
fi

if command -v docker >/dev/null 2>&1; then
    exec docker compose run --rm -p 127.0.0.1:8080:8080 freqtrade trade --config "$CONFIG" "$@"
fi

echo "Neither freqtrade nor docker is available in PATH." >&2
exit 127
