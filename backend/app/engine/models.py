from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Candle:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(slots=True)
class MarketSnapshot:
    symbol: str
    timestamp: str
    source: str
    candles: list[Candle]
    status: str = "ok"
    fallback_reason: str | None = None

    @property
    def price(self) -> float:
        return self.candles[-1].close if self.candles else 0.0

    def compact(self) -> dict[str, Any]:
        last = self.candles[-1] if self.candles else None
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp,
            "source": self.source,
            "status": self.status,
            "fallback_reason": self.fallback_reason,
            "price": self.price,
            "last_candle": asdict(last) if last else None,
            "history_size": len(self.candles),
        }


@dataclass(slots=True)
class StrategySignal:
    name: str
    value: float
    metrics: dict[str, float]
    threshold: float
    comparison: str
    reason: str


@dataclass(slots=True)
class OrderIntent:
    side: str
    symbol: str
    quantity: float
    notional: float
    price: float
    reason: str


@dataclass(slots=True)
class Trade:
    id: str
    timestamp: str
    symbol: str
    side: str
    quantity: float
    price: float
    notional: float
    fee: float
    realized_pnl: float
    reason: str


@dataclass(slots=True)
class Position:
    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0
    market_price: float = 0.0

    @property
    def notional(self) -> float:
        return self.quantity * self.market_price

    @property
    def unrealized_pnl(self) -> float:
        return (self.market_price - self.avg_price) * self.quantity


@dataclass(slots=True)
class PortfolioState:
    cash: float
    equity: float
    realized_pnl: float
    unrealized_pnl: float
    fees_paid: float
    positions: dict[str, Position]


@dataclass(slots=True)
class DecisionEvent:
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: str = field(default_factory=utc_now_iso)
    cycle: int = 0
    mode: str = "live_sim"
    symbol: str = "SPY"
    data_source: str = "synthetic"
    market_snapshot: dict[str, Any] = field(default_factory=dict)
    indicators: dict[str, float] = field(default_factory=dict)
    strategy_signals: list[StrategySignal] = field(default_factory=list)
    aggregate_signal: float = 0.0
    threshold: float = 0.0
    threshold_relaxation_factor: float = 0.0
    threshold_comparison: str = ""
    decision_type: str = "no_trade"
    action: str = "HOLD"
    reason: str = ""
    attempted_order: OrderIntent | None = None
    trade: Trade | None = None
    rejected: bool = False
    rejection_reason: str | None = None
    fallback_signal_used: bool = False
    portfolio_before: PortfolioState | None = None
    portfolio_after: PortfolioState | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
