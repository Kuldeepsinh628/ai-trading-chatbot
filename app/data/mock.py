import numpy as np
import pandas as pd

from .base import DataProvider


class MockProvider(DataProvider):
    name = "mock"

    def _generate(self, rows: int) -> pd.DataFrame:
        np.random.seed(42)
        dates = pd.date_range(end=pd.Timestamp.utcnow(), periods=rows, freq="h")
        price = 100.0
        opens, highs, lows, closes, volumes = [], [], [], [], []
        for _ in range(rows):
            o = price * (1 + np.random.normal(0, 0.005))
            c = o * (1 + np.random.normal(0, 0.008))
            h = max(o, c) * (1 + abs(np.random.normal(0, 0.004)))
            l = min(o, c) * (1 - abs(np.random.normal(0, 0.004)))
            v = abs(np.random.normal(1_000_000, 300_000))
            opens.append(o)
            highs.append(h)
            lows.append(l)
            closes.append(c)
            volumes.append(v)
            price = c
        return pd.DataFrame(
            {
                "Open": opens,
                "High": highs,
                "Low": lows,
                "Close": closes,
                "Volume": volumes,
            },
            index=dates,
        )

    def fetch_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        rows = 500
        return self._generate(rows)

    def fetch_quote(self, symbol: str) -> dict:
        return {
            "symbol": symbol.upper(),
            "price": 105.0,
            "open": 100.0,
            "high": 108.0,
            "low": 99.0,
            "previous_close": 100.0,
            "change": 5.0,
            "change_pct": 5.0,
            "volume": 1_000_000,
            "timestamp": pd.Timestamp.utcnow().isoformat(),
        }

    def search(self, query: str) -> list[dict]:
        return [{"symbol": "MOCK", "name": "Mock Symbol", "type": "MOCK", "exchange": "Mock"}]
