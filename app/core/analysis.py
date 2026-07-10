import math
import warnings
from datetime import datetime

import pandas as pd
import yfinance as yf

from app.data.factory import get_provider

from .candlestick import detect_patterns
from .future import advanced_analysis
from .indicators import calculate_indicators
from .regime import detect_regime
from .scoring import score_symbol
from .sentiment import aggregate_sentiment, analyze_news

warnings.filterwarnings("ignore")


def _fetch_info(symbol: str) -> dict | None:
    try:
        info = yf.Ticker(symbol).info or {}
        cleaned = {}
        for k, v in info.items():
            if v is None:
                continue
            if isinstance(v, float):
                if not math.isfinite(v):
                    continue
            cleaned[k] = v
        return cleaned
    except Exception:
        return None


def _last_timestamp(df: pd.DataFrame) -> str:
    return pd.to_datetime(df.index[-1]).isoformat() if not df.empty else datetime.utcnow().isoformat()


def analyze_symbol(symbol: str, provider: str = "yfinance", interval: str = "1d", period: str = "3mo") -> dict:
    prov = get_provider(provider)
    df = prov.fetch_ohlcv(symbol, interval, period)
    quote = prov.fetch_quote(symbol)
    indicators = calculate_indicators(df)
    patterns = detect_patterns(df)
    regime = detect_regime(df)
    info = _fetch_info(symbol) if provider == "yfinance" else None
    sentiment = aggregate_sentiment(symbol)
    news = analyze_news(symbol)
    score = score_symbol(df, info, sentiment)
    advanced = advanced_analysis(df)
    return {
        "symbol": symbol.upper(),
        "provider": provider,
        "price": quote["price"],
        "change": quote.get("change"),
        "change_pct": quote.get("change_pct"),
        "timestamp": _last_timestamp(df),
        "indicators": indicators,
        "patterns": patterns,
        "regime": regime,
        "score": score,
        "advanced": advanced,
        "news": news,
    }


def df_to_ohlcv(df: pd.DataFrame, symbol: str, provider: str, interval: str, period: str) -> dict:
    rows = []
    for idx, row in df.iterrows():
        ts = pd.to_datetime(idx)
        if ts.tzinfo is not None:
            ts = ts.tz_convert("UTC").tz_localize(None)
        rows.append(
            {
                "time": int(ts.timestamp()),
                "open": round(float(row["Open"]), 6),
                "high": round(float(row["High"]), 6),
                "low": round(float(row["Low"]), 6),
                "close": round(float(row["Close"]), 6),
                "volume": round(float(row["Volume"]), 2),
            }
        )
    return {
        "symbol": symbol.upper(),
        "provider": provider,
        "interval": interval,
        "period": period,
        "data": rows,
    }


def get_ohlcv(symbol: str, provider: str, interval: str, period: str) -> dict:
    prov = get_provider(provider)
    df = prov.fetch_ohlcv(symbol, interval, period)
    return df_to_ohlcv(df, symbol, provider, interval, period)
