import math
from typing import Optional


def _safe(value: Optional[float], default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        if math.isnan(value):
            return default
    except TypeError:
        return default
    return value


def _clip(value: float, max_value: float = 1_000_000_000.0) -> float:
    safe = _safe(value, 0.0)
    return max(0.0, min(safe, max_value))


def percent_risk(
    account: float,
    risk_pct: float,
    entry: float,
    stop: float,
    target: float,
) -> dict:
    account = _safe(account, 0.0)
    risk_pct = _safe(risk_pct, 0.0)
    entry = _safe(entry, 0.0)
    stop = _safe(stop, 0.0)
    target = _safe(target, 0.0)
    risk_amount = account * risk_pct / 100.0
    stop_distance = abs(entry - stop)
    stop_distance_pct = stop_distance / entry * 100.0 if entry else 0.0
    shares = risk_amount / stop_distance if stop_distance > 0 else 0.0
    position_value = shares * entry
    reward = abs(target - entry) * shares
    risk_reward = abs(target - entry) / stop_distance if stop_distance > 0 else 0.0
    return {
        "shares": _clip(shares),
        "position_value": _clip(position_value),
        "risk_amount": risk_amount,
        "reward": reward,
        "risk_reward": risk_reward,
        "stop_distance_pct": stop_distance_pct,
        "notes": "Classic percent-risk sizing (Tharp / Elder).",
    }


def atr_based(
    account: float,
    risk_pct: float,
    entry: float,
    stop: float,
    target: float,
    atr: float,
    atr_multiplier: float = 1.5,
) -> dict:
    account = _safe(account, 0.0)
    risk_pct = _safe(risk_pct, 0.0)
    entry = _safe(entry, 0.0)
    stop = _safe(stop, 0.0)
    target = _safe(target, 0.0)
    atr = _safe(atr, 0.0)
    risk_amount = account * risk_pct / 100.0
    effective_stop = entry - (atr * atr_multiplier) if entry > stop else entry + (atr * atr_multiplier)
    stop_distance = abs(entry - effective_stop)
    stop_distance_pct = stop_distance / entry * 100.0 if entry else 0.0
    shares = risk_amount / stop_distance if stop_distance > 0 else 0.0
    position_value = shares * entry
    reward = abs(target - entry) * shares
    risk_reward = abs(target - entry) / stop_distance if stop_distance > 0 else 0.0
    return {
        "shares": _clip(shares),
        "position_value": _clip(position_value),
        "risk_amount": risk_amount,
        "reward": reward,
        "risk_reward": risk_reward,
        "stop_distance_pct": stop_distance_pct,
        "notes": f"ATR-based stop ({atr_multiplier} ATR). Keeps risk constant across volatility.",
    }


def fixed_fractional(
    account: float,
    risk_pct: float,
    entry: float,
    stop: float,
    target: float,
) -> dict:
    account = _safe(account, 0.0)
    risk_pct = _safe(risk_pct, 0.0)
    entry = _safe(entry, 0.0)
    stop = _safe(stop, 0.0)
    target = _safe(target, 0.0)
    fraction = risk_pct / 100.0
    position_value = account * fraction
    shares = position_value / entry if entry else 0.0
    risk_amount = abs(entry - stop) * shares
    reward = abs(target - entry) * shares
    risk_reward = abs(target - entry) / abs(entry - stop) if entry != stop else 0.0
    return {
        "shares": _clip(shares),
        "position_value": _clip(position_value),
        "risk_amount": risk_amount,
        "reward": reward,
        "risk_reward": risk_reward,
        "stop_distance_pct": abs(entry - stop) / entry * 100.0 if entry else 0.0,
        "notes": "Fixed fractional model: allocate a set percentage of equity.",
    }


def kelly(
    account: float,
    entry: float,
    target: float,
    stop: float,
    win_rate: float,
    avg_win: float,
    avg_loss: float,
) -> dict:
    account = _safe(account, 0.0)
    entry = _safe(entry, 0.0)
    target = _safe(target, 0.0)
    stop = _safe(stop, 0.0)
    win_rate = _safe(win_rate, 0.5)
    avg_win = _safe(avg_win, 1.0)
    avg_loss = _safe(avg_loss, 1.0)
    b = avg_win / avg_loss if avg_loss else 1.0
    q = 1.0 - win_rate
    f = (b * win_rate - q) / b if b else 0.0
    f = max(0.0, min(0.5, f))
    position_value = account * f
    shares = position_value / entry if entry else 0.0
    stop_distance = abs(entry - stop)
    risk_amount = shares * stop_distance
    reward = abs(target - entry) * shares
    risk_reward = abs(target - entry) / stop_distance if stop_distance > 0 else 0.0
    return {
        "shares": _clip(shares),
        "position_value": _clip(position_value),
        "risk_amount": risk_amount,
        "reward": reward,
        "risk_reward": risk_reward,
        "stop_distance_pct": stop_distance / entry * 100.0 if entry else 0.0,
        "notes": f"Kelly fraction {f*100:.2f}%. Capped at 50% for safety.",
    }


def volatility_target(
    account: float,
    entry: float,
    atr: float,
    target_volatility: float = 0.10,
) -> dict:
    account = _safe(account, 0.0)
    entry = _safe(entry, 0.0)
    atr = _safe(atr, 0.0)
    if not atr or not entry:
        return {
            "shares": 0.0,
            "position_value": 0.0,
            "risk_amount": 0.0,
            "reward": 0.0,
            "risk_reward": 0.0,
            "stop_distance_pct": 0.0,
            "notes": "ATR and entry price required for volatility targeting.",
        }
    current_vol = atr / entry
    exposure = target_volatility / current_vol if current_vol > 0 else 0.0
    position_value = account * exposure
    shares = position_value / entry
    return {
        "shares": _clip(shares),
        "position_value": _clip(position_value),
        "risk_amount": 0.0,
        "reward": 0.0,
        "risk_reward": 0.0,
        "stop_distance_pct": 0.0,
        "notes": f"Volatility target {target_volatility*100:.0f}%. Current ATR vol {current_vol*100:.2f}%.",
    }


def calculate(
    account: float,
    risk_pct: float,
    entry: float,
    stop: float,
    target: float,
    method: str = "percent_risk",
    atr: Optional[float] = None,
    win_rate: Optional[float] = None,
    avg_win: Optional[float] = None,
    avg_loss: Optional[float] = None,
) -> dict:
    if method == "percent_risk":
        return percent_risk(account, risk_pct, entry, stop, target)
    if method == "atr":
        return atr_based(account, risk_pct, entry, stop, target, _safe(atr, 0.0))
    if method == "fixed_fractional":
        return fixed_fractional(account, risk_pct, entry, stop, target)
    if method == "kelly":
        return kelly(
            account,
            entry,
            target,
            stop,
            _safe(win_rate, 0.5),
            _safe(avg_win, 1.0),
            _safe(avg_loss, 1.0),
        )
    if method == "volatility_target":
        return volatility_target(account, entry, _safe(atr, 0.0))
    return percent_risk(account, risk_pct, entry, stop, target)
