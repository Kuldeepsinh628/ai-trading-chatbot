import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(ROOT / "data")))
DATA_DIR.mkdir(exist_ok=True)

JOURNAL_FILE = DATA_DIR / "journal.json"
PLAN_FILE = DATA_DIR / "trading_plan.json"
WATCHLIST_FILE = DATA_DIR / "watchlist.json"


class Settings:
    APP_NAME = "Trade Intelligence Terminal"
    DATA_DIR = DATA_DIR
    DEFAULT_PROVIDER = os.getenv("DEFAULT_PROVIDER", "yfinance")
    REALTIME_REFRESH_SECONDS = float(os.getenv("REALTIME_REFRESH_SECONDS", "5"))
    COINBASE_WS_URL = "wss://ws-feed.exchange.coinbase.com"
    COINBASE_REST_URL = "https://api.exchange.coinbase.com"
    DEFAULT_RISK_PER_TRADE = 0.01
    DEFAULT_ACCOUNT = 100_000.0


settings = Settings()
