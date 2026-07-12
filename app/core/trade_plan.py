import json
from pathlib import Path

from app.config import PLAN_FILE


class TradePlan:
    def __init__(self, path: Path = PLAN_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> dict:
        if not self.path.exists():
            return {
                "max_risk_per_trade": 1.0,
                "max_portfolio_heat": 6.0,
                "max_positions": 5,
                "daily_loss_limit": 2.0,
                "weekly_loss_limit": 5.0,
                "goal": "Trade with the trend, manage risk, follow the plan.",
                "rules": "1. Always use a stop.\n2. Risk 1% max per trade.\n3. Follow the system.",
                "strategies": "Trend following, breakouts, and mean reversion.",
            }
        try:
            with open(self.path, "r") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2)

    def get(self) -> dict:
        return self._data

    def update(self, data: dict) -> dict:
        self._data.update(data)
        self._save()
        return self._data
