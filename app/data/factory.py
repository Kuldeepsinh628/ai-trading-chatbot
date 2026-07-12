from .angel_one import AngelOneProvider
from .base import DataProvider
from .coinbase import CoinbaseProvider
from .mock import MockProvider
from .tradingview import TradingViewProvider
from .upstox import UpstoxProvider
from .yfinance import YFinanceProvider

_PROVIDERS: dict[str, type[DataProvider]] = {
    "yfinance": YFinanceProvider,
    "coinbase": CoinbaseProvider,
    "mock": MockProvider,
    "angel_one": AngelOneProvider,
    "upstox": UpstoxProvider,
    "tradingview": TradingViewProvider,
}


def get_provider(name: str | None = None) -> DataProvider:
    from app.config import settings

    name = (name or settings.DEFAULT_PROVIDER).lower()
    cls = _PROVIDERS.get(name)
    if not cls:
        raise ValueError(f"Unknown provider {name}. Use {list(_PROVIDERS.keys())}")
    return cls()


def list_providers() -> list[str]:
    return list(_PROVIDERS.keys())
