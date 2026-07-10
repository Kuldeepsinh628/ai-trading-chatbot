import warnings
from typing import Optional

import yfinance as yf
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

warnings.filterwarnings("ignore")

_analyzer = SentimentIntensityAnalyzer()


def _extract_text(item: dict) -> str:
    content = item.get("content") or item
    title = content.get("title") or ""
    summary = content.get("summary") or ""
    return f"{title} {summary}".strip()


def _sentiment(text: str) -> float:
    return _analyzer.polarity_scores(text)["compound"]


def analyze_news(symbol: str, max_items: int = 10) -> list[dict]:
    symbol = symbol.strip().upper()
    try:
        news = yf.Ticker(symbol).news or []
    except Exception:
        return []
    results = []
    for item in news[:max_items]:
        text = _extract_text(item)
        if not text:
            continue
        content = item.get("content") or item
        results.append(
            {
                "title": content.get("title", ""),
                "publisher": (content.get("provider") or {}).get("displayName", "Yahoo"),
                "published": content.get("pubDate", ""),
                "sentiment": round(_sentiment(text), 3),
                "url": (content.get("canonicalUrl") or {}).get("url"),
            }
        )
    return results


def aggregate_sentiment(symbol: str, max_items: int = 10) -> float:
    news = analyze_news(symbol, max_items)
    if not news:
        return 0.0
    return round(sum(n["sentiment"] for n in news) / len(news), 3)


def _fallback_text_sentiment(text: Optional[str]) -> float:
    if not text:
        return 0.0
    return round(_sentiment(text), 3)
