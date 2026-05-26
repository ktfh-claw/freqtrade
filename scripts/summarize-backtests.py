#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path


def collect_result_files(inputs: list[str]) -> list[Path]:
    if not inputs:
        inputs = ["user_data/backtest_results"]

    files: list[Path] = []
    for item in inputs:
        path = Path(item)
        if path.is_dir():
            files.extend(sorted(path.glob("backtest-result*.json")))
            files.extend(sorted(path.glob("backtest-result*.zip")))
        elif path.is_file():
            files.append(path)

    files = [path for path in files if not path.name.endswith(".meta.json")]
    return sorted(set(files), key=lambda path: path.stat().st_mtime)


def load_result(path: Path) -> dict:
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.endswith(".json") or name.endswith(".meta.json"):
                    continue
                payload = json.loads(archive.read(name))
                if isinstance(payload, dict) and "strategy" in payload:
                    return payload
        raise ValueError(f"No backtest result json found in {path}")

    return json.loads(path.read_text())


def fmt_pct(value: float | int | None) -> str:
    if value is None:
        return "-"
    return f"{float(value) * 100:.2f}%"


def fmt_float(value: float | int | None, digits: int = 2) -> str:
    if value is None:
        return "-"
    return f"{float(value):.{digits}f}"


def rows_from_result(path: Path, payload: dict) -> list[list[str]]:
    rows: list[list[str]] = []
    strategies = payload.get("strategy", {})
    for strategy_name, stats in strategies.items():
        trades = int(stats.get("total_trades", 0) or 0)
        wins = int(stats.get("wins", 0) or 0)
        winrate = (wins / trades) if trades else 0.0
        rows.append(
            [
                path.name,
                strategy_name,
                str(stats.get("timeframe", "-")),
                str(trades),
                f"{winrate * 100:.1f}%",
                fmt_pct(stats.get("profit_total")),
                fmt_float(stats.get("profit_total_abs")),
                fmt_float(stats.get("profit_factor")),
                fmt_pct(stats.get("max_drawdown_account")),
                str(stats.get("backtest_start", "-")),
                str(stats.get("backtest_end", "-")),
            ]
        )
    return rows


def render_table(rows: list[list[str]]) -> str:
    headers = [
        "result",
        "strategy",
        "tf",
        "trades",
        "win",
        "pnl%",
        "pnl_abs",
        "pf",
        "dd",
        "start",
        "end",
    ]
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    lines = [
        "  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)),
        "  ".join("-" * widths[index] for index in range(len(headers))),
    ]
    for row in rows:
        lines.append("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)))
    return "\n".join(lines)


def main() -> int:
    files = collect_result_files(sys.argv[1:])
    if not files:
        print("No backtest result files found.", file=sys.stderr)
        return 1

    rows: list[list[str]] = []
    for path in files:
        rows.extend(rows_from_result(path, load_result(path)))

    print(render_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
