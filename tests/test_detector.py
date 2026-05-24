"""Smoke tests for the voting classifier."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from regime import Regime, detect_regime


def _make_candle(o, h, l, c, v=1.0):
    return {"open": o, "high": h, "low": l, "close": c, "volume": v}


def test_insufficient_data_returns_transition():
    h4 = [_make_candle(100, 101, 99, 100) for _ in range(10)]
    h1 = [_make_candle(100, 101, 99, 100) for _ in range(50)]
    diag = detect_regime(h4, h1)
    assert diag.regime == Regime.TRANSITION


def test_flat_market_returns_ranging_or_transition():
    """Flat market: ADX ~ 0 (range), Hurst < 0.5 hopefully (range),
    BBW pct around 0.5 (neutral). Expect RANGING."""
    h4 = [_make_candle(100, 100.1, 99.9, 100) for _ in range(60)]
    h1 = [_make_candle(100, 100.1, 99.9, 100) for _ in range(300)]
    diag = detect_regime(h4, h1)
    # Flat market should not be classified as TRENDING
    assert diag.regime != Regime.TRENDING


def test_strong_uptrend_returns_trending():
    """Monotonic uptrend: ADX > 25 (trend), Hurst > 0.55 (trend),
    BBW pct rising (trend or neutral). Expect TRENDING."""
    h4 = []
    price = 100.0
    for _ in range(60):
        price *= 1.005
        h4.append(_make_candle(price * 0.999, price * 1.003,
                                price * 0.998, price))
    h1 = []
    price = 100.0
    for _ in range(300):
        price *= 1.001
        h1.append(_make_candle(price, price * 1.001, price * 0.999, price))
    diag = detect_regime(h4, h1)
    assert diag.regime == Regime.TRENDING, (
        f"expected TRENDING, got {diag.regime} (adx={diag.adx_val:.1f} "
        f"bbw={diag.bbw_pct:.2f} hurst={diag.hurst:.2f})"
    )


def test_diagnostic_fields_populated():
    h4 = [_make_candle(100 + i*0.1, 100.5 + i*0.1, 99.5 + i*0.1, 100.2 + i*0.1)
          for i in range(60)]
    h1 = [_make_candle(100 + i*0.01, 100.2 + i*0.01, 99.8 + i*0.01, 100 + i*0.01)
          for i in range(300)]
    diag = detect_regime(h4, h1)
    assert diag.adx_val >= 0
    assert 0 <= diag.bbw_pct <= 1
    assert 0 <= diag.hurst <= 1
    assert diag.adx_vote   in ("trend", "range", "neutral")
    assert diag.bbw_vote   in ("trend", "range", "neutral")
    assert diag.hurst_vote in ("trend", "range", "neutral")


if __name__ == "__main__":
    test_insufficient_data_returns_transition()
    test_flat_market_returns_ranging_or_transition()
    test_strong_uptrend_returns_trending()
    test_diagnostic_fields_populated()
    print("All detector tests passed.")
