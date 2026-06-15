from __future__ import annotations

from typing import Callable

from app.config import EngineConfig

from .indicators import bollinger, clamp, closes, highs, lows, macd, rsi, safe_pct, sma, stddev, vwap
from .models import MarketSnapshot, StrategySignal


class StrategyEngine:
    def __init__(self, config: EngineConfig):
        self.config = config
        self._strategy_map: dict[str, Callable[[MarketSnapshot, float], StrategySignal]] = {
            "rsi": self._rsi_signal,
            "macd": self._macd_signal,
            "vwap": self._vwap_signal,
            "moving_average_crossover": self._ma_cross_signal,
            "bollinger_bands": self._bollinger_signal,
            "momentum": self._momentum_signal,
            "mean_reversion": self._mean_reversion_signal,
            "breakout": self._breakout_signal,
        }

    def effective_threshold(self, no_trade_cycles: int) -> tuple[float, float]:
        relax_windows = max(0, no_trade_cycles // self.config.no_trade_relax_after_cycles)
        relaxation_factor = min(0.85, relax_windows * self.config.relaxation_step_pct)
        threshold = max(0.03, self.config.base_threshold * (1 - relaxation_factor))
        return threshold, relaxation_factor

    def compute(self, snapshot: MarketSnapshot, no_trade_cycles: int) -> tuple[list[StrategySignal], dict[str, float], float, float, float, bool]:
        threshold, relaxation_factor = self.effective_threshold(no_trade_cycles)
        signals: list[StrategySignal] = []
        indicators: dict[str, float] = {}

        for name, enabled in self.config.strategy_enabled.items():
            if not enabled:
                continue
            signal = self._strategy_map[name](snapshot, threshold)
            signals.append(signal)
            for key, value in signal.metrics.items():
                indicators[f"{name}.{key}"] = value

        aggregate = sum(signal.value for signal in signals) / len(signals) if signals else 0.0
        fallback_used = False

        if abs(aggregate) < threshold and no_trade_cycles >= self.config.no_trade_relax_after_cycles:
            direction = self._fallback_direction(snapshot, no_trade_cycles)
            fallback_value = direction * min(1.0, threshold + 0.08)
            signals.append(
                StrategySignal(
                    name="synthetic_fallback",
                    value=fallback_value,
                    metrics={"no_trade_cycles": float(no_trade_cycles)},
                    threshold=threshold,
                    comparison=f"fallback {fallback_value:.3f} crosses relaxed threshold {threshold:.3f}",
                    reason="No executed trades reached the calibration window, so a deterministic fallback signal forced an attempted trade.",
                )
            )
            aggregate = fallback_value
            fallback_used = True

        return signals, indicators, aggregate, threshold, relaxation_factor, fallback_used

    def _fallback_direction(self, snapshot: MarketSnapshot, no_trade_cycles: int) -> int:
        values = closes(snapshot.candles)
        if len(values) >= 5 and values[-1] != values[-5]:
            return 1 if values[-1] > values[-5] else -1
        return 1 if (len(values) + no_trade_cycles) % 2 == 0 else -1

    def _rsi_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        score = rsi(values)
        value = clamp((50.0 - score) / 35.0)
        return StrategySignal(
            "rsi",
            value,
            {"rsi": score},
            threshold,
            f"RSI {score:.2f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "RSI favors mean-reversion buys below 50 and sells above 50.",
        )

    def _macd_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        line, signal, hist = macd(values)
        price = values[-1] if values else 1.0
        value = clamp(safe_pct(hist, price * 0.0025))
        return StrategySignal(
            "macd",
            value,
            {"macd": line, "macd_signal": signal, "macd_histogram": hist},
            threshold,
            f"MACD histogram {hist:.4f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "MACD uses the 12/26 EMA spread against a 9 EMA signal line.",
        )

    def _vwap_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        candles = snapshot.candles
        price = candles[-1].close if candles else 0.0
        anchor = vwap(candles)
        value = clamp(safe_pct(anchor - price, max(price * 0.01, 1e-9)))
        return StrategySignal(
            "vwap",
            value,
            {"vwap": anchor, "price": price},
            threshold,
            f"Price {price:.2f} vs VWAP {anchor:.2f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "VWAP buys below volume-weighted fair value and sells above it.",
        )

    def _ma_cross_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        price = values[-1] if values else 1.0
        short = sma(values, 8)
        long = sma(values, 21)
        value = clamp(safe_pct(short - long, max(price * 0.01, 1e-9)))
        return StrategySignal(
            "moving_average_crossover",
            value,
            {"sma_8": short, "sma_21": long},
            threshold,
            f"SMA8 {short:.2f} vs SMA21 {long:.2f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "Moving average crossover follows short-term trend against medium-term trend.",
        )

    def _bollinger_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        price = values[-1] if values else 0.0
        lower, center, upper = bollinger(values)
        band_half_width = max(upper - center, 1e-9)
        value = clamp((center - price) / band_half_width)
        return StrategySignal(
            "bollinger_bands",
            value,
            {"bollinger_lower": lower, "bollinger_mid": center, "bollinger_upper": upper},
            threshold,
            f"Price {price:.2f} relative to band center {center:.2f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "Bollinger Bands favor reversion when price stretches away from the center band.",
        )

    def _momentum_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        price = values[-1] if values else 1.0
        lookback = 10 if len(values) >= 10 else max(1, len(values) - 1)
        raw = values[-1] - values[-lookback] if len(values) > 1 else 0.0
        value = clamp(safe_pct(raw, max(price * 0.015, 1e-9)))
        return StrategySignal(
            "momentum",
            value,
            {"momentum_lookback": float(lookback), "momentum_raw": raw},
            threshold,
            f"Momentum raw {raw:.4f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "Momentum follows recent directional movement.",
        )

    def _mean_reversion_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        price = values[-1] if values else 0.0
        center = sma(values, 20)
        deviation = max(stddev(values, 20), max(price * 0.002, 1e-9))
        z_score = (price - center) / deviation
        value = clamp(-z_score / 2.0)
        return StrategySignal(
            "mean_reversion",
            value,
            {"mean_20": center, "z_score": z_score},
            threshold,
            f"Z-score {z_score:.3f}; normalized signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "Mean reversion fades deviations from the recent average.",
        )

    def _breakout_signal(self, snapshot: MarketSnapshot, threshold: float) -> StrategySignal:
        values = closes(snapshot.candles)
        high_values = highs(snapshot.candles)
        low_values = lows(snapshot.candles)
        if len(values) < 3:
            value = 0.0
            resistance = support = values[-1] if values else 0.0
        else:
            resistance = max(high_values[-21:-1] or high_values[:-1])
            support = min(low_values[-21:-1] or low_values[:-1])
            price = values[-1]
            channel = max(resistance - support, 1e-9)
            if price > resistance:
                value = clamp(0.5 + safe_pct(price - resistance, channel))
            elif price < support:
                value = clamp(-0.5 - safe_pct(support - price, channel))
            else:
                midpoint = (support + resistance) / 2
                value = clamp(safe_pct(price - midpoint, channel))
        return StrategySignal(
            "breakout",
            value,
            {"support": support, "resistance": resistance},
            threshold,
            f"Breakout channel support {support:.2f}, resistance {resistance:.2f}; signal {value:.3f} vs threshold +/-{threshold:.3f}",
            "Breakout follows movement beyond recent support or resistance.",
        )
