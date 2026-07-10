import pandas as pd
from ta.trend import ADXIndicator, EMAIndicator, MACD, SMAIndicator
from ta.volatility import AverageTrueRange, BollingerBands

from .candlestick import detect_patterns
from .indicators import _prep


def _normalize(value: float, min_val: float, max_val: float) -> float:
    if max_val == min_val:
        return 50.0
    return min(100.0, max(0.0, (value - min_val) / (max_val - min_val) * 100.0))


def _score_trend(df: pd.DataFrame) -> float:
    d = _prep(df)
    close = d["close"]
    if len(close) < 21:
        return 50.0
    ema9 = EMAIndicator(close, window=9).ema_indicator()
    ema21 = EMAIndicator(close, window=21).ema_indicator()
    ema50 = EMAIndicator(close, window=50).ema_indicator() if len(close) >= 50 else ema21
    adx = ADXIndicator(d["high"], d["low"], close, window=14).adx()
    score = 50.0
    if close.iloc[-1] > ema9.iloc[-1] > ema21.iloc[-1]:
        score += 20
    if ema9.iloc[-1] > ema21.iloc[-1] > ema50.iloc[-1]:
        score += 20
    if close.iloc[-1] > ema21.iloc[-1]:
        score += 10
    adx_val = adx.iloc[-1]
    if not pd.isna(adx_val):
        score += min(20.0, adx_val / 2.0)
    return _normalize(score, 0, 100)


def _score_momentum(df: pd.DataFrame) -> float:
    d = _prep(df)
    close = d["close"]
    if len(close) < 14:
        return 50.0
    from ta.momentum import RSIIndicator

    rsi = RSIIndicator(close, window=14).rsi().iloc[-1]
    macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
    hist = macd.macd_diff().iloc[-1]
    score = 50.0
    if not pd.isna(rsi):
        if rsi > 50:
            score += (rsi - 50)
        else:
            score -= (50 - rsi)
    if not pd.isna(hist):
        score += 15 if hist > 0 else -15
    return _normalize(score, 0, 100)


def _score_breakout(df: pd.DataFrame) -> float:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    volume = d.get("volume")
    if len(close) < 20:
        return 50.0
    highest20 = high.rolling(20).max().iloc[-1]
    lowest20 = d["low"].rolling(20).min().iloc[-1]
    score = 50.0
    if close.iloc[-1] >= highest20 * 0.99:
        score += 25
    if close.iloc[-1] > close.rolling(20).mean().iloc[-1] * 1.02:
        score += 15
    if volume is not None and len(volume) >= 20:
        if volume.iloc[-1] > volume.rolling(20).mean().iloc[-1] * 1.3:
            score += 10
    if close.iloc[-1] > close.shift(1).iloc[-1]:
        score += 5
    range_pct = (highest20 - lowest20) / lowest20 if lowest20 else 0
    if range_pct < 0.05:
        score += 10
    return _normalize(score, 0, 100)


def _score_growth(info: dict | None) -> float:
    if not info:
        return 50.0
    score = 50.0
    eg = info.get("earningsGrowth")
    if eg is not None and not pd.isna(eg):
        score += min(25, max(-25, eg * 100))
    rg = info.get("revenueGrowth")
    if rg is not None and not pd.isna(rg):
        score += min(15, max(-15, rg * 100))
    roe = info.get("returnOnEquity")
    if roe is not None and not pd.isna(roe):
        score += min(10, max(-10, roe * 100))
    pe = info.get("trailingPE")
    if pe is not None and pe > 0 and not pd.isna(pe):
        score += min(10, max(-10, (20 - pe) / 2))
    return _normalize(score, 0, 100)


def _score_risk(df: pd.DataFrame) -> float:
    d = _prep(df)
    close = d["close"]
    if len(close) < 14:
        return 50.0
    atr = AverageTrueRange(d["high"], d["low"], close, window=14).average_true_range().iloc[-1]
    if pd.isna(atr) or close.iloc[-1] == 0:
        return 50.0
    vol = atr / close.iloc[-1]
    if vol < 0.01:
        return 80.0
    if vol < 0.02:
        return 65.0
    if vol < 0.03:
        return 50.0
    if vol < 0.05:
        return 35.0
    return 20.0


def _recommendation(composite: float, patterns: dict) -> str:
    last = patterns.get("last", [])
    bullish = patterns.get("bullish_count", 0)
    bearish = patterns.get("bearish_count", 0)
    if composite > 80 and bullish >= bearish:
        return "STRONG_BUY"
    if composite > 60 and bullish >= bearish:
        return "BUY"
    if composite < 35 or bearish > bullish:
        return "SELL"
    if composite < 25:
        return "STRONG_SELL"
    return "HOLD"


def score_symbol(df: pd.DataFrame, info: dict | None = None, sentiment: float = 0.0) -> dict:
    patterns = detect_patterns(df)
    trend = _score_trend(df)
    momentum = _score_momentum(df)
    breakout = _score_breakout(df)
    growth = _score_growth(info)
    risk = _score_risk(df)
    sentiment_score = _normalize((sentiment + 1) * 50, 0, 100)
    composite = (
        trend * 0.25
        + momentum * 0.15
        + breakout * 0.20
        + growth * 0.15
        + risk * 0.15
        + sentiment_score * 0.10
    )
    return {
        "trend_score": round(trend, 1),
        "momentum_score": round(momentum, 1),
        "breakout_score": round(breakout, 1),
        "growth_score": round(growth, 1),
        "risk_score": round(risk, 1),
        "sentiment_score": round(sentiment_score, 1),
        "composite_score": round(composite, 1),
        "recommendation": _recommendation(composite, patterns),
    }
