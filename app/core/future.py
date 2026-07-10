import math
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from sklearn.cluster import KMeans
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score
from sklearn.preprocessing import StandardScaler
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import AverageTrueRange

from .indicators import _prep


def _safe(value: Optional[float], default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        if math.isnan(value) or math.isinf(value):
            return default
    except TypeError:
        return default
    return value


def _returns(close: pd.Series) -> pd.Series:
    return close.pct_change().fillna(0)


def forecast(df: pd.DataFrame, horizon: int = 5) -> dict:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    volume = d.get("volume", pd.Series(1, index=close.index))
    if len(close) < 50:
        return {"direction": "unknown", "predicted_price": float(close.iloc[-1]), "confidence": 0.0}

    atr = AverageTrueRange(high, low, close, window=14).average_true_range()
    rsi = RSIIndicator(close, window=14).rsi()
    macd = MACD(close).macd_diff()
    returns = _returns(close)

    features = pd.DataFrame(
        {
            "ret1": returns,
            "ret5": returns.rolling(5).mean(),
            "ret20": returns.rolling(20).mean(),
            "rsi": rsi,
            "macd": macd,
            "atr": atr,
            "vol": volume / volume.rolling(20).mean(),
        }
    ).dropna()
    if len(features) < 15:
        return {"direction": "unknown", "predicted_price": float(close.iloc[-1]), "confidence": 0.0}

    target = close.pct_change(horizon).shift(-horizon).loc[features.index].dropna()
    X = features.loc[target.index]
    y = target.values
    if len(X) < 15:
        return {"direction": "unknown", "predicted_price": float(close.iloc[-1]), "confidence": 0.0}

    try:
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        pred_return = _safe(float(model.predict(features.iloc[-1:].values)[0]), 0.0)
        r2 = _safe(max(0.0, r2_score(y, model.predict(X))), 0.0)
        current_price = float(close.iloc[-1])
        pred_price = current_price * (1 + pred_return)
        direction = "up" if pred_return > 0.01 else "down" if pred_return < -0.01 else "sideways"
        return {
            "direction": direction,
            "predicted_price": float(round(pred_price, 4)),
            "predicted_return_pct": float(round(pred_return * 100, 3)),
            "confidence": float(round(r2 * 100, 1)),
            "model": "ridge",
            "horizon": horizon,
        }
    except Exception:
        return {"direction": "unknown", "predicted_price": float(close.iloc[-1]), "confidence": 0.0}


def anomaly(df: pd.DataFrame) -> dict:
    d = _prep(df)
    close = d["close"]
    volume = d.get("volume", pd.Series(1, index=close.index))
    if len(close) < 30:
        return {"anomaly_count": 0, "last_anomaly": False, "anomaly_score": 0.0}

    returns = _returns(close)
    vol_z = (volume - volume.rolling(20).mean()) / volume.rolling(20).std().replace(0, 1)
    ret_z = (returns - returns.rolling(20).mean()) / returns.rolling(20).std().replace(0, 1)
    features = pd.DataFrame({"ret_z": ret_z, "vol_z": vol_z}).dropna()
    if len(features) < 10:
        return {"anomaly_count": 0, "last_anomaly": False, "anomaly_score": 0.0}

    try:
        model = IsolationForest(random_state=42, contamination=0.05)
        preds = model.fit_predict(features.values)
        anomaly_count = int((preds == -1).sum())
        last_anomaly = preds[-1] == -1
        score = float(model.decision_function(features.iloc[-1:].values)[0])
        return {
            "anomaly_count": anomaly_count,
            "last_anomaly": bool(last_anomaly),
            "anomaly_score": round(score, 3),
        }
    except Exception:
        return {"anomaly_count": 0, "last_anomaly": False, "anomaly_score": 0.0}


def adaptive_size(df: pd.DataFrame, account: float, target_volatility: float = 0.10) -> dict:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    if len(close) < 14:
        return {"shares": 0.0, "position_value": 0.0, "target_vol": target_volatility, "notes": "Insufficient data"}
    atr = AverageTrueRange(high, low, close, window=14).average_true_range().iloc[-1]
    price = close.iloc[-1]
    if pd.isna(atr) or pd.isna(price) or price == 0:
        return {"shares": 0.0, "position_value": 0.0, "target_vol": target_volatility, "notes": "Insufficient data"}
    current_vol = float(atr / price)
    current_vol = _safe(current_vol, 0.0)
    exposure = target_volatility / current_vol if current_vol > 0 else 0.0
    position_value = account * exposure
    shares = position_value / price if price else 0.0
    return {
        "shares": float(round(shares, 4)),
        "position_value": float(round(position_value, 2)),
        "target_vol": target_volatility,
        "current_vol": float(round(current_vol, 4)),
        "exposure_multiplier": float(round(exposure, 2)),
        "notes": "Volatility-targeted exposure for adaptive risk.",
    }


def regime_clusters(df: pd.DataFrame, n_clusters: int = 3) -> dict:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    volume = d.get("volume", pd.Series(1, index=close.index))
    if len(close) < 30:
        return {"cluster": 0, "regime": "unknown", "features": {}}

    returns = _returns(close)
    vol = returns.rolling(20).std() * np.sqrt(252 * 24)
    atr = AverageTrueRange(high, low, close, window=14).average_true_range() / close
    rsi = RSIIndicator(close, window=14).rsi()
    feat = pd.DataFrame(
        {
            "ret": returns,
            "vol": vol,
            "atr": atr,
            "rsi": rsi,
            "vol_ratio": volume / volume.rolling(20).mean(),
        }
    ).dropna()
    if len(feat) < 10:
        return {"cluster": 0, "regime": "unknown", "features": {}}

    try:
        X = StandardScaler().fit_transform(feat.values)
        model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = model.fit_predict(X)
        cluster = int(labels[-1])
        center = model.cluster_centers_[cluster]
        vol_feature = center[1]
        regime_map = {0: "low_vol", 1: "trend", 2: "high_vol"}
        return {
            "cluster": cluster,
            "regime": regime_map.get(cluster, "mixed"),
            "features": {
                "volatility": round(float(vol_feature), 3),
            },
        }
    except Exception:
        return {"cluster": 0, "regime": "unknown", "features": {}}


def advanced_analysis(df: pd.DataFrame, account: float = 100_000.0) -> dict:
    return {
        "forecast": forecast(df),
        "anomaly": anomaly(df),
        "adaptive_size": adaptive_size(df, account),
        "optimal_f": {"optimal_f_pct": 0.0, "note": "Use backtest or journal to compute optimal F from trade history."},
        "regime": regime_clusters(df),
    }
