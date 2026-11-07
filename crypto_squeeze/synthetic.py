import pandas as pd
import numpy as np

def make_random_walk_15m(n_bars, seed=42):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-01", periods=n_bars, freq="15min", tz="UTC")
    close = pd.Series(
        np.maximum(40000 + np.cumsum(rng.normal(0, 1, n_bars)) * 10, 100.0), index=idx)
    open_ = close.shift(1)
    open_.iloc[0] = close.iloc[0]
    high = np.maximum(open_, close) + rng.uniform(0, 20, n_bars)
    low = np.minimum(open_, close) - rng.uniform(0, 20, n_bars)
    volume = pd.Series(rng.uniform(10, 100, n_bars), index=idx)
    return pd.DataFrame({"open": open_, "high": high, "low": low,
                         "close": close, "volume": volume}, index=idx)

def resample_to_4h(m15):
    h4 = m15.resample('4h', closed='left', label='left').agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()
    return h4

def plant_squeeze_breakout(m15, at_index, seed=0):
    rng = np.random.default_rng(seed)
    m15 = m15.copy()
    c = {k: m15.columns.get_loc(k) for k in ("open", "high", "low", "close", "volume")}
    base = float(m15["close"].iloc[at_index - 31])
    vol_mean = float(m15["volume"].iloc[:at_index].mean())
    prev_close = base
    for i in range(at_index - 30, at_index):
        cl = base * (1 + rng.uniform(-3e-5, 3e-5))
        m15.iat[i, c["open"]] = prev_close
        m15.iat[i, c["close"]] = cl
        m15.iat[i, c["high"]] = max(prev_close, cl) * (1 + 3e-5)
        m15.iat[i, c["low"]] = min(prev_close, cl) * (1 - 3e-5)
        m15.iat[i, c["volume"]] = vol_mean
        prev_close = cl
    trig_close = prev_close * 1.01
    m15.iat[at_index, c["open"]] = prev_close
    m15.iat[at_index, c["close"]] = trig_close
    m15.iat[at_index, c["high"]] = trig_close * 1.001
    m15.iat[at_index, c["low"]] = prev_close * 0.9995
    m15.iat[at_index, c["volume"]] = vol_mean * 4
    return m15

def drop_bars(m15, start_idx, count):
    return pd.concat([m15.iloc[:start_idx], m15.iloc[start_idx + count:]])
