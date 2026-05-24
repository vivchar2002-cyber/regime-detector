"""Smoke tests for the individual indicators."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from regime import adx, bb_width, bbw_percentile, hurst_rs


def _make_candle(o, h, l, c, v=1.0):
    return {"open": o, "high": h, "low": l, "close": c, "volume": v}


# ── ADX tests ─────────────────────────────────────────────────────


def test_adx_insufficient_data():
    candles = [_make_candle(1, 2, 0.5, 1.5) for _ in range(10)]
    assert adx(candles, period=14) == 0.0


def test_adx_flat_market():
    """Same OHLC every bar => no directional movement => ADX -> 0."""
    candles = [_make_candle(10, 11, 9, 10) for _ in range(60)]
    val = adx(candles, period=14)
    assert val < 5.0, f"flat market ADX should be near 0, got {val}"


def test_adx_strong_trend():
    """Monotonic uptrend => ADX should be large (> 30 typically)."""
    candles = []
    price = 100.0
    for _ in range(60):
        price *= 1.01
        candles.append(_make_candle(price * 0.999, price * 1.005,
                                     price * 0.998, price))
    val = adx(candles, period=14)
    assert val > 30.0, f"strong uptrend ADX should be > 30, got {val}"


# ── BB Width tests ────────────────────────────────────────────────


def test_bbw_constant_price():
    candles = [_make_candle(100, 100, 100, 100) for _ in range(25)]
    val = bb_width(candles, period=20, k=2.0)
    assert val == 0.0, "constant price BBW should be 0"


def test_bbw_positive_variance():
    candles = [_make_candle(100, 100, 100, 100 + (i % 5))
               for i in range(25)]
    val = bb_width(candles, period=20, k=2.0)
    assert val > 0.0


def test_bbw_percentile_insufficient():
    candles = [_make_candle(100, 100, 100, 100) for _ in range(50)]
    val = bbw_percentile(candles, lookback=100, period=20)
    assert val == 0.5  # default when insufficient


# ── Hurst tests ───────────────────────────────────────────────────


def test_hurst_insufficient_data():
    candles = [_make_candle(100, 100, 100, 100 + i) for i in range(50)]
    val = hurst_rs(candles, lookback=100)
    assert val == 0.5


def test_hurst_random_walk():
    """Pseudo-random walk: Hurst should be near 0.5."""
    import random
    random.seed(42)
    candles = [_make_candle(100, 100, 100, 100)]
    price = 100.0
    for _ in range(200):
        price *= math.exp(random.gauss(0, 0.01))
        candles.append(_make_candle(price, price, price, price))
    val = hurst_rs(candles, lookback=128)
    # Random walk Hurst should be near 0.5 — give wide tolerance
    assert 0.35 < val < 0.65, f"random walk Hurst should be ~0.5, got {val}"


def test_hurst_persistent_trend():
    """Strong monotonic trend should give Hurst > 0.5."""
    candles = [_make_candle(100, 100, 100, 100)]
    price = 100.0
    for _ in range(200):
        price *= 1.001  # tiny monotonic uptrend
        candles.append(_make_candle(price, price, price, price))
    val = hurst_rs(candles, lookback=128)
    assert val > 0.6, f"monotonic trend Hurst should be > 0.6, got {val}"


if __name__ == "__main__":
    test_adx_insufficient_data()
    test_adx_flat_market()
    test_adx_strong_trend()
    test_bbw_constant_price()
    test_bbw_positive_variance()
    test_bbw_percentile_insufficient()
    test_hurst_insufficient_data()
    test_hurst_random_walk()
    test_hurst_persistent_trend()
    print("All indicator tests passed.")
