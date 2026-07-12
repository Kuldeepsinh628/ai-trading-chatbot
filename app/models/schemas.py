from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class TimeSeriesPoint(BaseModel):
    time: int
    open: float
    high: float
    low: float
    close: float
    volume: float


class OHLCVRequest(BaseModel):
    symbol: str
    provider: Optional[str] = Field(default=None)
    interval: str = Field(default="1d")
    period: str = Field(default="3mo")


class OHLCVResponse(BaseModel):
    symbol: str
    provider: str
    interval: str
    period: str
    data: list[TimeSeriesPoint]


class Indicators(BaseModel):
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    sma_200: Optional[float] = None
    ema_9: Optional[float] = None
    ema_21: Optional[float] = None
    ema_50: Optional[float] = None
    rsi_14: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    bb_upper: Optional[float] = None
    bb_middle: Optional[float] = None
    bb_lower: Optional[float] = None
    atr_14: Optional[float] = None
    adx_14: Optional[float] = None


class PatternSummary(BaseModel):
    recent: list[str]
    last: list[str]
    bullish_count: int
    bearish_count: int


class RegimeInfo(BaseModel):
    regime: str
    description: str
    volatility_regime: str
    trend_strength: float


class ScoreSummary(BaseModel):
    trend_score: float
    momentum_score: float
    breakout_score: float
    growth_score: float
    risk_score: float
    sentiment_score: float
    composite_score: float
    recommendation: str


class AdvancedInfo(BaseModel):
    forecast: dict
    anomaly: dict
    adaptive_size: dict
    optimal_f: dict
    regime: dict


class NewsItem(BaseModel):
    title: str
    publisher: str
    published: str
    sentiment: float
    url: Optional[str] = None


class AnalyzeResponse(BaseModel):
    symbol: str
    provider: str
    price: float
    change: Optional[float] = None
    change_pct: Optional[float] = None
    timestamp: str
    indicators: Indicators
    patterns: PatternSummary
    regime: RegimeInfo
    score: ScoreSummary
    advanced: dict
    news: list[NewsItem]


class PositionSizeRequest(BaseModel):
    account: float = Field(default=100_000.0)
    risk_pct: float = Field(default=1.0)
    entry: float
    stop: float
    target: float
    atr: Optional[float] = None
    method: Literal[
        "percent_risk", "atr", "fixed_fractional", "kelly", "volatility_target"
    ] = Field(default="percent_risk")
    win_rate: Optional[float] = None
    avg_win: Optional[float] = None
    avg_loss: Optional[float] = None


class PositionSizeResponse(BaseModel):
    shares: float
    position_value: float
    risk_amount: float
    reward: float
    risk_reward: float
    stop_distance_pct: float
    notes: str


class BacktestRequest(BaseModel):
    symbol: str
    provider: Optional[str] = None
    interval: str = Field(default="1d")
    period: str = Field(default="1y")
    strategy: Literal[
        "trend", "breakout", "mean_reversion", "macd", "buy_and_hold"
    ] = Field(default="trend")
    initial_cash: float = Field(default=100_000.0)
    risk_pct: float = Field(default=1.0)
    commission: float = Field(default=0.0)
    stop_loss_atr: Optional[float] = Field(default=1.5)


class BacktestTrade(BaseModel):
    entry_time: str
    exit_time: Optional[str]
    entry_price: float
    exit_price: Optional[float]
    shares: float
    pnl: float
    return_pct: float
    side: str


class BacktestResponse(BaseModel):
    trades: list[BacktestTrade]
    equity: list[dict[str, Any]]
    metrics: dict[str, Any]


class JournalEntry(BaseModel):
    id: Optional[str] = None
    date: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    symbol: str
    direction: Literal["long", "short"]
    entry: float
    exit: Optional[float] = None
    stop: float
    target: float
    quantity: float
    pnl: Optional[float] = None
    r_multiple: Optional[float] = None
    emotional_state: str = ""
    discipline_check: bool = False
    lessons: str = ""
    setup: str = ""


class JournalStats(BaseModel):
    total_trades: int
    win_rate: float
    avg_r: float
    net_pnl: float
    expectancy: float
    discipline_pct: float


class TradePlan(BaseModel):
    max_risk_per_trade: float = Field(default=1.0)
    max_portfolio_heat: float = Field(default=6.0)
    max_positions: int = Field(default=5)
    daily_loss_limit: float = Field(default=2.0)
    weekly_loss_limit: float = Field(default=5.0)
    goal: str = ""
    rules: str = ""
    strategies: str = ""


class Alert(BaseModel):
    id: Optional[str] = None
    symbol: str
    provider: Optional[str] = None
    condition: Literal["above", "below"]
    price: float
    active: bool = True


class ScanResult(BaseModel):
    symbol: str
    provider: str
    price: float
    composite_score: float
    recommendation: str
    regime: str


class RiskCheckRequest(BaseModel):
    account: float = Field(default=100_000.0)
    win_rate: float = Field(default=0.5)
    avg_win: float = Field(default=1.0)
    avg_loss: float = Field(default=1.0)
    risk_per_trade: float = Field(default=1.0)
    iterations: int = Field(default=1000)


class RiskCheckResponse(BaseModel):
    risk_of_ruin_pct: float
    max_drawdown_sim: float
    kelly_pct: float
    optimal_f_pct: float
    recommended_risk_pct: float


class Watchlist(BaseModel):
    symbols: list[str]


class WSMessage(BaseModel):
    action: Literal["subscribe", "unsubscribe", "ping", "set_provider"]
    symbol: Optional[str] = None
    provider: Optional[str] = None


class ChatMessage(BaseModel):
    message: str
    mode: Literal["coach", "mind", "market", "journal"] = Field(default="coach")


class ChatResponse(BaseModel):
    response: str
    suggested_action: Optional[str] = None
