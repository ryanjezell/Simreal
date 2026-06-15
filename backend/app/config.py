from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field, fields
from typing import Any

SUPPORTED_STRATEGIES = [
    "rsi",
    "macd",
    "vwap",
    "moving_average_crossover",
    "bollinger_bands",
    "momentum",
    "mean_reversion",
    "breakout",
]


def default_strategy_enabled() -> dict[str, bool]:
    return {name: True for name in SUPPORTED_STRATEGIES}


@dataclass(slots=True)
class EngineConfig:
    symbol: str = "SPY"
    mode: str = "live_sim"
    starting_capital: float = 5000.0
    position_size_pct: float = 0.10
    fee_bps: float = 1.0
    allow_short: bool = True
    min_trade_notional: float = 0.0
    session_duration_minutes: int = 10
    evaluation_interval_seconds: float | None = None
    base_threshold: float = 0.18
    relaxation_step_pct: float = 0.15
    no_trade_relax_after_cycles: int = 20
    max_event_log: int = 500
    alpaca_enabled: bool = True
    alpaca_data_feed: str = field(default_factory=lambda: os.getenv("ALPACA_DATA_FEED", "iex"))
    strategy_enabled: dict[str, bool] = field(default_factory=default_strategy_enabled)

    def __post_init__(self) -> None:
        self.symbol = (self.symbol or "SPY").upper().strip()
        if self.mode not in {"live_sim", "backtest"}:
            self.mode = "live_sim"
        self.starting_capital = float(self.starting_capital)
        self.position_size_pct = float(self.position_size_pct)
        self.fee_bps = float(self.fee_bps)
        self.min_trade_notional = float(self.min_trade_notional)
        self.session_duration_minutes = int(self.session_duration_minutes)
        self.base_threshold = float(self.base_threshold)
        self.relaxation_step_pct = float(self.relaxation_step_pct)
        self.no_trade_relax_after_cycles = int(self.no_trade_relax_after_cycles)
        self.max_event_log = int(self.max_event_log)

        if self.starting_capital <= 0:
            raise ValueError("starting_capital must be positive")
        if not 0 < self.position_size_pct <= 1:
            raise ValueError("position_size_pct must be in (0, 1]")
        if self.fee_bps < 0:
            raise ValueError("fee_bps cannot be negative")
        if self.min_trade_notional < 0:
            raise ValueError("min_trade_notional cannot be negative")
        if self.session_duration_minutes <= 0:
            raise ValueError("session_duration_minutes must be positive")
        if not 0.01 <= self.base_threshold <= 1.5:
            raise ValueError("base_threshold must be between 0.01 and 1.5")
        if not 0.10 <= self.relaxation_step_pct <= 0.20:
            raise ValueError("relaxation_step_pct must stay between 10% and 20%")
        if self.no_trade_relax_after_cycles < 1:
            raise ValueError("no_trade_relax_after_cycles must be positive")

        merged = default_strategy_enabled()
        merged.update({k: bool(v) for k, v in (self.strategy_enabled or {}).items() if k in merged})
        self.strategy_enabled = merged

    @property
    def cycle_interval_seconds(self) -> float:
        if self.evaluation_interval_seconds is not None:
            return min(10.0, max(0.5, float(self.evaluation_interval_seconds)))
        if self.session_duration_minutes <= 10:
            return 2.0
        if self.session_duration_minutes <= 60:
            return 5.0
        return 8.0

    @property
    def time_scale_label(self) -> str:
        if self.session_duration_minutes <= 10:
            return "high-frequency"
        if self.session_duration_minutes <= 60:
            return "medium-frequency"
        return "normal-frequency"

    def max_position_notional(self, equity: float) -> float:
        return max(0.0, float(equity) * self.position_size_pct)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["cycle_interval_seconds"] = self.cycle_interval_seconds
        data["time_scale_label"] = self.time_scale_label
        return data

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> "EngineConfig":
        allowed = {item.name for item in fields(cls)}
        data = {key: value for key, value in dict(raw).items() if key in allowed}
        if "strategy_enabled" in data:
            merged = default_strategy_enabled()
            merged.update({k: bool(v) for k, v in data["strategy_enabled"].items() if k in merged})
            data["strategy_enabled"] = merged
        return cls(**data)
