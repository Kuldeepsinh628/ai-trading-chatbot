import os
import warnings
from datetime import datetime, timedelta

import pandas as pd
import upstox_client

from .base import DataProvider
from .yfinance import YFinanceProvider

warnings.filterwarnings("ignore")

_INTERVAL_MAP = {
    "1m": "1minute",
    "30m": "30minute",
    "1h": "30minute",
    "1d": "day",
    "1wk": "week",
    "1mo": "month",
    "3mo": "month",
}


class UpstoxProvider(DataProvider):
    name = "upstox"

    def __init__(self):
        self._access_token = os.getenv("UPSTOX_ACCESS_TOKEN")
        self._api_client = None
        self._history_api = None
        self._quote_api = None
        self._instruments_api = None
        self._fallback = YFinanceProvider()
        self._login_error = None

    def _yf_symbol(self, symbol: str) -> str:
        s = symbol.strip().upper()
        if "." in s or s.endswith("USD") or s.endswith("USDT"):
            return s
        if s.startswith("NSE_EQ|") or s.startswith("BSE_EQ|"):
            s = s.split("|")[-1]
        if s.startswith("NSE:") or s.startswith("BSE:"):
            s = s[4:]
        return f"{s}.NS"

    def _ensure_client(self) -> bool:
        if self._api_client is not None:
            return True
        if not self._access_token:
            self._login_error = (
                "Upstox credentials not configured. Set UPSTOX_ACCESS_TOKEN."
            )
            return False
        try:
            config = upstox_client.Configuration()
            config.access_token = self._access_token
            self._api_client = upstox_client.ApiClient(config)
            self._history_api = upstox_client.HistoryApi(self._api_client)
            self._quote_api = upstox_client.MarketQuoteApi(self._api_client)
            self._instruments_api = upstox_client.InstrumentsApi(self._api_client)
            return True
        except Exception as e:
            self._login_error = f"Upstox client init failed: {e}"
            return False

    def _resolve_instrument(self, symbol: str) -> str:
        if not self._api_client:
            return None
        s = symbol.strip().upper()
        if s.startswith("NSE_EQ|") or s.startswith("BSE_EQ|"):
            return s

        q = s.split("|")[-1].split(":")[-1]
        for exchange, segment in [("NSE", "NSE_EQ"), ("BSE", "BSE_EQ")]:
            try:
                resp = self._instruments_api.search_instrument(
                    q,
                    exchanges=exchange,
                    segments=segment,
                    instrument_types="EQ",
                    async_req=False,
                )
                d = resp.to_dict()
                data = d.get("data") if isinstance(d, dict) else d
                if isinstance(data, list) and data:
                    item = data[0]
                    if isinstance(item, dict):
                        return item.get("instrument_key")
                    return item
                if isinstance(data, dict) and data:
                    # handle single object
                    return data.get("instrument_key")
            except Exception:
                continue
        raise ValueError(f"Upstox instrument not found: {symbol}")

    def _map_interval(self, interval: str) -> str:
        interval = (interval or "1d").lower()
        if interval not in _INTERVAL_MAP:
            raise ValueError(f"Unsupported Upstox interval: {interval}")
        return _INTERVAL_MAP[interval]

    def _dates(self, period: str) -> tuple[str, str]:
        p = period.lower()
        now = datetime.utcnow()
        if p.endswith("d"):
            days = int(p[:-1]) if p[:-1] else 1
            start = now - timedelta(days=days)
        elif p.endswith("mo"):
            months = int(p[:-2]) if p[:-2] else 1
            start = now - timedelta(days=months * 30)
        elif p.endswith("y"):
            years = int(p[:-1]) if p[:-1] else 1
            start = now - timedelta(days=years * 365)
        else:
            start = now - timedelta(days=30)
        end = now
        return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    def _yf_fallback(self, symbol: str, method: str, *args, **kwargs):
        """Try yfinance with the original symbol, then .NS if it fails."""
        for sym in [symbol, self._yf_symbol(symbol)]:
            try:
                if method == "ohlcv":
                    return self._fallback.fetch_ohlcv(sym, *args, **kwargs)
                if method == "quote":
                    q = self._fallback.fetch_quote(sym)
                    q["symbol"] = symbol.upper()
                    return q
                if method == "search":
                    res = self._fallback.search(sym)
                    if res:
                        return res
            except Exception:
                continue
        raise ValueError(f"No data for {symbol} via fallback")

    def fetch_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        if not self._ensure_client():
            return self._yf_fallback(symbol, "ohlcv", interval, period)

        instrument_key = self._resolve_instrument(symbol)
        if not instrument_key:
            raise ValueError(f"Could not resolve Upstox instrument: {symbol}")

        to_date, from_date = self._dates(period)
        try:
            resp = self._history_api.get_historical_candle_data1(
                instrument_key=instrument_key,
                interval=self._map_interval(interval),
                to_date=to_date,
                from_date=from_date,
                api_version="2.0",
                async_req=False,
            )
            d = resp.to_dict()
            data = d.get("data", {}) if isinstance(d, dict) else {}
            candles = data.get("candles", []) if isinstance(data, dict) else []
            if not candles:
                raise ValueError(f"No Upstox candles for {symbol}")
            rows = []
            for c in candles:
                ts, o, h, l, close, vol, _oi = c
                rows.append(
                    {
                        "datetime": pd.to_datetime(ts),
                        "Open": float(o),
                        "High": float(h),
                        "Low": float(l),
                        "Close": float(close),
                        "Volume": float(vol),
                    }
                )
            df = pd.DataFrame(rows).set_index("datetime")
            df = df[["Open", "High", "Low", "Close", "Volume"]]
            df.sort_index(inplace=True)
            return df
        except Exception as e:
            raise ValueError(f"Upstox candle error: {e}")

    def fetch_quote(self, symbol: str) -> dict:
        if not self._ensure_client():
            return self._yf_fallback(symbol, "quote")

        instrument_key = self._resolve_instrument(symbol)
        if not instrument_key:
            raise ValueError(f"Could not resolve Upstox instrument: {symbol}")

        try:
            resp = self._quote_api.get_full_market_quote(
                symbol=instrument_key, api_version="2.0", async_req=False
            )
            d = resp.to_dict()
            data = d.get("data", {}) if isinstance(d, dict) else {}
            info = data.get(instrument_key, {}) if isinstance(data, dict) else data
            ohlc = info.get("ohlc", {}) or {}
            price = info.get("last_price", 0)
            close = ohlc.get("close", price)
            open_ = ohlc.get("open", price)
            high = ohlc.get("high", price)
            low = ohlc.get("low", price)
            change = price - close if close else None
            return {
                "symbol": symbol.upper(),
                "price": price,
                "open": open_,
                "high": high,
                "low": low,
                "previous_close": close,
                "change": change,
                "change_pct": (change / close * 100) if close else 0.0,
                "volume": info.get("volume", 0) or 0,
                "timestamp": pd.Timestamp.utcnow().isoformat(),
            }
        except Exception as e:
            raise ValueError(f"Upstox quote error: {e}")

    def search(self, query: str) -> list[dict]:
        if not self._ensure_client():
            return self._yf_fallback(query, "search") or []

        q = query.strip().upper()
        try:
            resp = self._instruments_api.search_instrument(
                q,
                exchanges="NSE",
                segments="NSE_EQ",
                instrument_types="EQ",
                async_req=False,
            )
            d = resp.to_dict()
            data = d.get("data") if isinstance(d, dict) else d
            if isinstance(data, list):
                return [
                    {
                        "symbol": i["instrument_key"] if isinstance(i, dict) else i,
                        "name": (i["name"] if isinstance(i, dict) else i),
                        "type": "EQUITY",
                        "exchange": i.get("exchange", "NSE") if isinstance(i, dict) else "NSE",
                        "instrument_key": i["instrument_key"] if isinstance(i, dict) else i,
                    }
                    for i in data[:10]
                ]
            if isinstance(data, dict) and data:
                return [
                    {
                        "symbol": data.get("instrument_key"),
                        "name": data.get("name"),
                        "type": "EQUITY",
                        "exchange": data.get("exchange", "NSE"),
                        "instrument_key": data.get("instrument_key"),
                    }
                ]
        except Exception:
            pass
        return []
