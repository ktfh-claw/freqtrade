from pandas import DataFrame

from CombinedBinHAndClucV5 import CombinedBinHAndClucV5


class CombinedBinHAndClucV5ClucOnly(CombinedBinHAndClucV5):
    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                dataframe["close"].lt(dataframe["ema_slow"])
                & dataframe["close"].lt(0.985 * dataframe["bb_lowerband"])
                & dataframe["volume"].lt(dataframe["volume_mean_slow"].shift(1) * 20)
                & dataframe["volume"].gt(0)
            ),
            "enter_long",
        ] = 1

        return dataframe
