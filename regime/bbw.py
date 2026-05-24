"""Bollinger Band Width (BBW) and its rolling percentile.

BB Width is a volatility measure — the ratio of the band channel width
to the moving average ("middle band"):

    middle = SMA(close, period)
    upper  = middle + k * STD(close, period)
    lower  = middle - k * STD(close, period)
    BBW    = (upper - lower) / middle = 2 * k * STD / middle

Expressed as a fraction of price, so it's directly comparable across
symbols with different price scales. Common parameters: period=20, k=2.0.

`bbw_percentile` tells you where the CURRENT BBW sits within the
distribution of the last N BBW samples (e.g. "BBW is in 85th percentile
= unusually wide today vs. recent history"). Useful for distinguishing
volatility expansion (trend signal) from contraction (squeeze setup).
"""

import math
from typing import List, Optional, Tuple


def bb_width(candles: List[dict], period: int = 20, k: float = 2.0) -> float:
    """BB width as fraction of price: (upper - lower) / middle.

    Returns 0.0 if fewer than `period` candles provided or middle is 0.
    """
    if len(candles) < period:
        return 0.0
    closes = [c["close"] for c in candles[-period:]]
    mid = sum(closes) / period
    if mid == 0:
        return 0.0
    var = sum((c - mid) ** 2 for c in closes) / period
    std = math.sqrt(var)
    return (2 * k * std) / mid


def bollinger_bands(
    candles: List[dict], period: int = 20, k: float = 2.0,
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Return (middle, upper, lower) for the most recent bar.

    Returns (None, None, None) if insufficient data.
    """
    if len(candles) < period:
        return (None, None, None)
    closes = [c["close"] for c in candles[-period:]]
    mid = sum(closes) / period
    var = sum((c - mid) ** 2 for c in closes) / period
    std = math.sqrt(var)
    return (mid, mid + k * std, mid - k * std)


def bbw_percentile(
    candles: List[dict],
    lookback: int = 100,
    period: int  = 20,
    k: float     = 2.0,
) -> float:
    """Percentile rank (0..1) of CURRENT BBW within the last `lookback` BBW values.

    0.5 => about average
    0.9 => unusually wide (volatility expanded)
    0.1 => unusually narrow (squeeze)

    Returns 0.5 if insufficient history.
    """
    if len(candles) < period + lookback:
        return 0.5
    series: List[float] = []
    for i in range(lookback):
        end = len(candles) - i
        window = candles[end - period: end]
        closes = [c["close"] for c in window]
        mid = sum(closes) / period
        if mid == 0:
            series.append(0.0)
            continue
        var = sum((c - mid) ** 2 for c in closes) / period
        std = math.sqrt(var)
        series.append((2 * k * std) / mid)
    current = series[0]
    below   = sum(1 for v in series if v < current)
    return below / len(series)
