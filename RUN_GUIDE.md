# Local Run Guide  Trade Intelligence Terminal

This guide explains how to run the **Trade Intelligence Terminal** on your local laptop from a fresh clone or the provided zip.

---

## 1. Prerequisites

- Python **3.10 or higher** (check with `python --version` or `python3 --version`)
- `pip` and `venv` installed
- A modern web browser (Chrome / Firefox / Edge)
- (Optional) Internet access for real-time market data

---

## 2. Get the software

### Option A  using the zip file

```bash
unzip ai-trading-chatbot.zip
cd ai-trading-chatbot
```

### Option B  from GitHub

```bash
git clone <repository-url>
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

This installs FastAPI, Uvicorn, yfinance, pandas, scikit-learn, TA, VADER, and broker SDKs.

---

## 5. Set optional broker credentials

The app works without credentials (yfinance or mock providers). To use live Indian broker data, export the variables before running:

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

---

## 6. Run the server

```bash
python run.py
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

---

## 7. Open the app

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
| `angel_one` | NSE/BSE live data | Angel One credentials |
| `upstox` | NSE/BSE live data | Upstox access token |
| `mock` | Offline testing | None |

For Indian symbols use `RELIANCE` with `yfinance` / `angel_one` / `upstox`. The app automatically tries `.NS` and `.BO` suffixes for yfinance.

For crypto use `BTC-USD` or `ETH-USD` with `coinbase` or `yfinance`.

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

---

## 10. Stopping the app

Press `Ctrl + C` in the terminal.

---

## 11. Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError` | Re-run `pip install -r requirements.txt` inside the venv |
| Port `8000` already in use | Run `python run.py` with `--port 8001` or kill the other process |
| `Out of range float values are not JSON compliant` | This was fixed; ensure you are on the latest branch |
| No live prices for broker | Check credentials and that the token is not expired |
| `RELIANCE` fails with yfinance | The app auto-tries `RELIANCE.NS` and `RELIANCE.BO` |

---

## 12. Files & folders

- `run.py`  entry point
- `app/main.py`  FastAPI app
- `app/api/`  REST + WebSocket endpoints
- `app/core/`  analysis, indicators, risk, backtest, etc.
- `app/data/`  data providers (yfinance, coinbase, angel_one, upstox, mock)
- `app/static/`  frontend HTML / CSS / JS
- `data/`  local JSON files (created at runtime)

---

## 13. License

MIT
