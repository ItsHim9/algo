# HANDOFF — Current State

Last updated: 2026-10-22

## Current priority

**Active workstream: BTC/USDT Crypto Volatility Squeeze.**
**US100 is parked.** XAUUSD is closed after failed out-of-sample results (PF 0.88, SQN -0.68).
Do not start Path 1 / session logic on borrowed time. This project gets two focused sessions:
session 1 is data audit and benchmark setup; session 2 is the single in-sample run and single OOS run.
If the squeeze fails the kill rule, park the algo until there is more runway.

## Frozen experiment protocol

- Instrument: Binance BTC/USDT spot OHLCV.
- Intended squeeze strategy timeframe: 15m.
- Trend filter source: native downloaded 4h candles, never reconstructed from 15m.
- Trend filter must use the last fully closed 4h candle only (shift by one 4h bar before using it on a 15m signal).
- In-sample: from dataset start through **2023-12-31 inclusive**.
- Out-of-sample: **2024-01-01 through dataset end**.
- Split is frozen. Do not move the date after seeing results.
- One in-sample run and one OOS run; no grid search.
- Costs: 0.10% fee per side + 0.03% slippage per side = 0.13% per side, approximately 0.26% round trip. Repeat at 2x costs.
- Gap rule: skip any 15m signal whose approximately 20-bar lookback (BB/Keltner/SMA20/volume MA) overlaps a missing-candle gap, and skip any open trade whose holding interval overlaps a gap. Log skipped signal/trade counts. Do not fabricate or forward-fill missing candles; do not exclude whole 4h windows from the dataset.
- Stop-distance sanity check: a stop distance below approximately 5x round-trip cost is a dead idea.
- Benchmarks on native 4h candles over the same IS/OOS dates: (1) buy-and-hold, (2) long when close is above EMA50 shifted by one 4h bar, otherwise flat. Charge the stated transaction costs. The EMA filter is a benchmark, not the 15m squeeze strategy.
- Compare squeeze results with buy-and-hold at matched exposure as well as the raw buy-and-hold benchmark.

> OOS with costs: dead if profit factor < 1.0, or max drawdown > 15%, or < ~100 trades, or if it dies at 2x costs. One in-sample run, one OOS run, no grid search.

## Current data status

- Runtime: Ubuntu 26.04.1 under WSL; Python 3.14.4 in `/root/algo/venv`.
- Dependencies installed: pandas, numpy, ccxt; `pip check` passed.
- Native Binance files:
  - `crypto_squeeze/data/BTCUSDT_15m_2021_present.csv`
  - `crypto_squeeze/data/BTCUSDT_4h_2021_present.csv`
- 15m: 203,504 rows; all UTC-aligned; no duplicate timestamps; zero invalid OHLCV rows reported.
- 4h: 12,723 rows; all UTC-aligned; no duplicate timestamps; zero missing intervals reported; zero invalid OHLCV rows reported.
- 15m data has 70 unresolved missing candles across 7 gaps. A Binance recovery probe did not return candles for the tested gap. Do not fill missing candles.
- Ten 15m rows have zero volume and flat OHLC; inspect/record but do not automatically classify as invalid.
- Cross-timeframe check: 12,711 complete 4h windows reconstructed from 15m; zero OHLCV mismatches. Twelve 4h windows are incomplete in the 15m series.
- 15m strategy backtest is not yet run. Gap audit CSV and 4h benchmark outputs are pending.
- 4h benchmark is a benchmark only; it does not test the 15m squeeze strategy.

## Next actions

1. Run `crypto_squeeze/audit_and_benchmark.py` to write the gap/incomplete-window CSV and 4h benchmark metrics.
2. Review the CSV and benchmark report; do not claim the squeeze has an edge from benchmark results.
3. Implement the 15m squeeze with the frozen gap rule and native 4h filter. Log skipped candidates/trades.
4. Session 2: one IS run and one OOS run, then repeat at 2x costs. Compare against buy-and-hold and matched-exposure buy-and-hold. Stop if the kill rule triggers.

## Workstream 2 — Django Girls Ho 2026

- Workshop: Saturday 2026-10-24; arrive 08:00, starts 09:30; Rotary Club of Ho Community Center.
- Local Django blog works; CSS verified; local test posts created; code pushed to GitHub.
- PythonAnywhere deployment is blocked by a reported 403/API outage. Do not let this block workshop readiness.
- Borrowed workplace laptop: do not leave personal credentials saved; log out and remove any personal session before returning it.
- Workshop prep deadline: before Friday.

## Decision log

- 2026-10-22: XAUUSD closed after failed OOS results (PF 0.88, SQN -0.68).
- 2026-10-22: Active trading workstream selected as BTC/USDT Crypto Volatility Squeeze; US100 parked.
- 2026-10-22: Python 3.14.4 venv successfully rebuilt; `pip check` passed.
- 2026-10-22: BTC/USDT 15m and native 4h data downloaded and basic audit run.
- 2026-10-22: 15m alignment passed; seven gaps totaling 70 missing candles remain unresolved.
- 2026-10-22: 12,711 complete 4h windows reconstructed from 15m with zero OHLCV mismatches; 12 windows incomplete.
- 2026-10-22: Frozen IS/OOS split and kill rule recorded above.
