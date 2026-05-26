from __future__ import annotations

from datetime import datetime

from pandas import DataFrame

import talib.abstract as ta
from technical import qtpylib

from freqtrade.persistence import Trade
from freqtrade.strategy import IStrategy, merge_informative_pair, stoploss_from_absolute


class StarterTrendStrategyV2(IStrategy):
    """
    Conservative 15m trend-following strategy with 1h trend confirmation.

    The goal is to keep the original starter idea, but avoid the eager RSI hard exit
    and manage risk with a looser ATR-aware trailing stop once trades move in favor.
    """

    INTERFACE_VERSION = 3

    can_short: bool = False

    timeframe = "15m"
    informative_timeframe = "1h"
    startup_candle_count: int = 900
    process_only_new_candles = True

    minimal_roi = {
        "0": 0.06,
        "480": 0.025,
        "1440": 0.0,
    }

    stoploss = -0.10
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
            "ema_50_1h": {"color": "blue"},
        },
        "subplots": {
            "Momentum": {
                "rsi": {"color": "purple"},
                "rsi_1h": {"color": "blue"},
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
        dataframe["volume_mean_24"] = dataframe["volume"].rolling(24).mean()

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
        pullback_reclaimed = qtpylib.crossed_above(dataframe["close"], dataframe["ema_20"])

        dataframe.loc[
            (
                (dataframe["volume"] > 0)
                & (dataframe["close"] > dataframe["ema_200"])
                & (dataframe["ema_20"] > dataframe["ema_50"])
                & (dataframe["ema_50"] > dataframe["ema_200"])
                & (dataframe["adx"] > 18)
                & (dataframe["rsi"] > 51)
                & (dataframe["rsi"] < 64)
                & (dataframe["atr_pct"] < 0.045)
                & (dataframe["volume"] > dataframe["volume_mean_24"] * 0.9)
                & (dataframe["close_1h"] > dataframe["ema_200_1h"])
                & (dataframe["close_1h"] > dataframe["ema_50_1h"])
                & (dataframe["ema_50_1h"] > dataframe["ema_200_1h"])
                & (dataframe["ema_50_1h"] > dataframe["ema_50_1h"].shift(2))
                & (dataframe["rsi_1h"] > 55)
                & (dataframe["adx_1h"] > 20)
                & (dataframe["atr_pct_1h"] < 0.06)
                & pullback_reclaimed
            ),
            "enter_long",
        ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        trend_break = (
            qtpylib.crossed_below(dataframe["close"], dataframe["ema_50"])
            & (dataframe["ema_20"] < dataframe["ema_50"])
            & (dataframe["rsi"] < 46)
            & (dataframe["close_1h"] < dataframe["ema_50_1h"])
        )
        local_reversal = (
            qtpylib.crossed_below(dataframe["ema_20"], dataframe["ema_50"])
            & (dataframe["rsi"] < 45)
            & (dataframe["rsi_1h"] < 48)
        )
        exhaustion = (
            (dataframe["rsi"] > 78)
            & qtpylib.crossed_below(dataframe["close"], dataframe["ema_20"])
        )

        dataframe.loc[
            (dataframe["volume"] > 0) & (trend_break | local_reversal | exhaustion),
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

        if current_profit < 0.04:
            return None

        atr_multiple = 3.8
        if current_profit > 0.10:
            atr_multiple = 2.2
        elif current_profit > 0.06:
            atr_multiple = 3.0

        stop_rate = current_rate - (atr * atr_multiple)

        if current_profit > 0.08:
            stop_rate = max(stop_rate, trade.open_rate * 1.01)
        if current_profit > 0.12:
            stop_rate = max(stop_rate, trade.open_rate * 1.035)

        return stoploss_from_absolute(
            stop_rate,
            current_rate=current_rate,
            is_short=trade.is_short,
            leverage=trade.leverage,
        )
