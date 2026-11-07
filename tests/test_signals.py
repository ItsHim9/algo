import pytest
import pandas as pd
import numpy as np
from crypto_squeeze.indicators import ema
from crypto_squeeze.synthetic import make_random_walk_15m, resample_to_4h, plant_squeeze_breakout, drop_bars
from crypto_squeeze.signals import generate_signals, precheck_stop_distance

def test_planted_signal():
    m15 = make_random_walk_15m(4000, seed=1)
    at_index = 2000
    m15 = plant_squeeze_breakout(m15, at_index)
    h4 = resample_to_4h(m15)
    h4['close'] = np.linspace(100, 50000, len(h4))
    
    sigs = generate_signals(m15, h4)
    
    for col in ['squeeze_prev', 'breakout', 'vol_ok', 'trend_ok', 'gap_ok', 'warm_ok']:
        assert sigs[col].iloc[at_index] == True, f"{col} failed at {at_index}"
        
    assert sigs['signal'].iloc[at_index] == True
    assert not sigs['signal'].iloc[at_index - 3:at_index].any()
    assert not sigs['signal'].iloc[at_index + 1:at_index + 4].any()

def test_truncation_same_signals():
    m15 = make_random_walk_15m(3500, seed=7)
    h4 = resample_to_4h(m15)
    full_sigs = generate_signals(m15, h4)
    cols = ['squeeze_prev', 'breakout', 'vol_ok', 'trend_ok', 'gap_ok', 'warm_ok', 'signal', 'stop_price']
    
    for t in [800, 1500, 2200, 3000]:
        m15_t = m15.iloc[:t+1].copy()
        t_close_time = m15_t.index[-1] + pd.Timedelta(minutes=15)
        h4_t = h4[h4.index + pd.Timedelta(hours=4) <= t_close_time].copy()
        
        trunc_sigs = generate_signals(m15_t, h4_t)
        pd.testing.assert_frame_equal(trunc_sigs[cols], full_sigs[cols].iloc[:t+1])

def test_perturb_future_same_signals():
    m15 = make_random_walk_15m(3500, seed=7)
    h4 = resample_to_4h(m15)
    full_sigs = generate_signals(m15, h4)
    cols = ['squeeze_prev', 'breakout', 'vol_ok', 'trend_ok', 'gap_ok', 'warm_ok', 'signal', 'stop_price']
    
    rng = np.random.default_rng(123)
    for t in [800, 1500, 2200, 3000]:
        m15_pert = m15.copy()
        h4_pert = h4.copy()
        
        fut = m15.index > m15.index[t]
        n = int(fut.sum())
        for col in ("open", "high", "low", "close"):
            m15_pert.loc[fut, col] = m15.loc[fut, col].to_numpy() * rng.uniform(0.5, 2.0, n)
        m15_pert.loc[fut, "volume"] = rng.uniform(1, 1000, n)
        
        t_close = m15.index[t] + pd.Timedelta(minutes=15)
        hf = (h4.index + pd.Timedelta(hours=4)) > t_close
        nh = int(hf.sum())
        for col in ("open", "high", "low", "close"):
            h4_pert.loc[hf, col] = h4.loc[hf, col].to_numpy() * rng.uniform(0.5, 2.0, nh)
        h4_pert.loc[hf, "volume"] = rng.uniform(1, 1000, nh)
        
        pert_sigs = generate_signals(m15_pert, h4_pert)
        pd.testing.assert_frame_equal(pert_sigs[cols].iloc[:t+1], full_sigs[cols].iloc[:t+1])

def test_gap_blocks_signals():
    m15_gap = make_random_walk_15m(4000, seed=2)
    m15_gap = drop_bars(m15_gap, 1000, 5) 
    m15_gap = plant_squeeze_breakout(m15_gap, 1010) 
    m15_gap = plant_squeeze_breakout(m15_gap, 1060) 
    h4_gap = resample_to_4h(m15_gap)
    h4_gap['close'] = np.linspace(100, 50000, len(h4_gap))
    
    sigs_gap = generate_signals(m15_gap, h4_gap)
    assert sigs_gap['signal'].iloc[1010] == False
    assert sigs_gap['gap_ok'].iloc[1010] == False
    assert sigs_gap['signal'].iloc[1060] == True
    
    m15_no = make_random_walk_15m(4000, seed=2)
    m15_no = plant_squeeze_breakout(m15_no, 1060)
    h4_no = resample_to_4h(m15_no)
    h4_no['close'] = np.linspace(100, 50000, len(h4_no))
    
    sigs_no = generate_signals(m15_no, h4_no)
    assert sigs_no['signal'].iloc[1060] == True

def test_trend_uses_closed_4h_only():
    m15 = make_random_walk_15m(1600, seed=3)
    h4 = resample_to_4h(m15)
    h4_ema = ema(h4["close"], 50)
    
    sigs = generate_signals(m15, h4)
    
    for i in range(len(m15)):
        c = m15.index[i] + pd.Timedelta(minutes=15)
        k = (h4.index + pd.Timedelta(hours=4) <= c).sum() - 1
        
        expected = False
        if k >= 0:
            ema_val = h4_ema.iloc[k]
            if not pd.isna(ema_val) and h4["close"].iloc[k] > ema_val:
                expected = True
                
        assert sigs["trend_ok"].iloc[i] == expected, f"Failed at {i}"

def test_precheck_window_matches_full():
    m15 = make_random_walk_15m(2000, seed=4)
    m15 = plant_squeeze_breakout(m15, 800)
    m15 = plant_squeeze_breakout(m15, 1200)
    m15 = plant_squeeze_breakout(m15, 1600)
    
    h4 = resample_to_4h(m15)
    h4['close'] = np.linspace(100, 50000, len(h4))
    
    start = m15.index[1000]
    end = m15.index[1800]
    
    res = precheck_stop_distance(m15, h4, start, end)
    
    full_sigs = generate_signals(m15, h4)
    valid = full_sigs[full_sigs['signal'] & (full_sigs['entry_open'] > full_sigs['stop_price'])]
    valid_in_window = valid[(valid.index >= start) & (valid.index < end)]
    
    assert res["n_signals"] == len(valid_in_window)

def test_precheck_returns_keys():
    m15 = make_random_walk_15m(2000, seed=5)
    m15 = plant_squeeze_breakout(m15, 1000)
    h4 = resample_to_4h(m15)
    h4['close'] = np.linspace(100, 50000, len(h4))
    
    res = precheck_stop_distance(m15, h4, m15.index[0], m15.index[-1])
    assert isinstance(res, dict)
    assert set(res.keys()) == {'n_signals', 'p25', 'median', 'p75', 'ratio', 'verdict'}
