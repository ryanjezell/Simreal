from __future__ import annotations

import asyncio
import time
from collections import deque
from dataclasses import asdict
from typing import Any, Deque

from app.config import EngineConfig

from .data import DataSourceManager
from .decision import DecisionEngine
from .models import DecisionEvent, Trade
from .portfolio import PaperPortfolio


class SimulationController:
    def __init__(self, config: EngineConfig | None = None):
        self.config = config or EngineConfig()
        self._task: asyncio.Task | None = None
        self.running = False
        self.started_at: float | None = None
        self._lock = asyncio.Lock()
        self._build_runtime()

    def _build_runtime(self) -> None:
        self.portfolio = PaperPortfolio(self.config.starting_capital, self.config.fee_bps, self.config.allow_short)
        self.data_source = DataSourceManager(self.config)
        self.engine = DecisionEngine(self.config, self.portfolio)
        self.events: Deque[DecisionEvent] = deque(maxlen=self.config.max_event_log)
        self.trades: Deque[Trade] = deque(maxlen=250)
        self.equity_curve: Deque[dict[str, Any]] = deque(maxlen=500)
        self.latest_price = 0.0
        self.last_error: str | None = None

    async def start(self) -> None:
        async with self._lock:
            if self._task and not self._task.done():
                self.running = True
                return
            self.running = True
            self.started_at = time.time()
            self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        async with self._lock:
            self.running = False
            if self._task:
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
                self._task = None

    async def reset(self, config: EngineConfig | None = None, autostart: bool = True) -> None:
        was_running = self.running or autostart
        await self.stop()
        if config:
            self.config = config
        self._build_runtime()
        if was_running:
            await self.start()

    async def apply_config_patch(self, patch: dict[str, Any]) -> None:
        current = self.config.to_dict()
        current.update(patch)
        if "strategy_enabled" in patch:
            strategy_enabled = self.config.strategy_enabled.copy()
            strategy_enabled.update(patch["strategy_enabled"])
            current["strategy_enabled"] = strategy_enabled
        await self.reset(EngineConfig.from_mapping(current), autostart=self.running)

    async def run_backtest(self, cycles: int = 240) -> None:
        await self.stop()
        current = self.config.to_dict()
        current["mode"] = "backtest"
        self.config = EngineConfig.from_mapping(current)
        self._build_runtime()
        for _ in range(max(1, cycles)):
            snapshot = await self.data_source.snapshot(self.config.symbol, self.config.mode)
            self._record_snapshot(snapshot)

    async def _run_loop(self) -> None:
        try:
            while self.running:
                snapshot = await self.data_source.snapshot(self.config.symbol, self.config.mode)
                self._record_snapshot(snapshot)
                elapsed = time.time() - (self.started_at or time.time())
                if elapsed >= self.config.session_duration_minutes * 60:
                    self.running = False
                    break
                await asyncio.sleep(self.config.cycle_interval_seconds)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.last_error = str(exc)
            self.running = False

    def _record_snapshot(self, snapshot) -> None:
        self.latest_price = snapshot.price
        event = self.engine.evaluate(snapshot)
        self.events.append(event)
        if event.trade:
            self.trades.append(event.trade)
        after = event.portfolio_after
        equity = after.equity if after else self.config.starting_capital
        self.equity_curve.append({"timestamp": event.timestamp, "equity": equity, "cycle": event.cycle})

    def state(self) -> dict[str, Any]:
        prices = {self.config.symbol: self.latest_price} if self.latest_price else {}
        portfolio = self.portfolio.state(prices)
        elapsed = time.time() - self.started_at if self.started_at else 0.0
        return {
            "running": self.running,
            "last_error": self.last_error,
            "config": self.config.to_dict(),
            "session": {
                "started_at": self.started_at,
                "elapsed_seconds": round(elapsed, 2),
                "cycle": self.engine.cycle,
                "no_trade_cycles": self.engine.no_trade_cycles,
                "decision_interval_seconds": self.config.cycle_interval_seconds,
                "activity_guarantee": self.config.cycle_interval_seconds <= 10.0,
            },
            "latest_price": self.latest_price,
            "portfolio": asdict(portfolio),
            "events": [event.to_dict() for event in list(self.events)[-80:]][::-1],
            "trades": [asdict(trade) for trade in list(self.trades)[-80:]][::-1],
            "equity_curve": list(self.equity_curve),
        }
