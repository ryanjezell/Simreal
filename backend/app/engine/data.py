from __future__ import annotations

import math
import os
import random
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Deque

from app.config import EngineConfig

from .models import Candle, MarketSnapshot, utc_now_iso


class SyntheticMarketDataGenerator:
    def __init__(self, seed: int = 44, base_price: float = 450.0, history_size: int = 240):
        self.random = random.Random(seed)
        self.history_size = history_size
        self.candles: Deque[Candle] = deque(maxlen=history_size)
        # The wave component of _append_next is a deterministic function of
        # self.t alone, so always starting at t=0 made every fresh session
        # (Start, Reset, or any config change that rebuilds the runtime)
        # replay the exact same opening price trajectory every time the
        # process runs with the default seed. That trajectory's warm-up
        # window saturates the RSI/VWAP mean-reversion signals strongly in
        # one direction, so the first several executed trades of every
        # session were consistently SELL-only (or, with a fixed phase shift,
        # consistently BUY-only). Picking a true random starting phase (not
        # derived from `seed`, so it varies across process restarts and
        # resets) avoids deterministically replaying the same biased warm-up
        # window every time, while leaving noise/seed-driven reproducibility
        # for everything else untouched.
        self.t = random.SystemRandom().randint(0, 100_000)
        self.last_close = base_price
        self._bootstrap()

    def _bootstrap(self) -> None:
        start = datetime.now(timezone.utc) - timedelta(minutes=self.history_size)
        for index in range(80):
            self._append_next(start + timedelta(minutes=index))

    def _append_next(self, timestamp: datetime | None = None) -> Candle:
        self.t += 1
        timestamp = timestamp or datetime.now(timezone.utc)
        wave = math.sin(self.t / 9) * 0.25 + math.sin(self.t / 27) * 0.45
        cycle = 0.18 if self.t % 37 in {0, 1, 2} else 0.0
        noise = self.random.gauss(0, 0.16)
        pct_change = (wave + cycle + noise) / 100
        open_price = self.last_close
        close = max(1.0, open_price * (1 + pct_change))
        span = max(close * (0.0015 + abs(noise) / 500), 0.05)
        high = max(open_price, close) + span
        low = min(open_price, close) - span
        volume = max(10_000, 65_000 + 25_000 * abs(math.sin(self.t / 6)) + self.random.randint(0, 20_000))
        candle = Candle(timestamp.isoformat(), open_price, high, low, close, volume)
        self.candles.append(candle)
        self.last_close = close
        return candle

    def ingest_external_candle(self, candle: Candle) -> None:
        if not self.candles or self.candles[-1].timestamp != candle.timestamp:
            self.candles.append(candle)
            self.last_close = candle.close

    def next_snapshot(self, symbol: str, source: str = "synthetic", fallback_reason: str | None = None) -> MarketSnapshot:
        self._append_next()
        status = "fallback" if fallback_reason else "ok"
        return MarketSnapshot(symbol=symbol, timestamp=utc_now_iso(), source=source, candles=list(self.candles), status=status, fallback_reason=fallback_reason)


class AlpacaMarketDataClient:
    def __init__(self, config: EngineConfig):
        self.config = config
        self.key = os.getenv("ALPACA_API_KEY", "").strip()
        self.secret = os.getenv("ALPACA_SECRET_KEY", "").strip()
        self.base_url = "https://data.alpaca.markets"

    @property
    def available(self) -> bool:
        return bool(self.config.alpaca_enabled and self.key and self.secret)

    async def latest_bar(self, symbol: str) -> Candle:
        if not self.available:
            raise RuntimeError("Alpaca credentials are not configured")
        import httpx

        url = f"{self.base_url}/v2/stocks/{symbol}/bars/latest"
        headers = {
            "APCA-API-KEY-ID": self.key,
            "APCA-API-SECRET-KEY": self.secret,
        }
        params = {"feed": self.config.alpaca_data_feed}
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            payload = response.json()
        bar = payload.get("bar") or payload.get("bars", {}).get(symbol)
        if not bar:
            raise RuntimeError("Alpaca returned no latest bar")
        return Candle(
            timestamp=bar.get("t") or utc_now_iso(),
            open=float(bar["o"]),
            high=float(bar["h"]),
            low=float(bar["l"]),
            close=float(bar["c"]),
            volume=float(bar.get("v", 0.0)),
        )


class DataSourceManager:
    def __init__(self, config: EngineConfig):
        self.config = config
        self.synthetic = SyntheticMarketDataGenerator()
        self.alpaca = AlpacaMarketDataClient(config)

    async def snapshot(self, symbol: str, mode: str) -> MarketSnapshot:
        if mode == "backtest":
            return self.synthetic.next_snapshot(symbol, source="synthetic_backtest")
        try:
            if not self.alpaca.available:
                raise RuntimeError("Alpaca API unavailable; using offline synthetic market data")
            candle = await self.alpaca.latest_bar(symbol)
            self.synthetic.ingest_external_candle(candle)
            return MarketSnapshot(symbol=symbol, timestamp=utc_now_iso(), source="alpaca", candles=list(self.synthetic.candles), status="ok")
        except Exception as exc:
            return self.synthetic.next_snapshot(symbol, source="synthetic", fallback_reason=str(exc))
