import pandas as pd


def _prep(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d.columns = [c.lower() for c in d.columns]
    return d


def _body(row):
    return abs(row["close"] - row["open"])


def _lower_shadow(row):
    return min(row["open"], row["close"]) - row["low"]


def _upper_shadow(row):
    return row["high"] - max(row["open"], row["close"])


def _bullish(row):
    return row["close"] > row["open"]


def _bearish(row):
    return row["close"] < row["open"]


def _downtrend(d: pd.DataFrame, idx: int, window: int = 5) -> bool:
    if idx < window:
        return False
    return d["close"].iloc[idx] < d["close"].iloc[idx - window : idx].mean()


def _uptrend(d: pd.DataFrame, idx: int, window: int = 5) -> bool:
    if idx < window:
        return False
    return d["close"].iloc[idx] > d["close"].iloc[idx - window : idx].mean()


def _detect_single(d: pd.DataFrame, idx: int) -> list[str]:
    if idx < 0 or idx >= len(d):
        return []
    row = d.iloc[idx]
    prev = d.iloc[idx - 1] if idx > 0 else None
    patterns = []
    body = _body(row)
    range_ = row["high"] - row["low"]
    if range_ > 0 and body <= range_ * 0.1:
        patterns.append("doji")
    if _downtrend(d, idx) and body > 0:
        lower = _lower_shadow(row)
        upper = _upper_shadow(row)
        if lower >= 2 * body and upper <= body * 0.3:
            patterns.append("hammer")
        if upper >= 2 * body and lower <= body * 0.3:
            patterns.append("inverted_hammer")
    if _uptrend(d, idx) and body > 0:
        upper = _upper_shadow(row)
        lower = _lower_shadow(row)
        if upper >= 2 * body and lower <= body * 0.3:
            patterns.append("shooting_star")
    if prev is not None:
        prev_body = _body(prev)
        if prev_body > 0:
            prev_top = max(prev["open"], prev["close"])
            prev_bottom = min(prev["open"], prev["close"])
            cur_top = max(row["open"], row["close"])
            cur_bottom = min(row["open"], row["close"])
            if _bearish(prev) and _bullish(row):
                if cur_bottom <= prev_bottom and cur_top >= prev_top:
                    patterns.append("bullish_engulfing")
            if _bullish(prev) and _bearish(row):
                if cur_bottom <= prev_bottom and cur_top >= prev_top:
                    patterns.append("bearish_engulfing")
            if cur_bottom >= prev_bottom and cur_top <= prev_top:
                patterns.append("harami")
    return patterns


def _detect_multiple(d: pd.DataFrame, idx: int) -> list[str]:
    patterns = []
    if idx >= 2:
        c1, c2, c3 = d.iloc[idx - 2], d.iloc[idx - 1], d.iloc[idx]
        if (
            _bearish(c1)
            and _downtrend(d, idx - 2)
            and _body(c2) <= _body(c1) * 0.3
            and _bullish(c3)
            and c3["close"] > (c1["open"] + c1["close"]) / 2
        ):
            patterns.append("morning_star")
        if (
            _bullish(c1)
            and _uptrend(d, idx - 2)
            and _body(c2) <= _body(c1) * 0.3
            and _bearish(c3)
            and c3["close"] < (c1["open"] + c1["close"]) / 2
        ):
            patterns.append("evening_star")
    if idx >= 3:
        a, b, c = d.iloc[idx - 3], d.iloc[idx - 2], d.iloc[idx - 1]
        if _bullish(a) and _bullish(b) and _bullish(c):
            if a["close"] < b["close"] < c["close"] and a["open"] < b["open"] < c["open"]:
                patterns.append("three_white_soldiers")
        if _bearish(a) and _bearish(b) and _bearish(c):
            if a["close"] > b["close"] > c["close"] and a["open"] > b["open"] > c["open"]:
                patterns.append("three_black_crows")
    return patterns


_BULLISH = {
    "hammer",
    "inverted_hammer",
    "bullish_engulfing",
    "morning_star",
    "three_white_soldiers",
}
_BEARISH = {"shooting_star", "bearish_engulfing", "evening_star", "three_black_crows"}


def detect_patterns(df: pd.DataFrame) -> dict:
    d = _prep(df)
    all_patterns = []
    for i in range(len(d)):
        names = _detect_single(d, i) + _detect_multiple(d, i)
        all_patterns.append(names)

    recent = []
    for i in range(max(0, len(d) - 5), len(d)):
        for p in all_patterns[i]:
            label = f"{p}@{i - len(d) + 1}" if i != len(d) - 1 else p
            if i == len(d) - 1:
                recent.append(p)
            else:
                recent.append(f"{p}({i - len(d) + 1})")
    last = all_patterns[-1] if all_patterns else []
    bullish = sum(1 for p in last if p in _BULLISH)
    bearish = sum(1 for p in last if p in _BEARISH)
    return {
        "recent": recent[:20],
        "last": last,
        "bullish_count": bullish,
        "bearish_count": bearish,
    }
