"""Market regime classifier — TRENDING / RANGING / TRANSITION.

Quick API:

    from regime import detect_regime, Regime

    diag = detect_regime(h4_candles, h1_candles)
    if diag.regime == Regime.TRENDING:
        ...
    print(diag.adx_val, diag.bbw_pct, diag.hurst)

Individual indicators:

    from regime import adx, bb_width, bbw_percentile, hurst_rs
    a = adx(h4_candles, period=14)
"""

from .detector import (
    Regime, RegimeDiagnostic, detect_regime,
    ADX_PERIOD, ADX_TREND, ADX_RANGE,
    BB_PERIOD, BB_K, BBW_WIDE_PCTL, BBW_NARROW_PCTL, BBW_LOOKBACK,
    HURST_LOOKBACK, HURST_TREND, HURST_RANGE,
)
from .adx   import adx
from .bbw   import bb_width, bbw_percentile
from .hurst import hurst_rs

__all__ = [
    "Regime", "RegimeDiagnostic", "detect_regime",
    "adx", "bb_width", "bbw_percentile", "hurst_rs",
]

__version__ = "1.0.0"
