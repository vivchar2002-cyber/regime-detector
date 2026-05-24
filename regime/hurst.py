"""Hurst exponent via Rescaled Range (R/S) analysis.

The Hurst exponent H quantifies long-range dependence in a time series:

    H > 0.5  — persistent / trending (moves tend to continue direction)
    H = 0.5  — random walk (independent increments)
    H < 0.5  — anti-persistent / mean-reverting (moves tend to reverse)

Estimation via Rescaled Range (Hurst, 1951):

    1. Compute log-returns of the series: r[i] = log(p[i] / p[i-1])
    2. For each scale s (8, 16, 32, ...):
         a. Split the series into chunks of size s
         b. For each chunk, compute the rescaled range R/S:
            mean   = avg(chunk)
            dev    = chunk - mean
            cumdev = cumulative sum of dev
            R      = max(cumdev) - min(cumdev)
            S      = standard deviation of chunk
            R/S    = R / S
         c. Average R/S across all chunks of this scale
    3. Linear regression of log(R/S) vs log(s) — the slope is H.

This implementation is intentionally simple and stable enough for regime
classification. More rigorous estimators (DFA, Whittle's estimator) exist
for academic work but are overkill for trading regime detection.
"""

import math
from typing import List


def hurst_rs(candles: List[dict], lookback: int = 100) -> float:
    """Estimate Hurst exponent of close-price log-returns over the last
    `lookback` bars. Returns 0.5 (random walk) if insufficient data.

    Result is clamped to [0.0, 1.0].
    """
    if len(candles) < lookback + 1:
        return 0.5
    closes = [c["close"] for c in candles[-(lookback + 1):]]
    rets: List[float] = []
    for i in range(1, len(closes)):
        prev, curr = closes[i - 1], closes[i]
        if prev > 0 and curr > 0:
            rets.append(math.log(curr / prev))
    if len(rets) < 20:
        return 0.5

    def _rs_at_scale(series: List[float]) -> float:
        n = len(series)
        mean = sum(series) / n
        dev  = [series[i] - mean for i in range(n)]
        cum  = [0.0] * n
        cum[0] = dev[0]
        for i in range(1, n):
            cum[i] = cum[i - 1] + dev[i]
        R = max(cum) - min(cum)
        var = sum(d * d for d in dev) / n
        S = math.sqrt(var)
        return R / S if S > 0 else 0.0

    # Scales: powers of 2 within the series length
    scales: List[int] = []
    s = 8
    while s <= len(rets):
        scales.append(s)
        s *= 2
    if len(scales) < 2:
        return 0.5

    xs, ys = [], []
    for sc in scales:
        chunks = [rets[i:i + sc] for i in range(0, len(rets) - sc + 1, sc)]
        if not chunks:
            continue
        rs_avg = sum(_rs_at_scale(ch) for ch in chunks) / len(chunks)
        if rs_avg > 0:
            xs.append(math.log(sc))
            ys.append(math.log(rs_avg))

    if len(xs) < 2:
        return 0.5

    # Slope of log(R/S) vs log(s) via linear regression
    n  = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((xs[i] - mx) * (ys[i] - my) for i in range(n))
    den = sum((xs[i] - mx) ** 2 for i in range(n))
    if den == 0:
        return 0.5
    h = num / den
    return max(0.0, min(1.0, h))
