import contextlib
import os
import re
import sys
from typing import Any

import pandas as pd

from .base import DataProvider
from .yfinance import YFinanceProvider

_yf = YFinanceProvider()

_INTERVAL_MAP = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "1h": "1h",
    "1d": "1d",
    "1wk": "1wk",
    "1mo": "1mo",
}

_PERIOD_DAYS = {
    "1d": 1,
    "5d": 5,
    "1mo": 22,
    "3mo": 66,
    "6mo": 126,
    "1y": 252,
    "2y": 504,
    "5y": 1260,
    "10y": 2520,
    "ytd": 252,
    "max": 5000,
}

_BARS_PER_DAY = {
    "1m": 390,
    "5m": 78,
    "15m": 26,
    "1h": 7,
    "1d": 1,
    "1wk": 0.2,
    "1mo": 0.045,
}


class TradingViewProvider(DataProvider):
    name = "tradingview"

    def __init__(self):
        self._tv = None
        self._tv_import_error = None
        try:
            with open(os.devnull, "w") as devnull, contextlib.redirect_stderr(devnull):
                from tvDatafeed import Interval, TvDatafeed

                self._Interval = Interval
                self._tv = TvDatafeed()
        except Exception as e:
            self._tv_import_error = str(e)

    def _tv_interval(self, interval: str):
        mapping = {
            "1m": self._Interval.in_1_minute,
            "5m": self._Interval.in_5_minute,
            "15m": self._Interval.in_15_minute,
            "1h": self._Interval.in_1_hour,
            "1d": self._Interval.in_daily,
            "1wk": self._Interval.in_weekly,
            "1mo": self._Interval.in_monthly,
        }
        return mapping.get(interval, self._Interval.in_daily)

    def _n_bars(self, interval: str, period: str) -> int:
        days = _PERIOD_DAYS.get(period, 252)
        bars = _BARS_PER_DAY.get(interval, 1)
        return min(int(days * bars), 5000)

    def _parse_symbol(self, symbol: str) -> tuple[str, str, str]:
        symbol = symbol.strip().upper()
        if ":" in symbol:
            exchange, sym = symbol.split(":", 1)
            return exchange.upper(), sym.upper(), self._screener(exchange.upper())
        exchange, sym = self._guess_exchange(symbol)
        return exchange, sym, self._screener(exchange)

    def _screener(self, exchange: str) -> str:
        exchange = exchange.upper()
        if exchange in {"NASDAQ", "NYSE", "AMEX", "OTC", "BATS", "ARCA"}:
            return "america"
        if exchange in {"NSE", "BSE", "MCX", "NFO"}:
            return "india"
        if exchange in {"BINANCE", "COINBASE", "BYBIT", "OKX", "KRAKEN", "BITSTAMP"}:
            return "crypto"
        if exchange in {"FX", "FOREX", "OANDA", "PEPPERSTONE"}:
            return "forex"
        return "america"

    def _guess_exchange(self, symbol: str) -> tuple[str, str]:
        s = symbol.upper()
        if s.endswith(".NS"):
            return "NSE", s[:-3]
        if s.endswith(".BO"):
            return "BSE", s[:-3]
        if s.endswith(".NSE"):
            return "NSE", s[:-4]
        if s.endswith(".BSE"):
            return "BSE", s[:-4]
        if s in {"BTC-USD", "ETH-USD", "LTC-USD", "BCH-USD", "SOL-USD", "DOGE-USD", "XRP-USD"}:
            base = s.split("-")[0]
            return "COINBASE", base + "USD"
        if re.match(r"^[A-Z]{1,5}-USD$", s):
            return "BINANCE", s.replace("-", "") + "T"
        if re.match(r"^[A-Z]{2,6}$", s):
            return "NASDAQ", s
        return "NASDAQ", s

    def _exchange_candidates(self, symbol: str, exchange: str) -> list[tuple[str, str]]:
        base = symbol.split("-")[0] if "-" in symbol else symbol
        if exchange in {"COINBASE", "BINANCE"}:
            return [
                ("BINANCE", base + "USDT"),
                ("COINBASE", base + "USD"),
            ]
        if exchange in {"NASDAQ", "NYSE", "AMEX"}:
            return [("NASDAQ", symbol), ("NYSE", symbol), ("AMEX", symbol)]
        if exchange in {"NSE", "BSE"}:
            return [("NSE", symbol), ("BSE", symbol)]
        return [(exchange, symbol)]

    def fetch_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        if not self._tv:
            return _yf.fetch_ohlcv(symbol, interval, period)
        interval = (interval or "1d").lower()
        period = (period or "3mo").lower()
        if interval not in _INTERVAL_MAP:
            raise ValueError(f"Invalid interval {interval}")
        if period not in _PERIOD_DAYS:
            raise ValueError(f"Invalid period {period}")

        tv_interval = self._tv_interval(interval)
        n_bars = self._n_bars(interval, period)

        resolved = get_tradingview_symbol(symbol, "tradingview")
        if ":" in resolved:
            exchange, sym = resolved.split(":", 1)
        else:
            exchange, sym = "NASDAQ", resolved

        try:
            df = self._tv.get_hist(
                symbol=sym,
                exchange=exchange,
                interval=tv_interval,
                n_bars=n_bars,
            )
            if df is not None and not df.empty:
                df = df.copy()
                df.columns = [c.capitalize() if c != "symbol" else "Symbol" for c in df.columns]
                if "Symbol" in df.columns:
                    df = df.drop(columns=["Symbol"])
                df.index = pd.to_datetime(df.index)
                df = df.sort_index()
                return df
        except Exception as e:
            pass

        try:
            return _yf.fetch_ohlcv(symbol, interval, period)
        except Exception:
            pass
        raise ValueError(f"No TradingView data for {symbol}")

    def fetch_quote(self, symbol: str) -> dict:
        try:
            from tradingview_ta import TA_Handler, Interval

            resolved = get_tradingview_symbol(symbol, "tradingview")
            if ":" in resolved:
                exchange, sym = resolved.split(":", 1)
            else:
                exchange, sym = "NASDAQ", resolved
            screener = self._screener(exchange)
            tv_interval = Interval.INTERVAL_1_DAY
            handler = TA_Handler(
                symbol=sym,
                exchange=exchange,
                screener=screener,
                interval=tv_interval,
            )
            analysis = handler.get_analysis()
            close = float(analysis.indicators.get("close") or 0)
            open_ = float(analysis.indicators.get("open") or close)
            change = close - open_ if open_ else None
            change_pct = (change / open_ * 100) if open_ and change else None
            return {
                "symbol": symbol.upper(),
                "price": close,
                "open": open_,
                "change": change,
                "change_pct": change_pct,
                "timestamp": pd.Timestamp.utcnow().isoformat(),
            }
        except Exception:
            return _yf.fetch_quote(symbol)

    def search(self, query: str) -> list[dict]:
        return _yf.search(query)


def get_tradingview_symbol(symbol: str, provider: str) -> str:
    symbol = symbol.strip().upper()
    if ":" in symbol:
        return symbol
    if symbol.endswith(".NS"):
        return f"NSE:{symbol[:-3]}"
    if symbol.endswith(".BO"):
        return f"BSE:{symbol[:-3]}"
    provider = (provider or "yfinance").lower()
    if provider in {"angel_one", "upstox"}:
        return f"NSE:{symbol}"
    if provider == "coinbase":
        base = symbol.split("-")[0]
        return f"COINBASE:{base}USD"
    if re.match(r"^[A-Z]{1,5}-USD$", symbol):
        base = symbol.split("-")[0]
        return f"BINANCE:{base}USDT"

    # Try to resolve the exchange through yfinance for a better widget symbol
    try:
        info = _yf.search(symbol)
        if info:
            found = info[0].get("symbol") or symbol
            ex = (info[0].get("exchange") or "").upper()
            clean = found.split(".")[0].split("-")[0]
            if ex in {"NSE", "BSE", "MCX"}:
                return f"{ex}:{clean}"
            if ex == "NSI":
                return f"NSE:{clean}"
            if ex in {"NMS", "NASDAQ", "NGM"}:
                return f"NASDAQ:{clean}"
            if ex in {"NYQ", "NYSE", "PCX", "AMX", "AMEX"}:
                return f"NYSE:{clean}"
            if ex == "CCC":
                return f"BINANCE:{clean}USDT"
    except Exception:
        pass

    if provider == "tradingview":
        ex, sym, _ = TradingViewProvider()._parse_symbol(symbol)
        return f"{ex}:{sym}"
    return f"NASDAQ:{symbol}"
