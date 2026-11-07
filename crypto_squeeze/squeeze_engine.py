import pandas as pd
import numpy as np
from pathlib import Path
from backtesting import Backtest, Strategy

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
M15_PATH = DATA / "BTCUSDT_15m_2021_present.csv"
H4_PATH = DATA / "BTCUSDT_4h_2021_present.csv"
COST_PER_SIDE = 0.0013
SPLIT = pd.Timestamp("2024-01-01 00:00:00", tz="UTC")

def prepare_data():
    m15 = pd.read_csv(M15_PATH, parse_dates=["timestamp"], index_col="timestamp")
    h4 = pd.read_csv(H4_PATH, parse_dates=["timestamp"], index_col="timestamp")
    
    if m15.index.tz is None: m15.index = m15.index.tz_localize("UTC")
    if h4.index.tz is None: h4.index = h4.index.tz_localize("UTC")

    # 4H Trend Filter: Shifted by 1 4H bar to prevent look-ahead bias
    h4["ema50_4h"] = h4["close"].ewm(span=50, adjust=False, min_periods=50).mean().shift(1)
    
    # Forward-fill 4H EMA onto 15m timestamps
    m15 = m15.join(h4[["ema50_4h"]], how="outer").ffill()
    m15 = m15[m15["close"].notna()].copy()
    
    # 15m Indicators
    m15["sma20"] = m15["close"].rolling(20).mean()
    m15["std20"] = m15["close"].rolling(20).std()
    m15["bb_upper"] = m15["sma20"] + (2 * m15["std20"])
    m15["bb_lower"] = m15["sma20"] - (2 * m15["std20"])
    
    m15["tr"] = np.maximum(
        m15["high"] - m15["low"],
        np.maximum(
            abs(m15["high"] - m15["close"].shift(1)),
            abs(m15["low"] - m15["close"].shift(1))
        )
    )
    m15["atr20"] = m15["tr"].rolling(20).mean()
    m15["kc_upper"] = m15["sma20"] + (1.5 * m15["atr20"])
    m15["kc_lower"] = m15["sma20"] - (1.5 * m15["atr20"])
    
    # Volume MA shifted by 1 to prevent self-referential signal bias
    m15["vol_ma20"] = m15["volume"].shift(1).rolling(20).mean()
    
    # Squeeze condition
    m15["is_squeezed"] = (m15["bb_upper"] < m15["kc_upper"]) & (m15["bb_lower"] > m15["kc_lower"])
    m15["squeezed_recently"] = m15["is_squeezed"].rolling(5).max() == 1
    
    # Frozen Gap Rule check
    m15["time_diff"] = m15.index.to_series().diff()
    m15["is_gap"] = m15["time_diff"] > pd.Timedelta(minutes=15)
    m15["gap_in_lookback"] = m15["is_gap"].rolling(20).max() == 1
    
    # Rename for backtesting.py
    m15 = m15.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"})
    return m15.dropna()

class SqueezeStrategy(Strategy):
    risk_pct = 0.02

    def init(self):
        self.skipped_candidates = 0
        self.forced_exits = 0

    def next(self):
        # Frozen Gap Rule: Close open position if a gap is detected
        if self.position and self.data.is_gap[-1]:
            self.position.close()
            self.forced_exits += 1
            return
            
        if not self.position:
            # Frozen Gap Rule: Skip entry if gap occurred in the indicator lookback
            if self.data.gap_in_lookback[-1]:
                self.skipped_candidates += 1
                return
                
            trend_up = self.data.Close[-1] > self.data.ema50_4h[-1]
            breakout = self.data.Close[-1] > self.data.bb_upper[-1]
            high_vol = self.data.Volume[-1] > (1.5 * self.data.vol_ma20[-1])
            
            if self.data.squeezed_recently[-1] and trend_up and breakout and high_vol:
                entry_price = self.data.Close[-1]
                sl_price = self.data.sma20[-1]
                
                if entry_price <= sl_price: return 
                
                risk_per_unit = entry_price - sl_price
                tp_price = entry_price + (3 * risk_per_unit)
                
                # Strict 2% equity risk sizing
                target_exposure = (self.equity * self.risk_pct) / risk_per_unit
                equity_fraction = (target_exposure * entry_price) / self.equity
                equity_fraction = min(equity_fraction, 0.99) # Cap at 99% to leave room for fees
                
                self.buy(size=equity_fraction, sl=sl_price, tp=tp_price)
                
        elif self.position.is_long:
            # Overextended exit: close below lower BB
            if self.data.Close[-1] < self.data.bb_lower[-1]:
                self.position.close()

if __name__ == "__main__":
    print("Preparing 15m and 4H merged data...")
    df = prepare_data()
    
    is_df = df[df.index < SPLIT]
    oos_df = df[df.index >= SPLIT]
    
    print("\n=== IN-SAMPLE RUN (Base Costs) ===")
    bt_is = Backtest(is_df, SqueezeStrategy, cash=10000, commission=COST_PER_SIDE, exclusive_orders=True, trade_on_close=True)
    stats_is = bt_is.run()
    print(stats_is[["Return [%]", "Max. Drawdown [%]", "# Trades", "Profit Factor"]])
    
    print("\n=== OUT-OF-SAMPLE RUN (Base Costs) ===")
    bt_oos = Backtest(oos_df, SqueezeStrategy, cash=10000, commission=COST_PER_SIDE, exclusive_orders=True, trade_on_close=True)
    stats_oos = bt_oos.run()
    print(stats_oos[["Return [%]", "Max. Drawdown [%]", "# Trades", "Profit Factor"]])
    
    print("\n=== OUT-OF-SAMPLE RUN (2x Costs) ===")
    bt_oos_2x = Backtest(oos_df, SqueezeStrategy, cash=10000, commission=COST_PER_SIDE * 2, exclusive_orders=True, trade_on_close=True)
    stats_oos_2x = bt_oos_2x.run()
    print(stats_oos_2x[["Return [%]", "Max. Drawdown [%]", "# Trades", "Profit Factor"]])
    
    print(f"\nDiagnostics:")
    print(f"IS Skipped signals (gaps): {stats_is._strategy.skipped_candidates}")
    print(f"OOS Skipped signals (gaps): {stats_oos._strategy.skipped_candidates}")
