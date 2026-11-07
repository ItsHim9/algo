import pandas as pd
import numpy as np
from crypto_squeeze.indicators import sma, ema, bollinger, keltner
from crypto_squeeze.config import *

def compute_indicators(m15):
    m15 = m15.copy()
    bb_mid, bb_up, bb_lo = bollinger(m15['close'], BB_N, BB_K)
    kc_mid, kc_up, kc_lo = keltner(m15, KC_N, KC_MULT)
    
    m15['bb_mid'] = bb_mid
    m15['bb_up'] = bb_up
    m15['bb_lo'] = bb_lo
    m15['kc_up'] = kc_up
    m15['kc_lo'] = kc_lo
    m15['sma20'] = bb_mid
    
    m15['vol_avg_prev20'] = m15['volume'].rolling(window=VOL_N).mean().shift(1)
    
    time_diff = m15.index.to_series().diff()
    is_gap = time_diff > pd.Timedelta(minutes=BAR_MINUTES)
    gap_groups = is_gap.cumsum()
    m15['bars_since_gap'] = gap_groups.groupby(gap_groups).cumcount()
    
    return m15

def map_trend_4h(m15, h4):
    h4_close = h4['close']
    h4_ema50 = ema(h4_close, EMA4H_SPAN)
    trend_cond = h4_close > h4_ema50
    
    h4_features = pd.DataFrame({'trend_ok': trend_cond}, index=h4.index)
    h4_features.index = h4_features.index + pd.Timedelta(hours=4)
    
    m15_close_times = m15.index + pd.Timedelta(minutes=BAR_MINUTES)
    m15_times_df = pd.DataFrame({'close_time': m15_close_times}, index=m15.index)
    
    merged = pd.merge_asof(m15_times_df, h4_features, left_on='close_time', right_index=True, direction='backward')
    return merged['trend_ok'].fillna(False).astype(bool)

def generate_signals(m15, h4):
    df = compute_indicators(m15)
    df['trend_ok'] = map_trend_4h(m15, h4)
    
    is_squeeze = (df['bb_up'] < df['kc_up']) & (df['bb_lo'] > df['kc_lo'])
    df['squeeze_prev'] = is_squeeze.shift(1).fillna(False)
    
    df['breakout'] = df['close'] > df['bb_up']
    df['vol_ok'] = df['volume'] >= (VOL_MULT * df['vol_avg_prev20'])
    df['gap_ok'] = df['bars_since_gap'] >= GAP_LOOKBACK
    
    df['warm_ok'] = df[['bb_up', 'bb_lo', 'kc_up', 'kc_lo', 'vol_avg_prev20']].notna().all(axis=1) & df['gap_ok']
    
    df['signal'] = df['squeeze_prev'] & df['breakout'] & df['vol_ok'] & df['trend_ok'] & df['gap_ok'] & df['warm_ok']
    df['stop_price'] = df['sma20']
    
    # execution price only, not used in any decision
    df['entry_open'] = df['open'].shift(-1)
    
    return df[['squeeze_prev', 'breakout', 'vol_ok', 'trend_ok', 'gap_ok', 'warm_ok', 'signal', 'stop_price', 'entry_open']]

def precheck_stop_distance(m15, h4, start, end):
    """Evaluates precheck on full data, slices to [start, end) exclusive of end."""
    sigs = generate_signals(m15, h4)
    
    valid_sigs = sigs[sigs['signal'] & (sigs['entry_open'] > sigs['stop_price'])]
    valid_sigs = valid_sigs[(valid_sigs.index >= start) & (valid_sigs.index < end)]
    
    n_signals = len(valid_sigs)
    
    if n_signals == 0:
        return {'n_signals': 0, 'p25': np.nan, 'median': np.nan, 'p75': np.nan, 'ratio': np.nan, 'verdict': "DEAD_V1"}
        
    dist_pct = ((valid_sigs['entry_open'] - valid_sigs['stop_price']) / valid_sigs['entry_open']) * 100
    
    p25 = dist_pct.quantile(0.25)
    median = dist_pct.median()
    p75 = dist_pct.quantile(0.75)
    ratio = (0.26 / median) if median > 0 else np.nan
    verdict = "PASS_PRECHECK" if median >= MIN_STOP_PCT else "DEAD_V1"
    
    return {
        'n_signals': n_signals,
        'p25': p25,
        'median': median,
        'p75': p75,
        'ratio': ratio,
        'verdict': verdict
    }
