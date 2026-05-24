"""Basic usage example for regime-detector.

Demonstrates:
  1. Loading OHLC candles (synthetic here — replace with your data source)
  2. Calling detect_regime() with H4 + H1 data
  3. Acting on the result
  4. Inspecting individual indicators
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from regime import Regime, adx, bbw_percentile, detect_regime, hurst_rs


def make_synthetic_uptrend(n_bars: int, start: float = 100.0,
                            growth_per_bar: float = 0.005):
    """Generate synthetic candles in a moderate uptrend."""
    candles = []
    price = start
    for _ in range(n_bars):
        price *= (1 + growth_per_bar)
        candles.append({
            "open":  price * 0.999,
            "high":  price * 1.003,
            "low":   price * 0.998,
            "close": price,
        })
    return candles


def main():
    # In production you'd load these from a CSV / API.
    h4_candles = make_synthetic_uptrend(60, growth_per_bar=0.008)
    h1_candles = make_synthetic_uptrend(300, growth_per_bar=0.002)

    # ── Main API ──────────────────────────────────────────────────
    diag = detect_regime(h4_candles, h1_candles)
    print(f"Regime: {diag.regime.value}")
    print(f"  ADX(H4)   = {diag.adx_val:5.2f}   -> vote: {diag.adx_vote}")
    print(f"  BBW pctl  = {diag.bbw_pct:5.2f}   -> vote: {diag.bbw_vote}")
    print(f"  Hurst     = {diag.hurst:5.3f}   -> vote: {diag.hurst_vote}")

    # ── React to the regime ───────────────────────────────────────
    if diag.regime == Regime.TRENDING:
        print("\n>> Activate trend-following strategy (Donchian, breakout, ...)")
    elif diag.regime == Regime.RANGING:
        print("\n>> Activate mean-reversion strategy (BB fade, RSI extreme, ...)")
    else:
        print("\n>> TRANSITION — sit out, conditions are unclear")

    # ── Individual indicators (optional) ──────────────────────────
    print("\nIndividual indicators (no voting):")
    print(f"  adx(period=14)             = {adx(h4_candles, period=14):.2f}")
    print(f"  bbw_percentile(lookback=100)= {bbw_percentile(h1_candles):.2f}")
    print(f"  hurst_rs(lookback=100)     = {hurst_rs(h1_candles):.3f}")

    # ── Custom thresholds ─────────────────────────────────────────
    print("\nWith stricter thresholds (ADX>30, Hurst>0.6 for trend):")
    diag2 = detect_regime(h4_candles, h1_candles,
                          adx_trend=30.0, hurst_trend=0.6)
    print(f"  Regime: {diag2.regime.value}")


if __name__ == "__main__":
    main()
