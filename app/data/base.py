from abc import ABC, abstractmethod

import pandas as pd


class DataProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def fetch_ohlcv(self, symbol: str, interval: str, period: str) -> pd.DataFrame:
        ...

    @abstractmethod
    def fetch_quote(self, symbol: str) -> dict:
        ...

    @abstractmethod
    def search(self, query: str) -> list[dict]:
        ...
