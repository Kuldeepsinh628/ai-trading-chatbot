import warnings

import pandas as pd
import yfinance as yf

from .base import DataProvider

warnings.filterwarnings("ignore")

_VALID_INTERVALS = {"1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d", "5d", "1wk", "1mo", "3mo"}
_VALID_PERIODS = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}


class YFinanceProvider(DataProvider):
    name = "yfinance"

    def _candidates(self, symbol: str):
        s = symbol.strip().upper()
        if "." in s:
            return [s]
        return [s, f"{s}.NS", f"{s}.BO"]

    def _ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval, prepost=False)
        if df.empty:
            raise ValueError(f"No data for {symbol} ({period}/{interval})")
        df = df.copy()
        df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        return df

    def fetch_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        interval = (interval or "1d").lower()
        period = (period or "3mo").lower()
        if interval not in _VALID_INTERVALS:
            raise ValueError(f"Invalid interval {interval}")
        if period not in _VALID_PERIODS:
            raise ValueError(f"Invalid period {period}")

        errors = []
        for sym in self._candidates(symbol):
            try:
                df = self._ohlcv(sym, interval, period)
                return df
            except Exception as e:
                errors.append(str(e))
        raise ValueError(f"No data for {symbol}: {errors}")

    def fetch_quote(self, symbol: str) -> dict:
        errors = []
        for sym in self._candidates(symbol):
            try:
                fast = yf.Ticker(sym).fast_info
                last = fast.last_price
                previous = fast.previous_close
                change = (last - previous) if previous else None
                change_pct = (change / previous * 100) if previous and change else None
                return {
                    "symbol": sym,
                    "price": last,
                    "open": fast.open,
                    "high": fast.day_high,
                    "low": fast.day_low,
                    "previous_close": previous,
                    "change": change,
                    "change_pct": change_pct,
                    "volume": fast.last_volume,
                    "timestamp": pd.Timestamp.utcnow().isoformat(),
                }
            except Exception as e:
                errors.append(str(e))
        raise ValueError(f"No quote data for {symbol}: {errors}")

    def search(self, query: str) -> list[dict]:
        query = query.strip().upper()
        if not query:
            return []
        for sym in self._candidates(query):
            try:
                info = yf.Ticker(sym).info
                if info and info.get("symbol") and (info.get("exchange") or info.get("longName") or info.get("shortName")):
                    return [
                        {
                            "symbol": info.get("symbol"),
                            "name": info.get("longName") or info.get("shortName") or query,
                            "type": info.get("quoteType", "EQUITY"),
                            "exchange": info.get("exchange"),
                        }
                    ]
            except Exception:
                continue
        return []
