from __future__ import annotations

from datetime import datetime

from pandas import DataFrame

import talib.abstract as ta
from technical import qtpylib

from freqtrade.persistence import Trade
from freqtrade.strategy import IStrategy, merge_informative_pair, stoploss_from_absolute


class StarterSwingStrategy(IStrategy):
    """
    Higher-timeframe swing variant.

    Uses 1h execution with 4h confirmation and enters on 1h range expansion while
    the 4h structure is already bullish.
    """

    INTERFACE_VERSION = 3

    can_short: bool = False

    timeframe = "1h"
    informative_timeframe = "4h"
    startup_candle_count: int = 900
    process_only_new_candles = True

    minimal_roi = {
        "0": 0.10,
        "960": 0.04,
        "3360": 0.0,
    }

    stoploss = -0.12
    trailing_stop = False
    use_custom_stoploss = True

    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    order_types = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": False,
    }

    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    plot_config = {
        "main_plot": {
            "ema_20": {"color": "green"},
            "ema_50": {"color": "orange"},
            "ema_200": {"color": "red"},
            "rolling_high_24": {"color": "blue"},
        },
        "subplots": {
            "Momentum": {
                "rsi": {"color": "purple"},
                "rsi_4h": {"color": "blue"},
                "adx": {"color": "black"},
            },
        },
    }

    def informative_pairs(self):
        if not self.dp:
            return []
        return [(pair, self.informative_timeframe) for pair in self.dp.current_whitelist()]

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["ema_20"] = ta.EMA(dataframe, timeperiod=20)
        dataframe["ema_50"] = ta.EMA(dataframe, timeperiod=50)
        dataframe["ema_200"] = ta.EMA(dataframe, timeperiod=200)
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        dataframe["adx"] = ta.ADX(dataframe, timeperiod=14)
        dataframe["atr"] = ta.ATR(dataframe, timeperiod=14)
        dataframe["atr_pct"] = dataframe["atr"] / dataframe["close"]
        dataframe["volume_mean_20"] = dataframe["volume"].rolling(20).mean()
        dataframe["rolling_high_24"] = dataframe["high"].rolling(24).max().shift(1)
        dataframe["rolling_low_12"] = dataframe["low"].rolling(12).min().shift(1)

        if self.dp:
            informative = self.dp.get_pair_dataframe(
                pair=metadata["pair"], timeframe=self.informative_timeframe
            )
            informative["ema_50"] = ta.EMA(informative, timeperiod=50)
            informative["ema_200"] = ta.EMA(informative, timeperiod=200)
            informative["rsi"] = ta.RSI(informative, timeperiod=14)
            informative["adx"] = ta.ADX(informative, timeperiod=14)
            informative["atr"] = ta.ATR(informative, timeperiod=14)
            informative["atr_pct"] = informative["atr"] / informative["close"]
            dataframe = merge_informative_pair(
                dataframe,
                informative,
                self.timeframe,
                self.informative_timeframe,
                ffill=True,
            )

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        breakout = (
            (dataframe["close"] > (dataframe["rolling_high_24"] + dataframe["atr"] * 0.15))
            & (dataframe["close"].shift(1) <= dataframe["rolling_high_24"].shift(1))
        )

        dataframe.loc[
            (
                (dataframe["volume"] > 0)
                & (dataframe["volume"] > dataframe["volume_mean_20"] * 1.1)
                & (dataframe["close"] > dataframe["ema_20"])
                & (dataframe["ema_20"] > dataframe["ema_50"])
                & (dataframe["close"] > dataframe["ema_50"])
                & (dataframe["ema_50"] > dataframe["ema_200"])
                & (dataframe["rsi"] > 55)
                & (dataframe["rsi"] < 68)
                & (dataframe["adx"] > 20)
                & (dataframe["atr_pct"] < 0.08)
                & (dataframe["close_4h"] > dataframe["ema_200_4h"])
                & (dataframe["close_4h"] > dataframe["ema_50_4h"])
                & (dataframe["ema_50_4h"] > dataframe["ema_200_4h"])
                & (dataframe["ema_50_4h"] > dataframe["ema_50_4h"].shift(2))
                & (dataframe["rsi_4h"] > 58)
                & (dataframe["adx_4h"] > 20)
                & breakout
            ),
            "enter_long",
        ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        support_lost = (
            qtpylib.crossed_below(dataframe["close"], dataframe["ema_20"])
            & (dataframe["rsi"] < 47)
            & (dataframe["close"] < dataframe["rolling_high_24"])
        )
        range_failed = (dataframe["close"] < dataframe["rolling_low_12"]) & (dataframe["rsi"] < 45)
        higher_tf_rollover = (
            (dataframe["close_4h"] < dataframe["ema_50_4h"]) & (dataframe["rsi_4h"] < 50)
        )

        dataframe.loc[
            (dataframe["volume"] > 0) & (support_lost | range_failed | higher_tf_rollover),
            "exit_long",
        ] = 1

        return dataframe

    def custom_stoploss(
        self,
        pair: str,
        trade: Trade,
        current_time: datetime,
        current_rate: float,
        current_profit: float,
        after_fill: bool,
        **kwargs,
    ) -> float | None:
        if not self.dp:
            return None

        dataframe, _ = self.dp.get_analyzed_dataframe(pair=pair, timeframe=self.timeframe)
        if dataframe.empty:
            return None

        last_candle = dataframe.iloc[-1]
        atr = float(last_candle["atr"])
        if atr != atr or atr <= 0:
            return None

        if current_profit < 0.06:
            return None

        atr_multiple = 4.0
        if current_profit > 0.14:
            atr_multiple = 2.4
        elif current_profit > 0.09:
            atr_multiple = 3.0

        stop_rate = current_rate - (atr * atr_multiple)

        if current_profit > 0.10:
            stop_rate = max(stop_rate, trade.open_rate * 1.015)
        if current_profit > 0.16:
            stop_rate = max(stop_rate, trade.open_rate * 1.05)

        return stoploss_from_absolute(
            stop_rate,
            current_rate=current_rate,
            is_short=trade.is_short,
            leverage=trade.leverage,
        )
