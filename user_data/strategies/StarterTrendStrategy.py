from pandas import DataFrame

import talib.abstract as ta
from technical import qtpylib

from freqtrade.strategy import IStrategy


class StarterTrendStrategy(IStrategy):
    """
    A conservative long-only starter strategy for dry-run use.

    It trades pullbacks inside an established uptrend and exits when momentum fades
    or price loses its medium-term trend support.
    """

    INTERFACE_VERSION = 3

    can_short: bool = False

    timeframe = "15m"
    startup_candle_count: int = 240
    process_only_new_candles = True

    minimal_roi = {
        "0": 0.03,
        "240": 0.015,
        "720": 0.0,
    }

    stoploss = -0.08
    trailing_stop = False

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
        },
        "subplots": {
            "Momentum": {
                "rsi": {"color": "blue"},
                "adx": {"color": "purple"},
            },
        },
    }

    def informative_pairs(self):
        return []

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["ema_20"] = ta.EMA(dataframe, timeperiod=20)
        dataframe["ema_50"] = ta.EMA(dataframe, timeperiod=50)
        dataframe["ema_200"] = ta.EMA(dataframe, timeperiod=200)
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        dataframe["adx"] = ta.ADX(dataframe, timeperiod=14)
        dataframe["atr"] = ta.ATR(dataframe, timeperiod=14)
        dataframe["atr_pct"] = dataframe["atr"] / dataframe["close"]

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        pullback_reclaimed = qtpylib.crossed_above(dataframe["close"], dataframe["ema_20"])

        dataframe.loc[
            (
                (dataframe["volume"] > 0)
                & (dataframe["close"] > dataframe["ema_200"])
                & (dataframe["ema_20"] > dataframe["ema_50"])
                & (dataframe["ema_50"] > dataframe["ema_200"])
                & (dataframe["adx"] > 20)
                & (dataframe["rsi"] > 52)
                & (dataframe["rsi"] < 68)
                & (dataframe["atr_pct"] < 0.05)
                & pullback_reclaimed
            ),
            "enter_long",
        ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe["volume"] > 0)
                & (
                    (qtpylib.crossed_below(dataframe["close"], dataframe["ema_50"]))
                    | (qtpylib.crossed_below(dataframe["rsi"], 45))
                    | ((dataframe["rsi"] > 72) & (dataframe["close"] < dataframe["ema_20"]))
                )
            ),
            "exit_long",
        ] = 1

        return dataframe
