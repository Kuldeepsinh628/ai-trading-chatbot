import pandas as pd
from ta.trend import ADXIndicator, EMAIndicator
from ta.volatility import AverageTrueRange, BollingerBands


def _prep(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d.columns = [c.lower() for c in d.columns]
    return d


def detect_regime(df: pd.DataFrame) -> dict:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]

    if len(close) < 20:
        return {
            "regime": "insufficient_data",
            "description": "Not enough bars to determine regime.",
            "volatility_regime": "unknown",
            "trend_strength": 0.0,
        }

    adx = ADXIndicator(high, low, close, window=14).adx().iloc[-1]
    ema20 = EMAIndicator(close, window=20).ema_indicator().iloc[-1]
    ema50 = EMAIndicator(close, window=50).ema_indicator().iloc[-1] if len(close) >= 50 else ema20
    atr = AverageTrueRange(high, low, close, window=14).average_true_range().iloc[-1]
    bb = BollingerBands(close, window=20, window_dev=2)
    upper = bb.bollinger_hband().iloc[-1]
    lower = bb.bollinger_lband().iloc[-1]
    price = close.iloc[-1]

    adx = 0.0 if pd.isna(adx) else float(adx)
    trend_strength = min(100.0, adx * 2.5)

    if pd.isna(ema20) or pd.isna(ema50):
        return {
            "regime": "insufficient_data",
            "description": "Not enough bars to determine regime.",
            "volatility_regime": "unknown",
            "trend_strength": trend_strength,
        }

    if adx > 25:
        if price > ema20 and ema20 > ema50:
            regime = "bullish_trending"
            description = "Strong uptrend with rising moving averages."
        elif price < ema20 and ema20 < ema50:
            regime = "bearish_trending"
            description = "Strong downtrend with falling moving averages."
        elif price > ema20:
            regime = "bullish_trending"
            description = "Price above the EMA with above-average trend strength."
        else:
            regime = "bearish_trending"
            description = "Price below the EMA with above-average trend strength."
    elif adx < 15:
        regime = "choppy"
        description = "Low directional strength; range-bound or noisy."
    else:
        if abs(price - ema20) / ema20 < 0.01:
            regime = "range_bound"
            description = "Price near the EMA in a balanced range."
        elif price > ema20:
            regime = "weak_bullish"
            description = "Price above the EMA but trend strength is moderate."
        else:
            regime = "weak_bearish"
            description = "Price below the EMA but trend strength is moderate."

    if pd.isna(atr) or pd.isna(upper) or pd.isna(lower):
        volatility = "unknown"
    else:
        bb_width = (upper - lower) / price
        if atr / price > 0.03 or bb_width > 0.08:
            volatility = "high"
        elif atr / price > 0.01 or bb_width > 0.03:
            volatility = "normal"
        else:
            volatility = "low"

    return {
        "regime": regime,
        "description": description,
        "volatility_regime": volatility,
        "trend_strength": round(trend_strength, 2),
    }
