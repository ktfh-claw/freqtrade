from datetime import datetime, timedelta

from freqtrade.persistence import Trade

from CombinedBinHAndClucV5 import CombinedBinHAndClucV5


class CombinedBinHAndClucV5TightRisk(CombinedBinHAndClucV5):
    minimal_roi = {
        "0": 0.012,
    }

    stoploss = -0.08

    exit_profit_offset = 0.002
    ignore_roi_if_entry_signal = False

    trailing_stop_positive = 0.006
    trailing_stop_positive_offset = 0.015

    def custom_stoploss(
        self,
        pair: str,
        trade: Trade,
        current_time: datetime,
        current_rate: float,
        current_profit: float,
        after_fill: bool,
        **kwargs,
    ) -> float:
        if current_profit >= 0.025:
            return 0.01
        if current_profit >= 0.012:
            return 0.015
        if current_profit < 0 and current_time - timedelta(minutes=180) > trade.open_date_utc:
            return 0.02
        return 0.08
