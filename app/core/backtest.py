import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import EMAIndicator, MACD, SMAIndicator
from ta.volatility import AverageTrueRange

from .indicators import _prep


def _signal_series(df: pd.DataFrame, strategy: str) -> pd.Series:
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    volume = d.get("volume", pd.Series(1, index=close.index))
    n = len(close)
    if n < 50:
        raise ValueError("Need at least 50 bars to backtest")

    sma50 = SMAIndicator(close, window=50).sma_indicator()
    sma200 = SMAIndicator(close, window=200).sma_indicator() if n >= 200 else sma50
    ema20 = EMAIndicator(close, window=20).ema_indicator()
    rsi = RSIIndicator(close, window=14).rsi()
    macd = MACD(close, window_slow=26, window_fast=12, window_sign=9)
    atr = AverageTrueRange(high, low, close, window=14).average_true_range()
    highest20 = high.rolling(20).max()
    lowest10 = low.rolling(10).min()
    vol_avg = volume.rolling(20).mean()

    signals = pd.Series(0, index=df.index)
    for i in range(50, n):
        if pd.isna(close.iloc[i]) or pd.isna(atr.iloc[i]):
            continue
        price = close.iloc[i]
        sig = 0
        if strategy == "trend":
            if sma50.iloc[i] > sma200.iloc[i] and price > ema20.iloc[i]:
                sig = 1
            elif sma50.iloc[i] < sma200.iloc[i] and price < ema20.iloc[i]:
                sig = -1
        elif strategy == "breakout":
            if price >= highest20.iloc[i] * 0.99 and volume.iloc[i] > vol_avg.iloc[i] * 1.2:
                sig = 1
            elif price <= lowest10.iloc[i] and close.iloc[i] < ema20.iloc[i]:
                sig = -1
        elif strategy == "mean_reversion":
            if rsi.iloc[i] < 30 and price > ema20.iloc[i]:
                sig = 1
            elif rsi.iloc[i] > 70 and price < ema20.iloc[i]:
                sig = -1
        elif strategy == "macd":
            macd_line = macd.macd().iloc[i]
            signal_line = macd.macd_signal().iloc[i]
            if macd_line > signal_line and macd_line > 0:
                sig = 1
            elif macd_line < signal_line and macd_line < 0:
                sig = -1
        elif strategy == "buy_and_hold":
            sig = 1 if i == 50 else 0
        signals.iloc[i] = sig
    return signals


def backtest(
    df: pd.DataFrame,
    strategy: str,
    initial_cash: float,
    risk_pct: float,
    stop_loss_atr: float,
    commission: float = 0.0,
) -> dict:
    signals = _signal_series(df, strategy)
    d = _prep(df)
    close = d["close"]
    high = d["high"]
    low = d["low"]
    atr = AverageTrueRange(high, low, close, window=14).average_true_range()

    cash = initial_cash
    position = 0
    entry_price = 0.0
    entry_idx = 0
    shares = 0.0
    stop = 0.0
    trades = []
    equity_curve = []
    peak = initial_cash
    max_dd = 0.0

    for i in range(1, len(df)):
        price = close.iloc[i]
        a = atr.iloc[i] if not pd.isna(atr.iloc[i]) else atr.dropna().iloc[-1]
        sig = signals.iloc[i]

        if position == 0:
            if sig == 1:
                entry_price = price
                entry_idx = i
                risk_amount = cash * (risk_pct / 100.0)
                stop_distance = a * stop_loss_atr
                if stop_distance <= 0 or price <= 0:
                    continue
                shares = risk_amount / stop_distance
                position_value = shares * price
                if position_value > cash:
                    shares = cash / price
                position = 1
                stop = entry_price - stop_distance
        else:
            exit_price = None
            if price <= stop:
                exit_price = price
            elif sig == -1:
                exit_price = price
            if exit_price is not None:
                gross = (exit_price - entry_price) * shares
                commission_cost = (entry_price + exit_price) * shares * commission
                pnl = gross - commission_cost
                cash += pnl
                trades.append(
                    {
                        "entry_time": str(df.index[entry_idx]),
                        "exit_time": str(df.index[i]),
                        "entry_price": round(entry_price, 4),
                        "exit_price": round(exit_price, 4),
                        "shares": round(shares, 4),
                        "pnl": round(pnl, 2),
                        "return_pct": round((exit_price - entry_price) / entry_price * 100, 4),
                        "side": "long",
                    }
                )
                position = 0
                shares = 0.0

        current_equity = cash + (shares * price if position else 0)
        equity_curve.append({"time": str(df.index[i]), "equity": round(current_equity, 2)})
        if current_equity > peak:
            peak = current_equity
        dd = (peak - current_equity) / peak if peak else 0.0
        if dd > max_dd:
            max_dd = dd

    if position != 0:
        exit_price = float(close.iloc[-1])
        gross = (exit_price - entry_price) * shares
        commission_cost = (entry_price + exit_price) * shares * commission
        pnl = gross - commission_cost
        cash += pnl
        trades.append(
            {
                "entry_time": str(df.index[entry_idx]),
                "exit_time": str(df.index[-1]),
                "entry_price": round(entry_price, 4),
                "exit_price": round(exit_price, 4),
                "shares": round(shares, 4),
                "pnl": round(pnl, 2),
                "return_pct": round((exit_price - entry_price) / entry_price * 100, 4),
                "side": "long",
            }
        )
        position = 0
        shares = 0.0

    total_return = (cash - initial_cash) / initial_cash * 100.0 if initial_cash else 0.0
    pnl_series = [t["pnl"] for t in trades]
    wins = [p for p in pnl_series if p > 0]
    losses = [p for p in pnl_series if p < 0]
    win_rate = (len(wins) / len(pnl_series) * 100.0) if pnl_series else 0.0
    profit_factor = (sum(wins) / abs(sum(losses))) if losses else 0.0
    avg_trade = (sum(pnl_series) / len(pnl_series)) if pnl_series else 0.0

    return {
        "trades": trades,
        "equity": equity_curve,
        "metrics": {
            "total_return_pct": round(total_return, 2),
            "win_rate": round(win_rate, 2),
            "profit_factor": round(profit_factor, 2),
            "avg_trade_pct": round(avg_trade / initial_cash * 100, 4) if initial_cash else 0.0,
            "max_drawdown_pct": round(max_dd * 100, 2),
            "num_trades": len(trades),
            "final_cash": round(cash, 2),
        },
    }
