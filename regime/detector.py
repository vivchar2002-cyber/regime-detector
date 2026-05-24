"""Voting regime classifier — combines ADX, BBW, and Hurst indicators.

Each of the three indicators casts one of three votes:
    'trend'   — favours TRENDING
    'range'   — favours RANGING
    'neutral' — abstain

Decision rule (majority vote):
    >= 2 'trend'  votes -> Regime.TRENDING
    >= 2 'range'  votes -> Regime.RANGING
    otherwise           -> Regime.TRANSITION

Defaults:
    ADX(H4):   trend if > 25, range if < 20
    BBW pctl:  trend if > 0.60 (wide), range if < 0.30 (squeeze)
    Hurst:     trend if > 0.55, range if < 0.45

Constants can be overridden by passing custom thresholds to
detect_regime(...) — see signature.
"""

from dataclasses import dataclass
from enum import Enum
from typing import List

from .adx   import adx
from .bbw   import bbw_percentile
from .hurst import hurst_rs


class Regime(Enum):
    TRENDING   = "trending"
    RANGING    = "ranging"
    TRANSITION = "transition"


# Default thresholds (tunable)
ADX_PERIOD       = 14
ADX_TREND        = 25.0
ADX_RANGE        = 20.0

BB_PERIOD        = 20
BB_K             = 2.0
BBW_WIDE_PCTL    = 0.60
BBW_NARROW_PCTL  = 0.30
BBW_LOOKBACK     = 100

HURST_LOOKBACK   = 100
HURST_TREND      = 0.55
HURST_RANGE      = 0.45


@dataclass
class RegimeDiagnostic:
    """Detection result — primary `regime` plus the raw indicator
    values and votes for transparency / logging."""
    regime:     Regime
    adx_val:    float
    bbw_pct:    float
    hurst:      float
    adx_vote:   str   # 'trend' | 'range' | 'neutral'
    bbw_vote:   str
    hurst_vote: str


def detect_regime(
    h4_candles: List[dict],
    h1_candles: List[dict],
    *,
    adx_period:      int   = ADX_PERIOD,
    adx_trend:       float = ADX_TREND,
    adx_range:       float = ADX_RANGE,
    bb_period:       int   = BB_PERIOD,
    bb_k:            float = BB_K,
    bbw_wide_pctl:   float = BBW_WIDE_PCTL,
    bbw_narrow_pctl: float = BBW_NARROW_PCTL,
    bbw_lookback:    int   = BBW_LOOKBACK,
    hurst_lookback:  int   = HURST_LOOKBACK,
    hurst_trend:     float = HURST_TREND,
    hurst_range:     float = HURST_RANGE,
) -> RegimeDiagnostic:
    """Classify the current market regime by majority vote of ADX/BBW/Hurst.

    H4 is used for ADX (slower / less noisy trend strength).
    H1 is used for BBW percentile and Hurst (more samples for stable stats).

    Parameters
    ----------
    h4_candles : list of dict
        OHLC candles on H4 timeframe. Need at least 2 * adx_period + 1 bars.
    h1_candles : list of dict
        OHLC candles on H1 timeframe. Need at least max(bb_period + bbw_lookback,
        hurst_lookback + 1) bars.

    Returns
    -------
    RegimeDiagnostic
        With `.regime` and raw indicator values + per-indicator votes.

    Examples
    --------
    >>> diag = detect_regime(h4_candles, h1_candles)
    >>> if diag.regime == Regime.TRENDING:
    ...     # activate trend-follow strategy
    ...     pass
    """
    if (len(h4_candles) < adx_period * 2 + 1
        or len(h1_candles) < hurst_lookback + 1):
        return RegimeDiagnostic(
            regime=Regime.TRANSITION,
            adx_val=0.0, bbw_pct=0.5, hurst=0.5,
            adx_vote="neutral", bbw_vote="neutral", hurst_vote="neutral",
        )

    adx_val = adx(h4_candles, period=adx_period)
    bbw_pct = bbw_percentile(h1_candles, lookback=bbw_lookback,
                             period=bb_period, k=bb_k)
    h_val   = hurst_rs(h1_candles, lookback=hurst_lookback)

    if   adx_val > adx_trend: adx_vote = "trend"
    elif adx_val < adx_range: adx_vote = "range"
    else:                     adx_vote = "neutral"

    if   bbw_pct > bbw_wide_pctl:   bbw_vote = "trend"
    elif bbw_pct < bbw_narrow_pctl: bbw_vote = "range"
    else:                           bbw_vote = "neutral"

    if   h_val > hurst_trend: hurst_vote = "trend"
    elif h_val < hurst_range: hurst_vote = "range"
    else:                     hurst_vote = "neutral"

    votes = [adx_vote, bbw_vote, hurst_vote]
    n_trend = votes.count("trend")
    n_range = votes.count("range")

    if n_trend >= 2:
        regime = Regime.TRENDING
    elif n_range >= 2:
        regime = Regime.RANGING
    else:
        regime = Regime.TRANSITION

    return RegimeDiagnostic(
        regime=regime,
        adx_val=adx_val, bbw_pct=bbw_pct, hurst=h_val,
        adx_vote=adx_vote, bbw_vote=bbw_vote, hurst_vote=hurst_vote,
    )
