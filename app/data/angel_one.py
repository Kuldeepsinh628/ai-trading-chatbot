import os
import warnings
from datetime import datetime, timedelta

import pandas as pd
import pytz

from .base import DataProvider
from .yfinance import YFinanceProvider

warnings.filterwarnings("ignore")

_INTERVAL_MAP = {
    "1m": "ONE_MINUTE",
    "5m": "FIVE_MINUTE",
    "10m": "TEN_MINUTE",
    "15m": "FIFTEEN_MINUTE",
    "30m": "THIRTY_MINUTE",
    "1h": "ONE_HOUR",
    "1d": "ONE_DAY",
    "1wk": "ONE_WEEK",
    "1mo": "ONE_MONTH",
    "3mo": "ONE_MONTH",
}

_IST = pytz.timezone("Asia/Kolkata")


class AngelOneProvider(DataProvider):
    name = "angel_one"

    def __init__(self):
        self._client = None
        self._login_error = None
        self._fallback = YFinanceProvider()

        self._api_key = os.getenv("ANGELONE_API_KEY")
        self._client_id = os.getenv("ANGELONE_CLIENT_ID")
        self._password = os.getenv("ANGELONE_PASSWORD")
        self._totp_secret = os.getenv("ANGELONE_TOTP_SECRET")
        self._access_token = os.getenv("ANGELONE_ACCESS_TOKEN")
        self._feed_token = os.getenv("ANGELONE_FEED_TOKEN")

    def _yf_symbol(self, symbol: str) -> str:
        s = symbol.strip().upper()
        if "." in s or s.endswith("USD") or s.endswith("USDT"):
            return s
        if s.endswith("-EQ"):
            s = s[:-3]
        return f"{s}.NS"

    def _ensure_client(self) -> bool:
        if self._client is not None:
            return True
        try:
            from SmartApi import SmartConnect
            import pyotp
        except Exception as e:
            self._login_error = f"SmartApi library not installed: {e}"
            return False

        if self._api_key and self._access_token:
            client = SmartConnect(self._api_key)
            client.setAccessToken(self._access_token)
            if self._feed_token:
                client.setFeedToken(self._feed_token)
            self._client = client
            return True

        if self._api_key and self._client_id and self._password and self._totp_secret:
            client = SmartConnect(self._api_key)
            try:
                totp = pyotp.TOTP(self._totp_secret).now()
                session = client.generateSession(self._client_id, self._password, totp)
                if session.get("status") and session.get("data"):
                    client.setAccessToken(session["data"]["jwtToken"])
                    client.setRefreshToken(session["data"]["refreshToken"])
                    feed_token = client.getfeedToken()
                    client.setFeedToken(feed_token)
                    self._client = client
                    return True
                self._login_error = session.get("message", "Angel One login failed")
            except Exception as e:
                self._login_error = str(e)
            return False

        self._login_error = (
            "Angel One credentials not configured. Set ANGELONE_API_KEY + "
            "ANGELONE_CLIENT_ID + ANGELONE_PASSWORD + ANGELONE_TOTP_SECRET, or "
            "ANGELONE_ACCESS_TOKEN + ANGELONE_FEED_TOKEN."
        )
        return False

    def _resolve_symbol(self, symbol: str) -> tuple[str, str, str]:
        if not self._client:
            return None, None, None
        s = symbol.strip().upper()
        if s.endswith("-EQ"):
            token = s.split("-")[0]
            return "NSE", s, token

        for exchange in ["NSE", "BSE"]:
            try:
                res = self._client.searchScrip(exchange, s)
                data = res.get("data", []) if isinstance(res, dict) else res
                if data:
                    first = data[0]
                    return first["exchange"], first["tradingsymbol"], first["symboltoken"]
            except Exception:
                continue
        raise ValueError(f"Symbol not found in Angel One: {symbol}")

    def _dates(self, period: str) -> tuple[str, str]:
        p = period.lower()
        now = datetime.now(_IST)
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
        fmt = "%Y-%m-%d %H:%M"
        return start.strftime(fmt), end.strftime(fmt)

    def _map_interval(self, interval: str) -> str:
        interval = (interval or "1d").lower()
        if interval not in _INTERVAL_MAP:
            raise ValueError(f"Unsupported Angel One interval: {interval}")
        return _INTERVAL_MAP[interval]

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

        exchange, tradingsymbol, token = self._resolve_symbol(symbol)
        if not token:
            raise ValueError(f"Could not resolve Angel One token for {symbol}")

        from_date, to_date = self._dates(period)
        params = {
            "exchange": exchange,
            "symboltoken": token,
            "interval": self._map_interval(interval),
            "fromdate": from_date,
            "todate": to_date,
        }
        try:
            res = self._client.getCandleData(params)
            data = res.get("data", []) if isinstance(res, dict) else res
            if not data:
                raise ValueError(f"No candle data from Angel One for {symbol}")
            rows = []
            for c in data:
                ts, open_, high, low, close, volume = c
                rows.append(
                    {
                        "datetime": pd.to_datetime(ts),
                        "Open": float(open_),
                        "High": float(high),
                        "Low": float(low),
                        "Close": float(close),
                        "Volume": float(volume),
                    }
                )
            df = pd.DataFrame(rows).set_index("datetime")
            df = df[["Open", "High", "Low", "Close", "Volume"]]
            df.sort_index(inplace=True)
            return df
        except Exception as e:
            raise ValueError(f"Angel One candle error: {e}")

    def fetch_quote(self, symbol: str) -> dict:
        if not self._ensure_client():
            return self._yf_fallback(symbol, "quote")

        exchange, tradingsymbol, token = self._resolve_symbol(symbol)
        if not token:
            raise ValueError(f"Could not resolve Angel One token for {symbol}")

        try:
            res = self._client.ltpData(exchange, tradingsymbol, token)
            data = res.get("data", {}) if isinstance(res, dict) else res
            price = float(data.get("ltp", 0) or 0)
            close = float(data.get("close", price) or price)
            change = price - close
            return {
                "symbol": symbol.upper(),
                "price": price,
                "open": float(data.get("open", price) or price),
                "high": float(data.get("high", price) or price),
                "low": float(data.get("low", price) or price),
                "previous_close": close,
                "change": change,
                "change_pct": (change / close * 100) if close else 0.0,
                "volume": float(data.get("volume", 0) or 0),
                "timestamp": pd.Timestamp.utcnow().isoformat(),
            }
        except Exception as e:
            raise ValueError(f"Angel One quote error: {e}")

    def search(self, query: str) -> list[dict]:
        if not self._ensure_client():
            return self._yf_fallback(query, "search") or []

        q = query.strip().upper()
        for exchange in ["NSE", "BSE"]:
            try:
                res = self._client.searchScrip(exchange, q)
                data = res.get("data", []) if isinstance(res, dict) else res
                if data:
                    return [
                        {
                            "symbol": s["tradingsymbol"],
                            "name": s["tradingsymbol"],
                            "type": "EQUITY",
                            "exchange": s["exchange"],
                            "token": s["symboltoken"],
                        }
                        for s in data[:10]
                    ]
            except Exception:
                continue
        return []
