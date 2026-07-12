import math
from typing import Any

from app.data.tradingview import TradingViewProvider


def _clean(obj: Any) -> Any:
    if isinstance(obj, float):
        if not math.isfinite(obj):
            return None
        return round(obj, 6)
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, list):
        return [_clean(v) for v in obj if v is not None]
    if isinstance(obj, (int, str, bool, type(None))):
        return obj
    return str(obj)


_INTERVAL_TA = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "1h": "1h",
    "1d": "1d",
    "1wk": "1W",
    "1mo": "1M",
}


def _interval_const(name: str):
    from tradingview_ta import Interval

    mapping = {
        "1m": Interval.INTERVAL_1_MINUTE,
        "5m": Interval.INTERVAL_5_MINUTES,
        "15m": Interval.INTERVAL_15_MINUTES,
        "1h": Interval.INTERVAL_1_HOUR,
        "1d": Interval.INTERVAL_1_DAY,
        "1wk": Interval.INTERVAL_1_WEEK,
        "1mo": Interval.INTERVAL_1_MONTH,
    }
    return mapping.get(name, Interval.INTERVAL_1_DAY)


def get_tradingview_signals(symbol: str, exchange: str | None = None, screener: str | None = None, interval: str = "1d") -> dict:
    from tradingview_ta import TA_Handler

    provider = TradingViewProvider()
    if not exchange or not screener:
        parsed_exchange, parsed_symbol, parsed_screener = provider._parse_symbol(symbol)
        exchange = exchange or parsed_exchange
        screener = screener or parsed_screener
        symbol = parsed_symbol if not ":" in symbol else symbol.split(":", 1)[1]
    else:
        parsed_symbol = symbol.split(":", 1)[1] if ":" in symbol else symbol
        symbol = parsed_symbol

    interval = interval.lower()
    if interval not in _INTERVAL_TA:
        interval = "1d"

    handler = TA_Handler(
        symbol=symbol,
        exchange=exchange,
        screener=screener,
        interval=_interval_const(interval),
    )
    analysis = handler.get_analysis()

    indicators = {
        k: v
        for k, v in analysis.indicators.items()
        if not k.startswith("Recommend") and not k.endswith("[1]")
    }

    return _clean(
        {
            "symbol": symbol,
            "exchange": exchange,
            "screener": screener,
            "interval": interval,
            "summary": analysis.summary,
            "oscillators": analysis.oscillators,
            "moving_averages": analysis.moving_averages,
            "indicators": indicators,
            "recommendation": analysis.summary.get("RECOMMENDATION"),
        }
    )
