import pandas as pd
import numpy as np
from crypto_squeeze.indicators import sma, ema, true_range, atr_sma, bollinger, keltner

def test_bollinger_constant_close():
    close = pd.Series([10.0] * 25)
    mid, up, lo = bollinger(close, 20, 2.0)
    assert np.allclose(up.iloc[19:], 10.0)
    assert np.allclose(lo.iloc[19:], 10.0)

def test_sma_std_hand_computed():
    close = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    mid, up, lo = bollinger(close, 5, 2.0)
    assert np.isclose(mid.iloc[-1], 3.0)
    assert np.isclose(up.iloc[-1], 3.0 + 2 * np.sqrt(2))
    assert np.isclose(lo.iloc[-1], 3.0 - 2 * np.sqrt(2))

def test_true_range():
    df = pd.DataFrame({'high': [10, 15], 'low': [5, 8], 'close': [8, 12]})
    tr = true_range(df)
    assert tr.iloc[0] == 5 
    assert tr.iloc[1] == 7
