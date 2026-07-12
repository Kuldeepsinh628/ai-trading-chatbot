import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.config import settings
from app.core.alerts import Watchlist
from app.core.analysis import analyze_symbol, get_ohlcv
from app.core.backtest import backtest as run_backtest
from app.core.future import advanced_analysis
from app.core.indicators import get_indicator_series
from app.core.journal import Journal
from app.core.position_sizing import calculate as calculate_size
from app.core.risk import calculate_risk, risk_reward
from app.core.chat_store import add as add_chat
from app.core.chat_store import clear as clear_chat
from app.core.chat_store import get_history as get_chat_history
from app.core.mentor import respond as mentor_respond
from app.core.scoring import score_symbol
from app.core.sentiment import aggregate_sentiment, analyze_news
from app.core.teach import get_books, get_lesson
from app.core.trade_plan import TradePlan as TradePlanRepo
from app.core.tradingview_ta import get_tradingview_signals
from app.data.factory import get_provider, list_providers
from app.data.tradingview import get_tradingview_symbol
from app.models.schemas import (
    Alert,
    BacktestRequest,
    ChatMessage,
    JournalEntry,
    OHLCVRequest,
    PositionSizeRequest,
    RiskCheckRequest,
    TradePlan,
    Watchlist as WatchlistModel,
)

router = APIRouter()

journal = Journal()
plan = TradePlanRepo()
watchlist = Watchlist()


@router.get("/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "providers": list_providers()}


@router.get("/providers")
async def providers():
    return {"providers": list_providers()}


@router.get("/search")
async def search(query: str, provider: str = Query(default=settings.DEFAULT_PROVIDER)):
    try:
        prov = get_provider(provider)
        return {"results": prov.search(query)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/quote/{provider}/{symbol}")
async def quote(
    symbol: str,
    provider: str = settings.DEFAULT_PROVIDER,
    interval: str = "1d",
    period: str = "3mo",
):
    try:
        return get_ohlcv(symbol, provider, interval, period)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/analyze/{symbol}")
async def analyze(
    symbol: str,
    provider: str = Query(default=settings.DEFAULT_PROVIDER),
    interval: str = Query(default="1d"),
    period: str = Query(default="3mo"),
):
    try:
        return analyze_symbol(symbol, provider, interval, period)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/backtest")
async def backtest(req: BacktestRequest):
    try:
        prov = get_provider(req.provider or settings.DEFAULT_PROVIDER)
        df = prov.fetch_ohlcv(req.symbol, req.interval, req.period)
        result = run_backtest(df, req.strategy, req.initial_cash, req.risk_pct, req.stop_loss_atr or 1.5, req.commission)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/position-size")
async def position_size(req: PositionSizeRequest):
    try:
        return calculate_size(
            account=req.account,
            risk_pct=req.risk_pct,
            entry=req.entry,
            stop=req.stop,
            target=req.target,
            method=req.method,
            atr=req.atr,
            win_rate=req.win_rate,
            avg_win=req.avg_win,
            avg_loss=req.avg_loss,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/risk-check")
async def risk_check(req: RiskCheckRequest):
    return calculate_risk(
        account=req.account,
        win_rate=req.win_rate,
        avg_win=req.avg_win,
        avg_loss=req.avg_loss,
        risk_per_trade=req.risk_per_trade,
        iterations=req.iterations,
    )


@router.get("/journal")
async def get_journal():
    return {"entries": journal.list(), "stats": journal.stats()}


@router.post("/journal")
async def add_journal(entry: JournalEntry):
    return journal.add(entry.dict(exclude_none=True))


@router.get("/journal/stats")
async def journal_stats():
    return journal.stats()


@router.delete("/journal/{entry_id}")
async def delete_journal(entry_id: str):
    if journal.delete(entry_id):
        return {"ok": True}
    raise HTTPException(status_code=404, detail="Entry not found")


@router.get("/plan")
async def get_plan():
    return plan.get()


@router.post("/plan")
async def save_plan(req: TradePlan):
    return plan.update(req.dict(exclude_none=True))


@router.get("/watchlist")
async def get_watchlist():
    return {"symbols": watchlist.symbols(), "alerts": watchlist.list_alerts()}


@router.post("/watchlist")
async def set_watchlist(req: WatchlistModel):
    for s in req.symbols:
        watchlist.add_symbol(s)
    return {"symbols": watchlist.symbols()}


@router.delete("/watchlist/{symbol}")
async def remove_watchlist_symbol(symbol: str):
    watchlist.remove_symbol(symbol)
    return {"symbols": watchlist.symbols()}


@router.post("/alerts")
async def add_alert(req: Alert):
    return watchlist.add_alert(req.dict(exclude_none=True))


@router.get("/alerts")
async def get_alerts():
    return {"alerts": watchlist.list_alerts()}


@router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str):
    if watchlist.delete_alert(alert_id):
        return {"ok": True}
    raise HTTPException(status_code=404, detail="Alert not found")


@router.get("/scan")
async def scan(
    symbols: str = Query(default="AAPL,MSFT,GOOGL,AMZN,TSLA"),
    provider: str = Query(default=settings.DEFAULT_PROVIDER),
    interval: str = Query(default="1d"),
    period: str = Query(default="3mo"),
):
    results = []
    for symbol in symbols.split(","):
        symbol = symbol.strip().upper()
        if not symbol:
            continue
        try:
            prov = get_provider(provider)
            df = prov.fetch_ohlcv(symbol, interval, period)
            quote = prov.fetch_quote(symbol)
            sentiment = aggregate_sentiment(symbol)
            regime = advanced_analysis(df)["regime"]
            score = score_symbol(df, sentiment=sentiment)
            results.append(
                {
                    "symbol": symbol,
                    "provider": provider,
                    "price": quote["price"],
                    "composite_score": score["composite_score"],
                    "recommendation": score["recommendation"],
                    "regime": regime.get("regime", "unknown"),
                }
            )
        except Exception:
            continue
    return {"results": sorted(results, key=lambda x: x["composite_score"], reverse=True)}


@router.get("/news/{symbol}")
async def news(symbol: str, max_items: int = 10):
    return {"news": analyze_news(symbol, max_items)}


@router.get("/tradingview/signals/{symbol}")
async def tradingview_signals(
    symbol: str,
    exchange: str = Query(default=None),
    screener: str = Query(default=None),
    interval: str = Query(default="1d"),
):
    try:
        return get_tradingview_signals(symbol, exchange, screener, interval)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tradingview/widget-symbol")
async def tradingview_widget_symbol(symbol: str = Query(...), provider: str = Query(default="yfinance")):
    return {"tradingview_symbol": get_tradingview_symbol(symbol, provider)}


@router.get("/teach/books")
async def teach_books():
    return {"books": get_books()}


@router.get("/teach/lesson/{book_id}")
async def teach_lesson(book_id: str):
    return get_lesson(book_id)


@router.get("/chat")
async def chat_history():
    return {"history": get_chat_history()}


@router.post("/chat")
async def chat(req: ChatMessage):
    context = {
        "plan": plan.get(),
        "journal_stats": journal.stats(),
    }
    reply = mentor_respond(req.message, req.mode, context)
    add_chat("user", req.message, reply)
    return reply


@router.delete("/chat")
async def chat_clear():
    clear_chat()
    return {"ok": True}
