from __future__ import annotations

from pathlib import Path
import math
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
M15_PATH = DATA / "BTCUSDT_15m_2021_present.csv"
H4_PATH = DATA / "BTCUSDT_4h_2021_present.csv"
EVENTS_PATH = DATA / "data_quality_events.csv"
BENCHMARK_PATH = DATA / "benchmark_4h_results.csv"
REPORT_PATH = DATA / "benchmark_4h_report.txt"

SPLIT = pd.Timestamp("2024-01-01 00:00:00", tz="UTC")
FEE_PER_SIDE = 0.0010
SLIPPAGE_PER_SIDE = 0.0003
COST_PER_SIDE = FEE_PER_SIDE + SLIPPAGE_PER_SIDE
PERIODS = [
    ("IS", None, pd.Timestamp("2024-01-01 00:00:00", tz="UTC")),
    ("OOS", SPLIT, None),
]


def load_ohlcv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["timestamp"])
    if df["timestamp"].dt.tz is None:
        df["timestamp"] = df["timestamp"].dt.tz_localize("UTC")
    else:
        df["timestamp"] = df["timestamp"].dt.tz_convert("UTC")
    df = df.sort_values("timestamp").drop_duplicates("timestamp").set_index("timestamp")
    required = ["open", "high", "low", "close", "volume"]
    missing_cols = [c for c in required if c not in df.columns]
    if missing_cols:
        raise ValueError(f"{path} missing columns: {missing_cols}")
    if df[required].isna().any().any():
        raise ValueError(f"{path} has null OHLCV values")
    return df


def build_event_csv(m15: pd.DataFrame, h4: pd.DataFrame) -> pd.DataFrame:
    rows = []
    interval = pd.Timedelta(minutes=15)
    ts = m15.index
    delta = ts.to_series().diff()
    gap_indices = [i for i in range(1, len(ts)) if delta.iloc[i] > interval]

    gap_ranges = []
    for i in gap_indices:
        prev_ts, next_ts = ts[i - 1], ts[i]
        n_missing = int((next_ts - prev_ts) / interval) - 1
        missing_start = prev_ts + interval
        missing_end = next_ts - interval
        gap_ranges.append((missing_start, missing_end))
        rows.append({
            "event_type": "15m_gap",
            "start_utc": missing_start.isoformat(),
            "end_utc": missing_end.isoformat(),
            "previous_observed_utc": prev_ts.isoformat(),
            "next_observed_utc": next_ts.isoformat(),
            "missing_candles": n_missing,
            "notes": "Missing timestamps; not filled or fabricated",
        })

    # Mark each native 4h candle whose expected 16 15m timestamps are incomplete.
    for h4_ts in h4.index:
        expected = pd.date_range(h4_ts, periods=16, freq="15min", tz="UTC")
        present_count = int(expected.isin(ts).sum())
        if present_count < 16:
            rows.append({
                "event_type": "incomplete_4h_window_from_15m",
                "start_utc": h4_ts.isoformat(),
                "end_utc": (h4_ts + pd.Timedelta(hours=4) - interval).isoformat(),
                "previous_observed_utc": "",
                "next_observed_utc": "",
                "missing_candles": 16 - present_count,
                "notes": f"{present_count}/16 15m candles present; native 4h candle retained",
            })

    events = pd.DataFrame(rows, columns=[
        "event_type", "start_utc", "end_utc", "previous_observed_utc",
        "next_observed_utc", "missing_candles", "notes"
    ])
    events.to_csv(EVENTS_PATH, index=False)
    gap_count = sum(r["event_type"] == "15m_gap" for r in rows)
    incomplete_count = sum(r["event_type"] == "incomplete_4h_window_from_15m" for r in rows)
    gap_candles = sum(r["missing_candles"] for r in rows if r["event_type"] == "15m_gap")
    print(f"Gap events: {gap_count}; missing 15m candles: {gap_candles}")
    print(f"Incomplete 4h windows derived from 15m: {incomplete_count}")
    print(f"Events CSV: {EVENTS_PATH}")
    return events


def max_drawdown(net_returns: pd.Series) -> float:
    equity = (1.0 + net_returns.fillna(0.0)).cumprod()
    # Include initial capital of 1.0 as the first peak.
    peaks = equity.cummax().clip(lower=1.0)
    return float((equity / peaks - 1.0).min())


def profit_factor(trade_returns: list[float]) -> float:
    gains = sum(x for x in trade_returns if x > 0)
    losses = -sum(x for x in trade_returns if x < 0)
    if losses == 0:
        return math.inf if gains > 0 else math.nan
    return gains / losses


def trade_episode_returns(
    position: pd.Series, asset_returns: pd.Series, cost_per_side: float
) -> list[float]:
    """Compound each contiguous long episode, charging entry and exit costs."""
    p = position.fillna(0).astype(int)
    trades = []
    active_start = None
    for i, value in enumerate(p.to_list()):
        if value == 1 and (i == 0 or p.iloc[i - 1] == 0):
            active_start = i
        is_end = value == 1 and (i == len(p) - 1 or p.iloc[i + 1] == 0)
        if is_end and active_start is not None:
            gross_factor = (1.0 + asset_returns.iloc[active_start:i + 1].fillna(0.0)).prod()
            net_trade = gross_factor * (1.0 - cost_per_side) ** 2 - 1.0
            trades.append(float(net_trade))
            active_start = None
    return trades


def evaluate_period(
    name: str, full: pd.DataFrame, signal_position: pd.Series,
    cost_per_side: float, cost_label: str
) -> dict:
    if name == "IS":
        period_index = full.index < SPLIT
    else:
        period_index = full.index >= SPLIT

    data = full.loc[period_index].copy()
    pos = signal_position.loc[data.index].fillna(0).astype(int)
    if data.empty:
        raise ValueError(f"No data for period {name}")

    # Treat each period as its own account. Start at the first period close.
    asset_returns = data["close"].pct_change().fillna(0.0)
    pos_change = pos.diff().abs()
    turnover = pos_change.fillna(pos.iloc[0]).astype(float)

    # Net bar-level equity path. Charge transaction costs on changes in exposure.
    strategy_factors = (1.0 + asset_returns * pos) * ((1.0 - cost_per_side) ** turnover)
    # Force-liquidate at period end, charging the exit side if still long.
    if pos.iloc[-1] == 1:
        strategy_factors.iloc[-1] *= (1.0 - cost_per_side)
    strategy_returns = strategy_factors - 1.0

    # Buy-and-hold is one continuous long trade, entered and liquidated within the period.
    bh_factors = 1.0 + asset_returns
    bh_factors.iloc[0] *= (1.0 - cost_per_side)  # entry cost
    bh_factors.iloc[-1] *= (1.0 - cost_per_side)  # forced exit cost
    bh_returns = bh_factors - 1.0

    trades = trade_episode_returns(pos, asset_returns, cost_per_side)
    result = {
        "period": name,
        "cost_scenario": cost_label,
        "start_utc": data.index[0].isoformat(),
        "end_utc": data.index[-1].isoformat(),
        "bars": len(data),
        "ema_filter_trade_count": len(trades),
        "ema_filter_profit_factor": profit_factor(trades),
        "ema_filter_max_drawdown_pct": max_drawdown(strategy_returns) * 100.0,
        "ema_filter_return_pct": ((strategy_factors.prod()) - 1.0) * 100.0,
        "buy_hold_trade_count": 1,
        "buy_hold_profit_factor": math.nan,  # one trade is not a meaningful PF sample
        "buy_hold_max_drawdown_pct": max_drawdown(bh_returns) * 100.0,
        "buy_hold_return_pct": (bh_factors.prod() - 1.0) * 100.0,
        "ema_filter_vs_buy_hold_pp": (
            (strategy_factors.prod() - 1.0) - (bh_factors.prod() - 1.0)
        ) * 100.0,
        "cost_per_side_pct": cost_per_side * 100.0,
    }
    return result


def main() -> None:
    m15 = load_ohlcv(M15_PATH)
    h4 = load_ohlcv(H4_PATH)
    events = build_event_csv(m15, h4)

    # Native 4h EMA. Compare each close with the prior bar's EMA, then delay
    # the resulting signal by one bar so it is only held over the next bar.
    ema50 = h4["close"].ewm(span=50, adjust=False, min_periods=50).mean()
    signal_at_close = (h4["close"] > ema50.shift(1)).astype(int)
    position = signal_at_close.shift(1).fillna(0).astype(int)

    results = []
    for cost_label, multiplier in [("base_cost", 1.0), ("2x_cost", 2.0)]:
        scenario_cost = COST_PER_SIDE * multiplier
        for name, _, _ in PERIODS:
            results.append(
                evaluate_period(name, h4, position, scenario_cost, cost_label)
            )
    out = pd.DataFrame(results)
    out.to_csv(BENCHMARK_PATH, index=False)

    report = [
        "BTC/USDT native 4h benchmark",
        "IS: dataset start through 2023-12-31 inclusive",
        "OOS: 2024-01-01 through dataset end",
        "EMA filter: close > EMA50.shift(1), position delayed one additional bar",
        "Base costs: 0.10% fee + 0.03% slippage per side = 0.13% per side.",
        "2x-cost scenario doubles both fee and slippage assumptions = 0.26% per side.",
        "Buy-and-hold charged entry and exit costs for each evaluation period; no per-bar costs.",
        "EMA-filter trade PF is based on contiguous long episodes, each charged entry and exit costs.",
        "EMA filter is a benchmark, not the 15m squeeze strategy.",
        "Gap CSV includes 15m gaps and 4h windows that cannot be reconstructed from 15m.",
        "Skipped squeeze signals/trades are not counted here because the squeeze signal/trade engine is not implemented in this script.",
        "",
        out.to_string(index=False),
        "",
        f"Gap events: {int((events['event_type'] == '15m_gap').sum())}",
        f"Incomplete 4h windows: {int((events['event_type'] == 'incomplete_4h_window_from_15m').sum())}",
        "Skipped squeeze signals/trades: NOT AVAILABLE until squeeze engine implements the frozen gap rule.",
    ]
    REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")

    print("\n=== 4H BENCHMARK RESULTS ===")
    print(out.to_string(index=False))
    print(f"\nBenchmark CSV: {BENCHMARK_PATH}")
    print(f"Benchmark report: {REPORT_PATH}")
    print("NOTE: EMA-filter benchmark is not the 15m squeeze strategy.")
    print("Skipped squeeze signals/trades are not counted until the strategy engine exists.")


if __name__ == "__main__":
    main()
