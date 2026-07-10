import json
import uuid
from pathlib import Path

from app.config import JOURNAL_FILE


class Journal:
    def __init__(self, path: Path = JOURNAL_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._entries = self._load()

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            with open(self.path, "r") as f:
                return json.load(f)
        except Exception:
            return []

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self._entries, f, indent=2, default=str)

    def add(self, entry: dict) -> dict:
        entry = dict(entry)
        entry["id"] = entry.get("id") or str(uuid.uuid4())
        self._entries.append(entry)
        self._save()
        return entry

    def list(self) -> list[dict]:
        return self._entries

    def get(self, entry_id: str) -> dict | None:
        for e in self._entries:
            if e.get("id") == entry_id:
                return e
        return None

    def update(self, entry_id: str, data: dict) -> dict | None:
        for i, e in enumerate(self._entries):
            if e.get("id") == entry_id:
                self._entries[i] = {**e, **data, "id": entry_id}
                self._save()
                return self._entries[i]
        return None

    def delete(self, entry_id: str) -> bool:
        for i, e in enumerate(self._entries):
            if e.get("id") == entry_id:
                self._entries.pop(i)
                self._save()
                return True
        return False

    def stats(self) -> dict:
        total = len(self._entries)
        if total == 0:
            return {
                "total_trades": 0,
                "win_rate": 0.0,
                "avg_r": 0.0,
                "net_pnl": 0.0,
                "expectancy": 0.0,
                "discipline_pct": 0.0,
            }
        pnl = [float(e.get("pnl", 0) or 0) for e in self._entries]
        r = [float(e.get("r_multiple", 0) or 0) for e in self._entries]
        wins = [p for p in pnl if p > 0]
        losses = [p for p in pnl if p < 0]
        disciplined = [e for e in self._entries if e.get("discipline_check")]
        win_rate = (len(wins) / total * 100) if total else 0.0
        avg_r = sum(r) / total if r else 0.0
        avg_win = sum(wins) / len(wins) if wins else 0.0
        avg_loss = sum(losses) / len(losses) if losses else 0.0
        expectancy = avg_win * (win_rate / 100) - abs(avg_loss) * (1 - win_rate / 100)
        return {
            "total_trades": total,
            "win_rate": round(win_rate, 2),
            "avg_r": round(avg_r, 3),
            "net_pnl": round(sum(pnl), 2),
            "expectancy": round(expectancy, 3),
            "discipline_pct": round(len(disciplined) / total * 100, 2),
        }
