# Trade Intelligence Terminal

A local, full-stack trading analysis system built from the principles of the classic trading and psychology books in your request. It fetches real-time market prices, runs technical analysis, scores opportunities, manages risk, tracks a journal, and includes several futuristic AI/ML modules.

## Supported Data Providers

- **yfinance** (default): stocks, ETFs, crypto, indices. OHLCV is delayed/free tier.
- **coinbase**: crypto spot real-time data over WebSocket and public REST API.
- **tradingview**: real-time stock and crypto data plus technical analysis from TradingView free feeds.
- **angel_one**: connect to Angel One SmartAPI (Indian broker) for NSE/BSE live data and order execution.
- **upstox**: connect to Upstox API (Indian broker) for NSE/BSE live data and order execution.
- **mock**: synthetic data for offline testing.

## Tech Stack

- Python 3.10+
- FastAPI + WebSocket
- lightweight-charts (frontend)
- Tailwind CSS (CDN)
- pandas, numpy, scikit-learn, ta, vaderSentiment, yfinance
- tvdatafeed-enhanced, tradingview-ta (TradingView data)

## Features

- **Technical Analysis** (Murphy / Nison): SMA, EMA, RSI, MACD, Bollinger Bands, ATR, ADX, candlestick pattern recognition.
- **Trend Following** (Covel / Minervini): trend score, breakout score, ADX/EMA regime detection.
- **Growth Investing** (O'Neil): CANSLIM-style fundamentals score from yfinance.
- **Risk & Position Sizing** (Tharp / Elder): percent risk, ATR-based, Kelly, fixed fractional, volatility targeting, Monte Carlo risk of ruin.
- **Backtesting Engine**: trend, breakout, mean reversion, MACD, and buy-and-hold strategies.
- **Trading Journal** (Douglas): record trades, emotions, discipline checks, expectancy, and R-multiples.
- **Trading Plan**: persistent plan with risk limits, rules, and strategies.
- **Real-time Prices**: WebSocket feed from yfinance polling and Coinbase.
- **Scanner & Alerts**: scan a list of symbols and set price alerts.
- **TradingView Integration**: embedded TradingView chart widget, TradingView data provider, and technical analysis signals.
- **Teach Module**: lessons, principles, and quizzes from the 10 trading books.
- **Mind Chat**: own-mind / trading mentor chatbot using the book principles.
- **Pine Scripts**: copy-and-paste Pine Script v5 indicators based on the book strategies.
- **Futuristic Modules**:
  - Ridge regression forecast
  - Isolation Forest anomaly detection
  - K-means market regime clustering
  - Volatility-targeted adaptive position sizing

## Quick Start

1. Install dependencies:

```bash
cd ai-trading-chatbot
pip install -r requirements.txt
```

2. Run the server:

```bash
python run.py
```

3. Open the app in your browser:

```
http://localhost:8000
```

The dashboard loads automatically for `AAPL`. Use the symbol input and provider dropdown to analyze any stock or crypto.

### Angel One / Upstox Setup

To use the Indian broker data providers, set the credentials in your environment:

```bash
# Angel One
export ANGELONE_API_KEY="your_api_key"
export ANGELONE_CLIENT_ID="your_client_id"
export ANGELONE_PASSWORD="your_password"
export ANGELONE_TOTP_SECRET="your_totp_secret"

# Upstox
export UPSTOX_ACCESS_TOKEN="your_access_token"
```

- Angel One: `ANGELONE_TOTP_SECRET` is the QR/secret shown on the SmartAPI TOTP page. Alternatively, you can set `ANGELONE_ACCESS_TOKEN` and `ANGELONE_FEED_TOKEN` directly after a manual login.
- Upstox: create an app in the Upstox developer console, complete the OAuth flow, and use the generated access token.
- If broker credentials are not configured, the provider falls back to `yfinance` (with `.NS` appended for NSE symbols) so the UI still works for preview.

## Project Structure

```
.
├── run.py
├── requirements.txt
├── config.py
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── routes.py
│   │   └── websocket.py
│   ├── core/
│   │   ├── analysis.py
│   │   ├── indicators.py
│   │   ├── candlestick.py
│   │   ├── regime.py
│   │   ├── scoring.py
│   │   ├── position_sizing.py
│   │   ├── risk.py
│   │   ├── backtest.py
│   │   ├── journal.py
│   │   ├── trade_plan.py
│   │   ├── sentiment.py
│   │   └── future.py
│   ├── data/
│   │   ├── base.py
│   │   ├── yfinance.py
│   │   ├── coinbase.py
│   │   ├── tradingview.py
│   │   ├── mock.py
│   │   ├── angel_one.py
│   │   ├── upstox.py
│   │   └── factory.py
│   ├── models/
│   │   └── schemas.py
│   └── static/
│       ├── index.html
│       ├── css/style.css
│       ├── js/app.js
│       └── pine/
└── data/
    ├── journal.json
    ├── trading_plan.json
    └── watchlist.json
```

## API Highlights

- `GET /api/health`
- `GET /api/analyze/{symbol}?provider=yfinance&interval=1d&period=3mo`
- `GET /api/quote/{provider}/{symbol}?interval=1d&period=3mo`
- `GET /api/tradingview/signals/{symbol}?interval=1d`
- `GET /api/tradingview/widget-symbol?symbol=AAPL&provider=yfinance`
- `GET /api/teach/books`
- `GET /api/teach/lesson/{book_id}`
- `GET /api/chat`
- `POST /api/chat` (message, mode)
- `POST /api/position-size`
- `POST /api/risk-check`
- `POST /api/backtest`
- `GET/POST /api/journal`
- `GET/POST /api/plan`
- `GET/POST /api/alerts`
- `GET /api/scan?symbols=AAPL,MSFT,...`
- `WebSocket /ws` - subscribe with `{"action":"subscribe","symbol":"BTC-USD","provider":"coinbase"}`

## Local Run Guide

See `RUN_GUIDE.md` for a detailed step-by-step guide to install, configure, and run the app on your local machine.

## Notes

- Real-time for stocks via yfinance is delayed (typical free tier).
- For true live crypto prices, use `coinbase` provider.
- Data files are stored locally in `data/`.

## License

MIT
