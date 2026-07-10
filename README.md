# Trade Intelligence Terminal

A local, full-stack trading analysis system built from the principles of the classic trading and psychology books in your request. It fetches real-time market prices, runs technical analysis, scores opportunities, manages risk, tracks a journal, and includes several futuristic AI/ML modules.

## Supported Data Providers

- **yfinance** (default): stocks, ETFs, crypto, indices. OHLCV is delayed/free tier.
- **coinbase**: crypto spot real-time data over WebSocket and public REST API.
- **mock**: synthetic data for offline testing.

## Tech Stack

- Python 3.10+
- FastAPI + WebSocket
- lightweight-charts (frontend)
- Tailwind CSS (CDN)
- pandas, numpy, scikit-learn, ta, vaderSentiment, yfinance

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
│   │   ├── mock.py
│   │   └── factory.py
│   ├── models/
│   │   └── schemas.py
│   └── static/
│       ├── index.html
│       ├── css/style.css
│       └── js/app.js
└── data/
    ├── journal.json
    ├── trading_plan.json
    └── watchlist.json
```

## API Highlights

- `GET /api/health`
- `GET /api/analyze/{symbol}?provider=yfinance&interval=1d&period=3mo`
- `GET /api/quote/{provider}/{symbol}?interval=1d&period=3mo`
- `POST /api/position-size`
- `POST /api/risk-check`
- `POST /api/backtest`
- `GET/POST /api/journal`
- `GET/POST /api/plan`
- `GET/POST /api/alerts`
- `GET /api/scan?symbols=AAPL,MSFT,...`
- `WebSocket /ws` - subscribe with `{"action":"subscribe","symbol":"BTC-USD","provider":"coinbase"}`

## Notes

- Real-time for stocks via yfinance is delayed (typical free tier).
- For true live crypto prices, use `coinbase` provider.
- Data files are stored locally in `data/`.

## License

MIT
