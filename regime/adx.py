"""Wilder's Average Directional Index (ADX).

ADX measures trend STRENGTH (not direction). Values above ~25 typically
indicate a strong directional move; below ~20 indicates ranging/choppy
conditions. The +DI / -DI components together give direction (above 25
of one side dominating).

Formula (Welles Wilder, "New Concepts in Technical Trading Systems", 1978):

    +DM[i] = max(high[i] - high[i-1], 0)  if up_move > down_move else 0
    -DM[i] = max(low[i-1]  - low[i],  0)  if down_move > up_move else 0
    TR[i]  = max(h-l, |h-prev_close|, |l-prev_close|)

    +DI = 100 * Wilder_smooth(+DM, period) / Wilder_smooth(TR, period)
    -DI = 100 * Wilder_smooth(-DM, period) / Wilder_smooth(TR, period)

    DX  = 100 * |+DI - -DI| / (+DI + -DI)
    ADX = Wilder_smooth(DX, period)

Wilder smoothing is initialised by SUM (not mean) of the first `period`
values; subsequent values use the recursive  s[n] = s[n-1] - s[n-1]/p + x[n].
"""

from typing import List


def adx(candles: List[dict], period: int = 14) -> float:
    """Return the LAST ADX value over the provided OHLC series.

    Returns 0.0 if fewer than 2 * period + 1 candles are provided
    (insufficient data for stable smoothing).
    """
    n = len(candles)
    if n < period * 2 + 1:
        return 0.0

    tr_list:  List[float] = []
    plus_dm:  List[float] = []
    minus_dm: List[float] = []

    for i in range(1, n):
        h, l, c_prev = candles[i]["high"], candles[i]["low"], candles[i - 1]["close"]
        h_prev, l_prev = candles[i - 1]["high"], candles[i - 1]["low"]

        tr = max(h - l, abs(h - c_prev), abs(l - c_prev))
        tr_list.append(tr)

        up   = h - h_prev
        down = l_prev - l
        plus_dm.append(up   if (up   > down and up   > 0) else 0.0)
        minus_dm.append(down if (down > up  and down > 0) else 0.0)

    def _wilder_smooth(seq: List[float], p: int) -> List[float]:
        """Wilder's recursive smoothing — init = sum(first p), then s = s - s/p + x."""
        if len(seq) < p:
            return []
        out = [sum(seq[:p])]
        for v in seq[p:]:
            out.append(out[-1] - out[-1] / p + v)
        return out

    s_tr  = _wilder_smooth(tr_list,  period)
    s_pdm = _wilder_smooth(plus_dm,  period)
    s_mdm = _wilder_smooth(minus_dm, period)
    if not s_tr or s_tr[-1] == 0:
        return 0.0

    dx_seq: List[float] = []
    for tr_v, pdm_v, mdm_v in zip(s_tr, s_pdm, s_mdm):
        if tr_v == 0:
            dx_seq.append(0.0)
            continue
        pdi = 100.0 * pdm_v / tr_v
        mdi = 100.0 * mdm_v / tr_v
        denom = pdi + mdi
        dx_seq.append(100.0 * abs(pdi - mdi) / denom if denom > 0 else 0.0)

    if len(dx_seq) < period:
        return 0.0
    # ADX = Wilder smoothing of DX over `period`
    adx_seq = [sum(dx_seq[:period]) / period]
    for v in dx_seq[period:]:
        adx_seq.append((adx_seq[-1] * (period - 1) + v) / period)
    return adx_seq[-1]
