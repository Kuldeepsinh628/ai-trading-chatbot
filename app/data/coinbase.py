import json
import time
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import requests

from app.config import settings
from .base import DataProvider
from .yfinance import YFinanceProvider


_GRANULARITY = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "1h": 3600,
    "6h": 21600,
    "1d": 86400,
}


def _product_id(symbol: str) -> str:
    s = symbol.strip().upper()
    if "-" in s:
        return s
    if s.endswith("USD"):
        return f"{s[:-3]}-USD"
    if s.endswith("USDT"):
        return f"{s[:-4]}-USD"
    return f"{s}-USD"


def _parse_period(period: str) -> timedelta:
    p = period.lower()
    if p.endswith("d"):
        return timedelta(days=int(p[:-1]) if p[:-1] else 1)
    if p.endswith("h"):
        return timedelta(hours=int(p[:-1]) if p[:-1] else 1)
    if p.endswith("m"):
        return timedelta(minutes=int(p[:-1]) if p[:-1] else 1)
    mapping = {
        "1d": timedelta(days=1),
        "5d": timedelta(days=5),
        "1mo": timedelta(days=30),
        "3mo": timedelta(days=90),
        "6mo": timedelta(days=180),
        "1y": timedelta(days=365),
        "2y": timedelta(days=730),
        "5y": timedelta(days=1825),
    }
    return mapping.get(period, timedelta(days=30))


def _normalize_candles(raw: list, granularity: int) -> pd.DataFrame:
    rows = []
    for c in sorted(raw, key=lambda x: x[0]):
        t, low, high, open_, close, volume = c
        rows.append(
            {
                "time": int(t),
                "open": float(open_),
                "high": float(high),
                "low": float(low),
                "close": float(close),
                "volume": float(volume),
            }
        )
    df = pd.DataFrame(rows)
    df["datetime"] = pd.to_datetime(df["time"], unit="s", utc=True)
    df.set_index("datetime", inplace=True)
    df = df[["open", "high", "low", "close", "volume"]]
    df.columns = ["Open", "High", "Low", "Close", "Volume"]
    return df


class CoinbaseProvider(DataProvider):
    name = "coinbase"

    def __init__(self):
        self._fallback = YFinanceProvider()

    def _get(self, path: str) -> dict:
        url = f"{settings.COINBASE_REST_URL}{path}"
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        return r.json()

    def _yf_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        return self._fallback.fetch_ohlcv(symbol, interval, period)

    def _yf_quote(self, symbol: str) -> dict:
        q = self._fallback.fetch_quote(symbol)
        q["symbol"] = symbol.upper()
        return q

    def fetch_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        product = _product_id(symbol)
        interval = (interval or "1d").lower()
        period = (period or "1mo").lower()
        granularity = _GRANULARITY.get(interval, 86400)
        duration = _parse_period(period)
        end = datetime.utcnow()
        max_lookback = timedelta(seconds=granularity * 300)
        requested_start = end - duration
        start = max(requested_start, end - max_lookback)
        url = f"/products/{product}/candles"
        params = {
            "granularity": granularity,
            "start": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        try:
            r = requests.get(f"{settings.COINBASE_REST_URL}{url}", params=params, timeout=20)
            r.raise_for_status()
            data = r.json()
            if not data:
                raise ValueError(f"No data from Coinbase for {product}")
            return _normalize_candles(data, granularity)
        except requests.exceptions.RequestException:
            return self._yf_ohlcv(symbol, interval, period)

    def fetch_quote(self, symbol: str) -> dict:
        product = _product_id(symbol)
        try:
            data = self._get(f"/products/{product}/stats")
        except requests.exceptions.RequestException:
            return self._yf_quote(symbol)
        price = float(data["last"])
        open_ = float(data.get("open", price) or price)
        change = price - open_
        return {
            "symbol": product,
            "price": price,
            "open": open_,
            "high": float(data.get("high", price) or price),
            "low": float(data.get("low", price) or price),
            "previous_close": open_,
            "change": change,
            "change_pct": (change / open_ * 100) if open_ else 0.0,
            "volume": float(data.get("volume", 0) or 0),
            "timestamp": pd.Timestamp.utcnow().isoformat(),
        }

    def search(self, query: str) -> list[dict]:
        query = query.strip().upper()
        if not query:
            return []
        try:
            products = self._get("/products")
            matches = [
                {
                    "symbol": p["id"],
                    "name": p["display_name"],
                    "type": "CRYPTO",
                    "exchange": "Coinbase",
                }
                for p in products
                if p["id"].startswith(query) or p["base_currency"] == query
            ]
            return matches[:10]
        except Exception:
            return []
