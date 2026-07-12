import pandas as pd
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.trend import (
    ADXIndicator,
    EMAIndicator,
    MACD,
    SMAIndicator,
)
from ta.volatility import AverageTrueRange, BollingerBands


def _prep(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d.columns = [c.lower() for c in d.columns]
    return d


def calculate_indicators(df: pd.DataFrame) -> dict:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    volume = d.get("volume")
    last = {}

    def tail(series):
        if series.empty:
            return None
        valid = series.dropna()
        return float(valid.iloc[-1]) if not valid.empty else None

    if len(close) >= 20:
        last["sma_20"] = tail(SMAIndicator(close, window=20).sma_indicator())
    if len(close) >= 50:
        last["sma_50"] = tail(SMAIndicator(close, window=50).sma_indicator())
    if len(close) >= 200:
        last["sma_200"] = tail(SMAIndicator(close, window=200).sma_indicator())
    if len(close) >= 9:
        last["ema_9"] = tail(EMAIndicator(close, window=9).ema_indicator())
    if len(close) >= 21:
        last["ema_21"] = tail(EMAIndicator(close, window=21).ema_indicator())
    if len(close) >= 50:
        last["ema_50"] = tail(EMAIndicator(close, window=50).ema_indicator())
    if len(close) >= 14:
        last["rsi_14"] = tail(RSIIndicator(close, window=14).rsi())
        last["atr_14"] = tail(
            AverageTrueRange(high, low, close, window=14).average_true_range()
        )
        adx = ADXIndicator(high, low, close, window=14)
        last["adx_14"] = tail(adx.adx())
    if len(close) >= 26:
        macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
        last["macd"] = tail(macd.macd())
    if len(close) >= 34:
        last["macd_signal"] = tail(macd.macd_signal())
        last["macd_histogram"] = tail(macd.macd_diff())
    if len(close) >= 20:
        bb = BollingerBands(close, window=20, window_dev=2)
        last["bb_upper"] = tail(bb.bollinger_hband())
        last["bb_middle"] = tail(bb.bollinger_mavg())
        last["bb_lower"] = tail(bb.bollinger_lband())

    return last


def get_indicator_series(df: pd.DataFrame) -> pd.DataFrame:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    out = pd.DataFrame(index=df.index)
    if len(close) >= 20:
        out["sma_20"] = SMAIndicator(close, window=20).sma_indicator()
        out["bb_upper"] = BollingerBands(close, window=20).bollinger_hband()
        out["bb_lower"] = BollingerBands(close, window=20).bollinger_lband()
    if len(close) >= 50:
        out["sma_50"] = SMAIndicator(close, window=50).sma_indicator()
    if len(close) >= 9:
        out["ema_9"] = EMAIndicator(close, window=9).ema_indicator()
    if len(close) >= 21:
        out["ema_21"] = EMAIndicator(close, window=21).ema_indicator()
    if len(close) >= 14:
        out["rsi_14"] = RSIIndicator(close, window=14).rsi()
        out["atr_14"] = AverageTrueRange(high, low, close, window=14).average_true_range()
        out["adx_14"] = ADXIndicator(high, low, close, window=14).adx()
    if len(close) >= 26:
        macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
        out["macd"] = macd.macd()
        out["macd_signal"] = macd.macd_signal()
    return out
