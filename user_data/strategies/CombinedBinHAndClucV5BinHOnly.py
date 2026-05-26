from pandas import DataFrame

from CombinedBinHAndClucV5 import CombinedBinHAndClucV5


class CombinedBinHAndClucV5BinHOnly(CombinedBinHAndClucV5):
    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                dataframe["lower"].shift().gt(0)
                & dataframe["bbdelta"].gt(dataframe["close"] * 0.008)
                & dataframe["closedelta"].gt(dataframe["close"] * 0.0175)
                & dataframe["tail"].lt(dataframe["bbdelta"] * 0.25)
                & dataframe["close"].lt(dataframe["lower"].shift())
                & dataframe["close"].le(dataframe["close"].shift())
                & dataframe["volume"].gt(0)
            ),
            "enter_long",
        ] = 1

        return dataframe
