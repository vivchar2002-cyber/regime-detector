# regime-detector

**Market regime classifier in ~400 lines of Python — zero dependencies.**

Tells you whether the market is **trending**, **ranging**, or in **transition**
right now, using a voting ensemble of three classical indicators:
**ADX**, **Bollinger Band width**, and the **Hurst exponent**.

```python
from regime import detect_regime, Regime

diag = detect_regime(h4_candles, h1_candles)

if diag.regime == Regime.TRENDING:
    # ADX strong + BBW expanding + Hurst > 0.55
    activate_trend_strategy()
elif diag.regime == Regime.RANGING:
    # ADX weak + BBW narrow + Hurst < 0.45
    activate_mean_reversion_strategy()
else:
    # Mixed signals — sit out
    pass
```

---

## Why a regime detector matters

A single trading strategy almost never works in all market conditions:

| Strategy type | Profitable when | Catastrophic when |
|---|---|---|
| Trend following (breakouts) | Sustained directional moves | Choppy / range markets |
| Mean reversion (BB fade, RSI) | Oscillating ranges | Strong trends (price runs away) |

If your bot blindly fires the same strategy regardless of market state, it's
half the time fighting the regime. A regime detector lets you gate
strategies — only run trend-follow when the market is trending, only run
mean-reversion when it's ranging. Empirically this can turn a flat
strategy into a positive one without changing the strategy itself.

---

## Installation

Just clone — no pip dependencies, pure stdlib Python 3.8+:

```bash
git clone https://github.com/vivchar2002-cyber/regime-detector
cd regime-detector
python examples/basic_usage.py
```

Or copy the `regime/` package directly into your project. It's
self-contained (no internal cross-imports outside the package).

---

## Quick start

```python
from regime import detect_regime, Regime

# h4_candles, h1_candles are lists of dicts:
#   {"open": float, "high": float, "low": float, "close": float, "volume": float}
# Order: ascending by time. Most recent bar is last.

diag = detect_regime(h4_candles, h1_candles)

print(f"Regime:    {diag.regime.value}")
print(f"ADX(H4):   {diag.adx_val:.1f}  ({diag.adx_vote})")
print(f"BBW pctl:  {diag.bbw_pct:.2f}  ({diag.bbw_vote})")
print(f"Hurst:     {diag.hurst:.3f} ({diag.hurst_vote})")
```

Example output:
```
Regime:    trending
ADX(H4):   31.4  (trend)
BBW pctl:  0.78  (trend)
Hurst:     0.612 (trend)
```

---

## The three indicators

### 1. ADX (Average Directional Index) — trend STRENGTH

Welles Wilder's 1978 measure of how strongly a market is moving in one
direction (regardless of which one). Above ~25 typically means a strong
directional move; below ~20 means range/chop.

```
+DM[i] = max(high[i] - high[i-1], 0)  if up-move > down-move else 0
-DM[i] = max(low[i-1] - low[i],  0)  if down-move > up-move else 0
TR[i]  = max(h-l, |h-prev_close|, |l-prev_close|)

+DI = 100 * Wilder_smooth(+DM, period) / Wilder_smooth(TR, period)
-DI = 100 * Wilder_smooth(-DM, period) / Wilder_smooth(TR, period)
DX  = 100 * |+DI - -DI| / (+DI + -DI)
ADX = Wilder_smooth(DX, period)
```

We compute ADX on the **H4 timeframe** for smoothness (less noisy than H1).

### 2. Bollinger Band Width — VOLATILITY regime

BBW measures the channel width of Bollinger Bands as a fraction of price:

```
middle = SMA(close, period=20)
std    = STD(close, period=20)
BBW    = 2 * k * std / middle    (with k=2)
```

We then compute the **percentile** of the current BBW within the last 100
samples. Above 60% = volatility is unusually wide (favours trend). Below
30% = volatility is unusually narrow (favours range / squeeze).

We use the **H1 timeframe** here — more samples gives more stable percentile.

### 3. Hurst Exponent — PERSISTENCE / RANDOMNESS

Hurst exponent (1951) quantifies long-range dependence in a time series:

```
H > 0.5  — persistent / trending (moves continue direction)
H = 0.5  — random walk (independent increments)
H < 0.5  — anti-persistent / mean-reverting
```

We estimate H via the **Rescaled Range (R/S)** method on close-price log-returns:

```
For each scale s in {8, 16, 32, ...}:
    Split returns into chunks of size s
    For each chunk:
        cumdev = cumulative deviation from mean
        R/S    = (max(cumdev) - min(cumdev)) / std(chunk)
    Average R/S across chunks

H = slope of linear regression: log(R/S) vs log(s)
```

We use H1 timeframe with a 100-bar lookback.

---

## Voting classifier

Each indicator casts one vote: `trend`, `range`, or `neutral`. Majority
rules:

```
>= 2 'trend'  votes  ->  Regime.TRENDING
>= 2 'range'  votes  ->  Regime.RANGING
otherwise            ->  Regime.TRANSITION
```

The TRANSITION class is important: when signals disagree, the right
answer is often "I don't know" — not picking a regime under uncertainty
prevents low-confidence strategy activation.

---

## Custom thresholds

All defaults can be overridden per-call:

```python
diag = detect_regime(
    h4_candles, h1_candles,
    adx_trend       = 30.0,   # stricter trend bar
    adx_range       = 18.0,
    bbw_wide_pctl   = 0.70,
    bbw_narrow_pctl = 0.25,
    hurst_trend     = 0.58,
    hurst_range     = 0.42,
    # ... see detector.py for full list
)
```

Stricter thresholds → more bars classified as TRANSITION → fewer
strategy activations but higher confidence per activation.

---

## Individual indicators (without voting)

If you want raw values to feed into your own classifier:

```python
from regime import adx, bb_width, bbw_percentile, hurst_rs

adx_val   = adx(h4_candles, period=14)
bbw_val   = bb_width(h1_candles, period=20, k=2.0)
bbw_pct   = bbw_percentile(h1_candles, lookback=100)
hurst_val = hurst_rs(h1_candles, lookback=100)
```

Each function is independent — no shared state, deterministic, pure.

---

## Candle format

```python
{"open": 100.0, "high": 101.5, "low": 99.5, "close": 101.0, "volume": 1234.5}
```

`open/high/low/close` are required floats. `volume` is currently unused
but accepted for compatibility with common OHLCV sources.

---

## Tests

```bash
python tests/test_indicators.py
python tests/test_detector.py
```

Each indicator is tested for:
- Insufficient-data safety (returns sensible defaults)
- Known degenerate cases (flat market, monotonic trend, random walk)
- Output ranges (ADX 0-100, percentile 0-1, Hurst 0-1)

---

## Performance

Pure Python, no numpy. Roughly:

| Operation | Time on 200 bars |
|---|---|
| `adx(...)` | ~0.5 ms |
| `bbw_percentile(...)` | ~2 ms |
| `hurst_rs(...)` | ~1 ms |
| `detect_regime(...)` | ~4 ms |

Fast enough to call every bar in a backtest of 1M+ bars. If you need
real real-time on millisecond ticks, swap in numpy implementations of
the smoothing functions for ~5-10x speedup.

---

## Caveats

- **Not predictive.** This tells you the regime *now*, not what's coming.
  Markets transition between regimes — use the diagnostic with a healthy
  margin of caution at regime boundaries.
- **Three indicators agreeing doesn't guarantee anything.** They can all be
  fooled by the same recent price action (e.g. a sharp false breakout).
  Treat the output as one input to your decision, not the only one.
- **Defaults are tuned for crypto perpetual futures on H4/H1.** Other
  asset classes (FX intraday, stocks daily, etc.) likely benefit from
  re-tuning the thresholds.

---

## License

MIT — see [LICENSE](LICENSE).
