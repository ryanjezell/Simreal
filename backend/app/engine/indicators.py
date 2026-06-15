from __future__ import annotations

import math
from statistics import mean

from .models import Candle


def clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def closes(candles: list[Candle]) -> list[float]:
    return [c.close for c in candles]


def highs(candles: list[Candle]) -> list[float]:
    return [c.high for c in candles]


def lows(candles: list[Candle]) -> list[float]:
    return [c.low for c in candles]


def sma(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    window = values[-period:] if len(values) >= period else values
    return float(mean(window))


def stddev(values: list[float], period: int) -> float:
    window = values[-period:] if len(values) >= period else values
    if len(window) < 2:
        return 0.0
    avg = mean(window)
    variance = sum((x - avg) ** 2 for x in window) / len(window)
    return math.sqrt(variance)


def ema_series(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    k = 2 / (period + 1)
    output = [float(values[0])]
    for value in values[1:]:
        output.append(float(value) * k + output[-1] * (1 - k))
    return output


def rsi(values: list[float], period: int = 14) -> float:
    if len(values) <= period:
        return 50.0
    gains: list[float] = []
    losses: list[float] = []
    recent = values[-(period + 1):]
    for previous, current in zip(recent, recent[1:]):
        diff = current - previous
        gains.append(max(diff, 0.0))
        losses.append(abs(min(diff, 0.0)))
    avg_gain = mean(gains) if gains else 0.0
    avg_loss = mean(losses) if losses else 0.0
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def macd(values: list[float]) -> tuple[float, float, float]:
    if len(values) < 35:
        return 0.0, 0.0, 0.0
    fast = ema_series(values, 12)
    slow = ema_series(values, 26)
    macd_line = [f - s for f, s in zip(fast[-len(slow):], slow)]
    signal_line = ema_series(macd_line, 9)
    line = macd_line[-1]
    signal = signal_line[-1]
    return line, signal, line - signal


def vwap(candles: list[Candle], period: int = 30) -> float:
    window = candles[-period:] if len(candles) >= period else candles
    total_volume = sum(max(c.volume, 0.0) for c in window)
    if total_volume <= 0:
        return window[-1].close if window else 0.0
    total_price_volume = sum(((c.high + c.low + c.close) / 3) * c.volume for c in window)
    return total_price_volume / total_volume


def bollinger(values: list[float], period: int = 20, width: float = 2.0) -> tuple[float, float, float]:
    center = sma(values, period)
    deviation = stddev(values, period)
    return center - width * deviation, center, center + width * deviation


def safe_pct(numerator: float, denominator: float) -> float:
    if abs(denominator) < 1e-12:
        return 0.0
    return numerator / denominator
