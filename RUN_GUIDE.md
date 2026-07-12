# Local Run Guide — Trade Intelligence Terminal

This guide explains how to run the **Trade Intelligence Terminal** on your local PC and connect it to the Internet.

---

## 1. Prerequisites

- Python **3.10 or higher** (check with `python --version` or `python3 --version`)
- `pip` and `venv` installed
- A modern web browser (Chrome / Firefox / Edge)
- Internet access for real-time market data, TradingView widgets, and external APIs

---

## 2. Get the software

### Option A — using the zip file

```bash
unzip ai-trading-chatbot.zip
cd ai-trading-chatbot
```

### Option B — from GitHub

```bash
git clone https://github.com/Kuldeepsinh628/ai-trading-chatbot.git
cd ai-trading-chatbot
```

---

## 3. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
```

---

## 4. Install dependencies

```bash
pip install -r requirements.txt
```

This installs FastAPI, Uvicorn, yfinance, pandas, scikit-learn, TA, VADER, broker SDKs, and TradingView libraries (`tvdatafeed-enhanced`, `tradingview-ta`).

---

## 5. Set optional broker / data credentials

The app works without credentials. To use a live Indian broker, export the variables before running:

### Angel One

```bash
export ANGELONE_API_KEY="your_api_key"
export ANGELONE_CLIENT_ID="your_client_id"
export ANGELONE_PASSWORD="your_password"
export ANGELONE_TOTP_SECRET="your_totp_secret"
```

### Upstox

```bash
export UPSTOX_ACCESS_TOKEN="your_access_token"
```

On Windows, use `set` instead of `export`:

```cmd
set ANGELONE_API_KEY=your_api_key
```

### TradingView

No credentials are required for the `tradingview` provider. It uses free anonymous data feeds from `tvDatafeed` and `tradingview-ta`.

---

## 6. Run the server

```bash
python run.py
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

The app binds to `0.0.0.0:8000`, so it is reachable from other devices on your local network.

---

## 7. Open the app locally

In your browser go to:

```
http://localhost:8000
```

The dashboard loads automatically with `AAPL`.

---

## 8. How to use each provider

| Provider | Best for | Requirements |
|----------|----------|--------------|
| `yfinance` | Stocks, ETFs, crypto, indices | None |
| `coinbase` | Crypto real-time | None |
| `tradingview` | Stocks and crypto via TradingView free feeds | None |
| `angel_one` | NSE/BSE live data | Angel One credentials |
| `upstox` | NSE/BSE live data | Upstox access token |
| `mock` | Offline testing | None |

For Indian symbols use `RELIANCE` with `yfinance`, `angel_one`, `upstox`, or `tradingview`. The app automatically tries `.NS` and `.BO` suffixes for `yfinance` and maps to `NSE:RELIANCE` for TradingView.

For crypto use `BTC-USD` or `ETH-USD` with `coinbase`, `yfinance`, or `tradingview`.

---

## 9. App tabs

- **Dashboard**: analyze any symbol, view chart, indicators, score, regime, and forecast.
- **Real-Time**: subscribe to live price feeds via WebSocket.
- **Risk & Size**: calculate position size and run risk checks.
- **Backtest**: run strategy backtests on historical data.
- **Journal**: record and review trades.
- **Plan**: edit your trading plan and risk rules.
- **Scanner**: scan a list of symbols.
- **Alerts**: set price alerts.
- **TradingView**: full TradingView chart widget plus TradingView technical analysis signals.
- **Teach**: book lessons, principles, and quizzes from the 10 trading books.
- **Mind Chat**: chat with your own trading mentor that uses the book principles.
- **Pine Scripts**: copy Pine Script v5 indicators based on the book strategies.

---

## 10. Connect to the Internet

The app is local-first, but every module that needs market data talks to the Internet automatically. Below are the ways to share your local app with the Internet or access it from outside.

### A. Built-in Devin expose (if you are running in Devin)

The app can be exposed with a public URL:

```bash
# The Devin environment exposes the port and returns a URL.
# The exact command is provided by your Devin session.
```

Once exposed, you can open the URL in any browser. It is a temporary tunnel tied to the running session.

### B. ngrok tunnel

Install [ngrok](https://ngrok.com/), then run:

```bash
ngrok http 8000
```

Copy the `https://...` forwarding URL and open it in your browser.

### C. Cloudflare Tunnel

Install `cloudflared`, then run:

```bash
cloudflared tunnel --url http://localhost:8000
```

Copy the URL shown in the terminal.

### D. Router / home network

If your PC has a public IP and your router forwards port `8000` to your PC, you can access the app at:

```
http://YOUR_PUBLIC_IP:8000
```

Make sure your firewall allows inbound TCP on port `8000`.

---

## 11. Stopping the app

Press `Ctrl + C` in the terminal.

---

## 12. Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError` | Re-run `pip install -r requirements.txt` inside the venv |
| Port `8000` already in use | Run `python run.py --port 8001` or kill the other process |
| TradingView widget shows "symbol not found" | Use the correct exchange prefix, e.g. `NASDAQ:AAPL`, `NSE:RELIANCE`, `BINANCE:BTCUSDT` |
| TradingView provider is slow or empty | `tvdatafeed` uses free data; try a different symbol or fall back to `yfinance` |
| No live prices for broker | Check credentials and that the token is not expired |
| `RELIANCE` fails with yfinance | The app auto-tries `RELIANCE.NS` and `RELIANCE.BO` |

---

## 13. Files & folders

- `run.py` — entry point
- `app/main.py` — FastAPI app
- `app/api/` — REST + WebSocket endpoints
- `app/core/` — analysis, indicators, risk, backtest, teach, mentor, pine, etc.
- `app/data/` — data providers (yfinance, coinbase, angel_one, upstox, tradingview, mock)
- `app/static/` — frontend HTML / CSS / JS / Pine scripts
- `data/` — local JSON files (created at runtime)

---

## 14. License

MIT
