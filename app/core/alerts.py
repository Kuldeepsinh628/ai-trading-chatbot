import json
import uuid
from pathlib import Path

from app.config import WATCHLIST_FILE


class Watchlist:
    def __init__(self, path: Path = WATCHLIST_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> dict:
        if not self.path.exists():
            return {"symbols": ["AAPL", "MSFT", "BTC-USD"], "alerts": []}
        try:
            with open(self.path, "r") as f:
                return json.load(f)
        except Exception:
            return {"symbols": [], "alerts": []}

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2)

    def symbols(self) -> list[str]:
        return self._data.get("symbols", [])

    def add_symbol(self, symbol: str):
        symbol = symbol.strip().upper()
        if symbol not in self._data["symbols"]:
            self._data["symbols"].append(symbol)
            self._save()

    def remove_symbol(self, symbol: str):
        symbol = symbol.strip().upper()
        if symbol in self._data["symbols"]:
            self._data["symbols"].remove(symbol)
            self._save()

    def list_alerts(self) -> list[dict]:
        return self._data.get("alerts", [])

    def add_alert(self, alert: dict) -> dict:
        alert = dict(alert)
        alert["id"] = alert.get("id") or str(uuid.uuid4())
        self._data["alerts"].append(alert)
        self._save()
        return alert

    def delete_alert(self, alert_id: str) -> bool:
        for i, a in enumerate(self._data["alerts"]):
            if a.get("id") == alert_id:
                self._data["alerts"].pop(i)
                self._save()
                return True
        return False

    def check_alerts(self, price: float, symbol: str, provider: str) -> list[dict]:
        triggered = []
        for alert in self._data["alerts"]:
            if not alert.get("active", True):
                continue
            if alert["symbol"].upper() != symbol.upper():
                continue
            if alert.get("provider", "yfinance").lower() != provider.lower():
                continue
            if alert["condition"] == "above" and price >= alert["price"]:
                triggered.append(alert)
            elif alert["condition"] == "below" and price <= alert["price"]:
                triggered.append(alert)
        return triggered

    def deactivate(self, alert_id: str):
        for a in self._data["alerts"]:
            if a.get("id") == alert_id:
                a["active"] = False
                self._save()
                break
