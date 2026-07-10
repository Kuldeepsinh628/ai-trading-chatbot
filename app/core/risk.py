import numpy as np


def monte_carlo_risk_of_ruin(
    account: float,
    win_rate: float,
    avg_win: float,
    avg_loss: float,
    risk_per_trade: float,
    iterations: int = 1000,
    num_trades: int = 1000,
) -> dict:
    risk_pct = risk_per_trade / 100.0
    ruin_level = account * 0.5
    max_drawdowns = []
    ruined = 0
    end_equities = []

    for _ in range(iterations):
        equity = account
        peak = account
        max_dd = 0.0
        for _ in range(num_trades):
            if np.random.random() < win_rate:
                r = avg_win
            else:
                r = -avg_loss
            pnl = equity * risk_pct * r
            equity += pnl
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak
            if dd > max_dd:
                max_dd = dd
            if equity <= ruin_level:
                ruined += 1
                break
        end_equities.append(equity)
        max_drawdowns.append(max_dd)

    return {
        "risk_of_ruin_pct": ruined / iterations * 100.0,
        "max_drawdown_sim": float(np.mean(max_drawdowns)) * 100.0,
        "final_equity_mean": float(np.mean(end_equities)),
        "final_equity_median": float(np.median(end_equities)),
    }


def kelly_criterion(win_rate: float, avg_win: float, avg_loss: float) -> float:
    if avg_loss <= 0:
        return 0.0
    b = avg_win / avg_loss
    q = 1.0 - win_rate
    f = (b * win_rate - q) / b
    return max(0.0, min(0.5, f)) * 100.0


def optimal_f(trades: list[float]) -> float:
    if not trades:
        return 0.0
    best_f = 0.0
    best_geo = -1e9
    for f in np.linspace(0.01, 0.5, 50):
        returns = [1 + f * t for t in trades]
        if any(r <= 0 for r in returns):
            continue
        geo = np.exp(np.mean(np.log(returns)))
        if geo > best_geo:
            best_geo = geo
            best_f = f
    return best_f * 100.0


def risk_reward(entry: float, stop: float, target: float) -> dict:
    risk = abs(entry - stop)
    reward = abs(target - entry)
    rr = reward / risk if risk else 0.0
    return {
        "risk": risk,
        "reward": reward,
        "risk_reward": rr,
        "r_multiple": rr,
    }


def calculate_risk(
    account: float,
    win_rate: float,
    avg_win: float,
    avg_loss: float,
    risk_per_trade: float,
    iterations: int = 1000,
) -> dict:
    mc = monte_carlo_risk_of_ruin(
        account, win_rate, avg_win, avg_loss, risk_per_trade, iterations
    )
    kelly = kelly_criterion(win_rate, avg_win, avg_loss)
    sample_trades = [avg_win if np.random.random() < win_rate else -avg_loss for _ in range(100)]
    opt_f = optimal_f(sample_trades)
    recommended = min(kelly / 2.0, opt_f / 2.0, 2.0)
    return {
        "risk_of_ruin_pct": mc["risk_of_ruin_pct"],
        "max_drawdown_sim": mc["max_drawdown_sim"],
        "kelly_pct": kelly,
        "optimal_f_pct": opt_f,
        "recommended_risk_pct": round(recommended, 2),
    }
