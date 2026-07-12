import re
from datetime import datetime

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()


QUOTES = {
    "trading_in_the_zone": [
        "The market is not personal. It does not know you are in a trade.",
        "Trade the process, not the outcome. Any single trade can lose.",
        "When you fully accept the risk, you remove the fear.",
    ],
    "market_wizards": [
        "The first rule of trading is to cut losses quickly.",
        "There is no holy grail. Adapt your method to the market.",
        "Your best teacher is your own record of trades.",
    ],
    "new_trading_for_a_living": [
        "Do not risk more than 2% of your account on a single trade.",
        "Keep a trading diary. Your own data is your best coach.",
        "The Triple Screen: trend, oscillator, entry.",
    ],
    "reminiscences": [
        "It never was my thinking that made the big money for me. It was always my sitting.",
        "There is only one side to the stock market: the right side.",
        "The market is never wrong; opinions often are.",
    ],
    "oneil_canslim": [
        "Buy the strongest stocks in the strongest sectors.",
        "CANSLIM: Current earnings, Annual growth, New products, Supply, Leaders, Institutional, Market.",
        "Cut losses at 7-8% below your buy point.",
    ],
    "minervini_breakout": [
        "Only buy stocks in a strong uptrend.",
        "Look for volatility contraction patterns before a breakout.",
        "Buy at the pivot, not after the stock has already extended.",
    ],
    "nison_candlestick": [
        "A candlestick pattern must be used in context.",
        "Confirmation is required. Wait for the next bar.",
        "The trend, support, and volume tell the real story.",
    ],
    "trend_following_covel": [
        "Don't predict. Follow the trend.",
        "Many small losses are fine if the winners are large.",
        "Risk management is the only edge.",
    ],
    "tharp_freedom": [
        "Expectancy is what matters over the long run.",
        "Position sizing is the key to financial freedom.",
        "You are the most important variable in your system.",
    ],
    "technical_analysis_murphy": [
        "The trend is your friend.",
        "Volume confirms the trend.",
        "Price is the final arbiter.",
    ],
}


def _sentiment(text: str) -> str:
    scores = _analyzer.polarity_scores(text)
    if scores["compound"] <= -0.2:
        return "negative"
    if scores["compound"] >= 0.2:
        return "positive"
    return "neutral"


def _extract_symbol(text: str) -> str | None:
    for word in re.findall(r"\b[A-Z]{1,5}(?:\.[A-Z]{2,4})?\b", text):
        if word not in {"I", "AM", "IS", "IT", "US", "UK", "USD", "CAN", "SLIM", "VCP", "RSI", "MACD", "ADX", "EMA", "SMA", "BB", "ATR"}:
            return word
    return None


def _first_quote(book: str) -> str:
    return QUOTES.get(book, QUOTES["trading_in_the_zone"])[0]


def respond(message: str, mode: str = "coach", context: dict | None = None) -> dict:
    message = (message or "").strip()
    lowered = message.lower()
    sentiment = _sentiment(message)
    symbol = _extract_symbol(message)
    context = context or {}

    plan = context.get("plan", {})
    journal_stats = context.get("journal_stats", {})

    # Market / symbol mode
    if mode == "market" or symbol:
        if not symbol:
            return {
                "response": "Which symbol would you like me to analyze? Type it clearly, e.g. AAPL, RELIANCE, BTC-USD.",
                "suggested_action": "Enter a symbol and check the Dashboard or TradingView tab.",
            }
        try:
            from app.core.tradingview_ta import get_tradingview_signals
            sig = get_tradingview_signals(symbol)
            rec = sig.get("recommendation", "N/A")
            color = "bullish" if "BUY" in rec else "bearish" if "SELL" in rec else "neutral"
            return {
                "response": (
                    f"TradingView signals for {symbol}: {rec} on {sig.get('exchange', '?')}. "
                    f"Oscillator view: {sig.get('oscillators', {}).get('RECOMMENDATION', 'N/A')}. "
                    f"Moving averages: {sig.get('moving_averages', {}).get('RECOMMENDATION', 'N/A')}. "
                    f"Remember, a signal is not a trade. Define your stop and position size before acting."
                ),
                "suggested_action": "Go to Risk & Size to set stop and calculate shares.",
            }
        except Exception as e:
            return {
                "response": f"I could not fetch signals for {symbol}: {e}. Try a different exchange or symbol.",
                "suggested_action": "Use the Dashboard to analyze the symbol.",
            }

    # Journal review mode
    if mode == "journal":
        total = journal_stats.get("total_trades", 0)
        win_rate = journal_stats.get("win_rate", 0)
        avg_r = journal_stats.get("avg_r", 0)
        discipline = journal_stats.get("discipline_pct", 0)
        return {
            "response": (
                f"Your journal shows {total} trades, {win_rate:.1f}% win rate, {avg_r:.2f} average R, and {discipline:.1f}% discipline. "
                + (
                    "Discipline is strong. Keep following the plan."
                    if discipline >= 80
                    else "Work on discipline. Review trades where you deviated from the plan."
                )
                + " Van Tharp reminds us: you are the most important variable in your system."
            ),
            "suggested_action": "Open the Journal tab and add a lesson for your last trade.",
        }

    # Own mind / specific emotional states
    if any(w in lowered for w in ["fear", "scared", "afraid", "nervous", "anxiety", "anxious", "stress"]):
        return {
            "response": (
                "Fear in trading usually means you are risking too much or you have not fully accepted the risk. "
                f"{_first_quote('trading_in_the_zone')} Reduce position size until the feeling disappears, then execute your plan."
            ),
            "suggested_action": "Check your position size and stop in the Risk & Size tab.",
        }

    if any(w in lowered for w in ["greed", "fomo", "fear of missing", "missing out", "chase", "chasing"]):
        return {
            "response": (
                "FOMO and greed make you buy extended moves. Elder warns: never risk more than 2% on a trade. "
                f"{_first_quote('oneil_canslim')} Wait for a proper setup and a clear stop."
            ),
            "suggested_action": "Set a buy limit and stop. Do not chase.",
        }

    if any(w in lowered for w in ["revenge", "angry", "frustrated", "pissed", "mad", "loss after loss", "keep losing"]):
        return {
            "response": (
                "Revenge trading is the fastest way to destroy an account. Schwager found that all Market Wizards cut losses quickly. "
                f"{_first_quote('market_wizards')} Step away, reset, and return only when you can follow the plan."
            ),
            "suggested_action": "Stop trading for the session. Review your Trading Plan.",
        }

    if any(w in lowered for w in ["overconfident", "can't lose", "easy", "killing it", "genius", "invincible"]):
        return {
            "response": (
                "Overconfidence is dangerous. The market can humble anyone. "
                f"{_first_quote('reminiscences')} Respect your stops and keep position sizing consistent."
            ),
            "suggested_action": "Review your risk and ensure it has not increased after a winning streak.",
        }

    if any(w in lowered for w in ["discipline", "plan", "rules", "followed", "strayed", "deviated"]):
        return {
            "response": (
                "Discipline is the bridge between strategy and results. "
                f"{_first_quote('new_trading_for_a_living')} Mark every trade in the journal and grade your discipline."
            ),
            "suggested_action": "Open the Journal tab and review your last trade.",
        }

    if any(w in lowered for w in ["risk", "stop loss", "stop", "position size", "sizing"]):
        max_risk = plan.get("max_risk_per_trade", 1.0)
        return {
            "response": (
                f"Your plan limits risk to {max_risk}% per trade. Tharp teaches that position sizing is the key to financial freedom. "
                f"{_first_quote('tharp_freedom')} If a trade does not offer a clear stop, skip it."
            ),
            "suggested_action": "Use the Risk & Size tab to calculate the exact position size.",
        }

    if any(w in lowered for w in ["trend", "breakout", "setup", "entry", "support", "resistance", "pattern", "candle", "doji", "hammer", "engulfing"]):
        return {
            "response": (
                "Technical analysis must be used in context. Murphy says the trend is your friend, and Nison says candle patterns need confirmation. "
                f"{_first_quote('technical_analysis_murphy')} Use the Dashboard to confirm the trend, regime, and pattern."
            ),
            "suggested_action": "Check the Dashboard for trend, indicators, and candle patterns.",
        }

    if any(w in lowered for w in ["expectancy", "win rate", "probability", "edge", "system"]):
        return {
            "response": (
                "A positive expectancy system and proper position sizing make you profitable. "
                f"{_first_quote('tharp_freedom')} Track your win rate and average R in the Journal."
            ),
            "suggested_action": "Review your journal stats and use the Risk Check tab.",
        }

    # General coach / own mind
    if sentiment == "negative":
        return {
            "response": (
                "I hear a lot of negative emotion. Trading is a probability game, and one result does not define you. "
                f"{_first_quote('trading_in_the_zone')} What is the smallest step you can take right now to return to your plan?"
            ),
            "suggested_action": "Write down your current state and the trade setup in the Journal.",
        }

    if sentiment == "positive":
        return {
            "response": (
                "I like the positive energy. Stay humble. Elder reminds us to follow the 2% and 6% rules even when winning. "
                f"{_first_quote('new_trading_for_a_living')} Keep doing what works and keep records."
            ),
            "suggested_action": "Review your journal for the last few winning trades.",
        }

    return {
        "response": (
            "I am listening. Tell me more about the trade, the fear, or the setup. "
            f"{_first_quote('trading_in_the_zone')} The better you understand your own mind, the better you trade."
        ),
        "suggested_action": "Try asking about a symbol, risk, or a specific emotion.",
    }
