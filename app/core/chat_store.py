import json
from datetime import datetime
from pathlib import Path

from app.config import settings


CHAT_FILE = settings.DATA_DIR / "chat.json"


def _load() -> list:
    if CHAT_FILE.exists():
        try:
            return json.loads(CHAT_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _save(history: list) -> None:
    CHAT_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def get_history() -> list:
    return _load()[-100:]


def add(role: str, message: str, response: dict | None = None) -> list:
    history = _load()
    entry = {"role": role, "message": message, "timestamp": datetime.utcnow().isoformat()}
    if response:
        entry["response"] = response.get("response")
        entry["suggested_action"] = response.get("suggested_action")
    history.append(entry)
    if len(history) > 200:
        history = history[-200:]
    _save(history)
    return history[-100:]


def clear() -> None:
    _save([])
