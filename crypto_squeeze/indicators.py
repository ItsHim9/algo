import pandas as pd
import numpy as np

def sma(s, n):
    return s.rolling(window=n).mean()

def ema(s, span):
    return s.ewm(span=span, adjust=False, min_periods=span).mean()

def true_range(df):
    prev_close = df['close'].shift(1)
    tr1 = df['high'] - df['low']
    tr2 = (df['high'] - prev_close).abs()
    tr3 = (df['low'] - prev_close).abs()
    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

def atr_sma(df, n):
    tr = true_range(df)
    return tr.rolling(window=n).mean()

def bollinger(close, n, k):
    mid = sma(close, n)
    std = close.rolling(window=n).std(ddof=0)
    up = mid + k * std
    lo = mid - k * std
    return mid, up, lo

def keltner(df, n, mult):
    mid = ema(df['close'], span=n)
    atr = atr_sma(df, n)
    up = mid + mult * atr
    lo = mid - mult * atr
    return mid, up, lo
