import asyncio
import json
from contextlib import suppress

import websockets
from fastapi import WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from app.config import settings
from app.core.alerts import Watchlist
from app.data.coinbase import _product_id as coinbase_product_id
from app.data.factory import get_provider

watchlist = Watchlist()


class ConnectionManager:
    def __init__(self):
        self.connections: set[WebSocket] = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        ws.subscriptions = set()
        self.connections.add(ws)

    def disconnect(self, ws: WebSocket):
        with suppress(KeyError):
            self.connections.remove(ws)

    async def send(self, ws: WebSocket, message: dict):
        try:
            if ws.client_state == WebSocketState.CONNECTED:
                await ws.send_json(message)
        except Exception:
            pass

    async def broadcast(self, message: dict, provider: str, symbol: str):
        key = f"{provider}:{symbol.upper()}"
        stale = []
        for ws in list(self.connections):
            try:
                subs = getattr(ws, "subscriptions", set())
                if subs and key not in subs:
                    continue
                if ws.client_state == WebSocketState.CONNECTED:
                    await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


class PollStream:
    """Poll any provider (yfinance, angel_one, upstox, mock, ...) for quotes."""

    def __init__(self, manager: "PriceFeedManager"):
        self.manager = manager
        self._providers: dict[str, object] = {}

    def _provider(self, name: str):
        if name not in self._providers:
            self._providers[name] = get_provider(name)
        return self._providers[name]

    async def run(self):
        while self.manager.running:
            for provider, symbols in list(self.manager.subscriptions.items()):
                if not symbols or provider == "coinbase":
                    continue
                try:
                    prov = self._provider(provider)
                except Exception:
                    continue
                tasks = [asyncio.to_thread(lambda s=s: (s, prov.fetch_quote(s))) for s in symbols]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for item in results:
                    if isinstance(item, Exception):
                        continue
                    original, q = item
                    if not q or not isinstance(q, dict):
                        continue
                    q["symbol"] = original.upper()
                    await self.manager.broadcast(q, provider, original)
                    for alert in watchlist.check_alerts(q["price"], original, provider):
                        await self.manager.broadcast_alert(alert, q["price"])
                        watchlist.deactivate(alert["id"])
            await asyncio.sleep(settings.REALTIME_REFRESH_SECONDS)


class CoinbaseStream:
    def __init__(self, manager: "PriceFeedManager"):
        self.manager = manager

    def _quote(self, data: dict) -> dict:
        product_id = data.get("product_id", "")
        price = float(data.get("price", 0))
        open_24h = float(data.get("open_24h", price) or price)
        change = price - open_24h
        return {
            "symbol": product_id,
            "provider": "coinbase",
            "price": price,
            "open": open_24h,
            "high": float(data.get("high_24h", price) or price),
            "low": float(data.get("low_24h", price) or price),
            "previous_close": open_24h,
            "change": change,
            "change_pct": (change / open_24h * 100) if open_24h else 0.0,
            "volume": float(data.get("volume_24h", 0) or 0),
            "timestamp": data.get("time"),
        }

    async def run(self):
        while self.manager.running:
            symbols = list(self.manager.subscriptions.get("coinbase", set()))
            if not symbols:
                await asyncio.sleep(1)
                continue
            product_ids = [coinbase_product_id(s) for s in symbols]
            try:
                async with websockets.connect(settings.COINBASE_WS_URL) as ws:
                    await ws.send(
                        json.dumps(
                            {
                                "type": "subscribe",
                                "product_ids": product_ids,
                                "channels": ["ticker"],
                            }
                        )
                    )
                    while self.manager.running:
                        try:
                            msg = await asyncio.wait_for(ws.recv(), timeout=1.0)
                        except asyncio.TimeoutError:
                            current = list(self.manager.subscriptions.get("coinbase", set()))
                            new_pids = [coinbase_product_id(s) for s in current]
                            if set(new_pids) != set(product_ids):
                                await ws.send(
                                    json.dumps(
                                        {
                                            "type": "unsubscribe",
                                            "product_ids": product_ids,
                                            "channels": ["ticker"],
                                        }
                                    )
                                )
                                product_ids = new_pids
                                await ws.send(
                                    json.dumps(
                                        {
                                            "type": "subscribe",
                                            "product_ids": product_ids,
                                            "channels": ["ticker"],
                                        }
                                    )
                                )
                            continue
                        data = json.loads(msg)
                        if data.get("type") != "ticker" or not data.get("product_id"):
                            continue
                        quote = self._quote(data)
                        await self.manager.broadcast(quote, "coinbase", quote["symbol"])
                        for alert in watchlist.check_alerts(quote["price"], quote["symbol"], "coinbase"):
                            await self.manager.broadcast_alert(alert, quote["price"])
                            watchlist.deactivate(alert["id"])
            except Exception:
                await asyncio.sleep(5)


class PriceFeedManager:
    def __init__(self):
        self.manager = ConnectionManager()
        self.subscriptions: dict[str, set[str]] = {}
        self.running = False
        self.tasks: list[asyncio.Task] = []

    def _normalize(self, provider: str, symbol: str) -> str:
        if provider == "coinbase":
            return coinbase_product_id(symbol)
        return symbol.strip().upper()

    def add_subscription(self, ws: WebSocket, provider: str, symbol: str):
        provider = provider.lower()
        symbol = self._normalize(provider, symbol)
        key = f"{provider}:{symbol}"
        ws.subscriptions.add(key)
        self.subscriptions.setdefault(provider, set()).add(symbol)

    def remove_subscription(self, ws: WebSocket, provider: str, symbol: str):
        provider = provider.lower()
        symbol = self._normalize(provider, symbol)
        key = f"{provider}:{symbol}"
        ws.subscriptions.discard(key)

    async def broadcast(self, quote: dict, provider: str, symbol: str):
        await self.manager.broadcast({"type": "price", **quote}, provider, symbol)

    async def broadcast_alert(self, alert: dict, price: float):
        await self.manager.broadcast(
            {"type": "alert", "alert": alert, "price": price},
            alert.get("provider", "yfinance"),
            alert["symbol"],
        )

    def start(self):
        self.running = True
        self.tasks.append(asyncio.create_task(PollStream(self).run()))
        self.tasks.append(asyncio.create_task(CoinbaseStream(self).run()))

    def stop(self):
        self.running = False
        for t in self.tasks:
            t.cancel()


price_manager = PriceFeedManager()


async def websocket_endpoint(websocket: WebSocket):
    await price_manager.manager.connect(websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue
            action = msg.get("action")
            provider = msg.get("provider", "yfinance")
            symbol = msg.get("symbol", "").strip()
            if action == "subscribe" and symbol:
                price_manager.add_subscription(websocket, provider, symbol)
                await price_manager.manager.send(
                    websocket,
                    {"type": "subscribed", "provider": provider, "symbol": symbol},
                )
            elif action == "unsubscribe" and symbol:
                price_manager.remove_subscription(websocket, provider, symbol)
            elif action == "ping":
                await price_manager.manager.send(websocket, {"type": "pong"})
    except WebSocketDisconnect:
        price_manager.manager.disconnect(websocket)
