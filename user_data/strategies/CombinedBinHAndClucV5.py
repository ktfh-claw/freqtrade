from datetime import datetime, timedelta

from pandas import DataFrame

import talib.abstract as ta
from technical import qtpylib

from freqtrade.persistence import Trade
from freqtrade.strategy import IStrategy


class CombinedBinHAndClucV5(IStrategy):
    INTERFACE_VERSION = 3

    can_short: bool = False

    minimal_roi = {
        "0": 0.018,
    }

    stoploss = -0.99
    timeframe = "5m"

    use_exit_signal = True
    exit_profit_only = True
    exit_profit_offset = 0.001
    ignore_roi_if_entry_signal = True

    trailing_stop = True
    trailing_only_offset_is_reached = True
    trailing_stop_positive = 0.01
    trailing_stop_positive_offset = 0.025

    use_custom_stoploss = True
    process_only_new_candles = False
    startup_candle_count: int = 50

    order_types = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": False,
    }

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
        if current_profit < 0 and current_time - timedelta(minutes=300) > trade.open_date_utc:
            return 0.01
        return 0.99

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        bb_40 = qtpylib.bollinger_bands(dataframe["close"], window=40, stds=2)
        dataframe["lower"] = bb_40["lower"]
        dataframe["mid"] = bb_40["mid"]
        dataframe["bbdelta"] = (bb_40["mid"] - dataframe["lower"]).abs()
        dataframe["closedelta"] = (dataframe["close"] - dataframe["close"].shift()).abs()
        dataframe["tail"] = (dataframe["close"] - dataframe["low"]).abs()

        bollinger = qtpylib.bollinger_bands(qtpylib.typical_price(dataframe), window=20, stds=2)
        dataframe["bb_lowerband"] = bollinger["lower"]
        dataframe["bb_middleband"] = bollinger["mid"]
        dataframe["bb_upperband"] = bollinger["upper"]
        dataframe["ema_slow"] = ta.EMA(dataframe, timeperiod=50)
        dataframe["volume_mean_slow"] = dataframe["volume"].rolling(window=30).mean()

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (
                    dataframe["lower"].shift().gt(0)
                    & dataframe["bbdelta"].gt(dataframe["close"] * 0.008)
                    & dataframe["closedelta"].gt(dataframe["close"] * 0.0175)
                    & dataframe["tail"].lt(dataframe["bbdelta"] * 0.25)
                    & dataframe["close"].lt(dataframe["lower"].shift())
                    & dataframe["close"].le(dataframe["close"].shift())
                    & dataframe["volume"].gt(0)
                )
                | (
                    dataframe["close"].lt(dataframe["ema_slow"])
                    & dataframe["close"].lt(0.985 * dataframe["bb_lowerband"])
                    & dataframe["volume"].lt(dataframe["volume_mean_slow"].shift(1) * 20)
                    & dataframe["volume"].gt(0)
                )
            ),
            "enter_long",
        ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                dataframe["close"].gt(dataframe["bb_upperband"])
                & dataframe["close"].shift(1).gt(dataframe["bb_upperband"].shift(1))
                & dataframe["volume"].gt(0)
            ),
            "exit_long",
        ] = 1

        return dataframe
